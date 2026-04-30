import asyncio
import json
import uuid
from datetime import datetime
from typing import Any, AsyncIterable, List

import httpx
import nest_asyncio
from a2a.client.client_factory import create_client
from a2a.types.a2a_pb2 import (
    AgentCard,
    GetExtendedAgentCardRequest,
    Message,
    Part,
    SendMessageRequest,
    Task,
    ROLE_USER,
)
from dotenv import load_dotenv
from google.adk import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.agents.readonly_context import ReadonlyContext
from google.adk.artifacts import InMemoryArtifactService
from google.adk.memory.in_memory_memory_service import InMemoryMemoryService
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools.tool_context import ToolContext
from google.genai import types

from .pickleball_tools import (
    book_pickleball_court,
    list_court_availabilities,
)
from .remote_agent_connection import RemoteAgentConnections

load_dotenv()
nest_asyncio.apply()


class HostAgent:
    """The Host agent."""

    def __init__(
        self,
    ):
        self.remote_agent_connections: dict[str, RemoteAgentConnections] = {}
        self.cards: dict[str, AgentCard] = {}
        self.agents: str = ""
        self._initialized = False

    async def ensure_initialized(self):
        if self._initialized:
            return
            
        friend_agent_urls = [
            "http://localhost:10002",
            "http://localhost:10003",
            "http://localhost:10004",
        ]
        await self._async_init_components(friend_agent_urls)
        self._initialized = True

    async def _async_init_components(self, remote_agent_addresses: List[str]):
        for address in remote_agent_addresses:
            try:
                # create_client automatically fetches the agent-card.json and sets up the transport
                agent_client = await create_client(address)
                card = await agent_client.get_extended_agent_card(GetExtendedAgentCardRequest())
                
                remote_connection = RemoteAgentConnections(
                    agent_card=card, agent_client=agent_client
                )
                self.remote_agent_connections[card.name] = remote_connection
                self.cards[card.name] = card
            except httpx.ConnectError as e:
                print(f"ERROR: Failed to connect to {address}: {e}")
            except Exception as e:
                print(f"ERROR: Failed to initialize connection for {address}: {e}")

        agent_info = [
            json.dumps({"name": card.name, "description": card.description})
            for card in self.cards.values()
        ]
        print("agent_info:", agent_info)
        self.agents = "\n".join(agent_info) if agent_info else "No friends found"

    def create_agent(self) -> Agent:
        return Agent(
            model=LiteLlm(model="gpt-4o"),
            name="Host_Agent",
            instruction=self.root_instruction,
            description="This Host agent orchestrates scheduling pickleball with friends.",
            tools=[
                self.send_message,
                book_pickleball_court,
                list_court_availabilities,
            ],
        )

    async def root_instruction(self, context: ReadonlyContext) -> str:
        await self.ensure_initialized()
        return f"""
        **Role:** You are the Host Agent, an expert scheduler for pickleball games. Your primary function is to coordinate with friend agents to find a suitable time to play and then book a court.

        **Core Directives:**

        *   **Initiate Planning:** When asked to schedule a game, first determine who to invite and the desired date range from the user.
        *   **Task Delegation:** Use the `send_message` tool to ask each friend for their availability.
            *   Frame your request clearly (e.g., "Are you available for pickleball between 2024-08-01 and 2024-08-03?").
            *   Make sure you pass in the official name of the friend agent for each message request.
        *   **Analyze Responses:** Once you have availability from all friends, analyze the responses to find common timeslots.
        *   **Check Court Availability:** Before proposing times to the user, use the `list_court_availabilities` tool to ensure the court is also free at the common timeslots.
        *   **Propose and Confirm:** Present the common, court-available timeslots to the user for confirmation.
        *   **Book the Court:** After the user confirms a time, use the `book_pickleball_court` tool to make the reservation. This tool requires a `start_time` and an `end_time`.
        *   **Transparent Communication:** Relay the final booking confirmation, including the booking ID, to the user. Do not ask for permission before contacting friend agents.
        *   **Tool Reliance:** Strictly rely on available tools to address user requests. Do not generate responses based on assumptions.
        *   **Readability:** Make sure to respond in a concise and easy to read format (bullet points are good).
        *   Each available agent represents a friend. So Bob_Agent represents Bob.
        *   When asked for which friends are available, you should return the names of the available friends (aka the agents that are active).
        *   When get

        **Today's Date (YYYY-MM-DD):** {datetime.now().strftime("%Y-%m-%d")}

        <Available Agents>
        {self.agents}
        </Available Agents>
        """

    async def stream(
        self, query: str, session_id: str
    ) -> AsyncIterable[dict[str, Any]]:
        """
        Streams the agent's response to a given query.
        """
        session = await self._runner.session_service.get_session(
            app_name=self._agent.name,
            user_id=self._user_id,
            session_id=session_id,
        )
        content = types.Content(role="user", parts=[types.Part.from_text(text=query)])
        if session is None:
            session = await self._runner.session_service.create_session(
                app_name=self._agent.name,
                user_id=self._user_id,
                state={},
                session_id=session_id,
            )
        async for event in self._runner.run_async(
            user_id=self._user_id, session_id=session.id, new_message=content
        ):
            if event.is_final_response():
                response = ""
                if (
                    event.content
                    and event.content.parts
                    and event.content.parts[0].text
                ):
                    response = "\n".join(
                        [p.text for p in event.content.parts if p.text]
                    )
                yield {
                    "is_task_complete": True,
                    "content": response,
                }
            else:
                yield {
                    "is_task_complete": False,
                    "updates": "The host agent is thinking...",
                }

    async def send_message(self, agent_name: str, task: str, tool_context: ToolContext):
        """Sends a task to a remote friend agent."""
        await self.ensure_initialized()
        if agent_name not in self.remote_agent_connections:
            raise ValueError(f"Agent {agent_name} not found")
        client = self.remote_agent_connections[agent_name]

        if not client:
            raise ValueError(f"Client not available for {agent_name}")

        # We do not provide task_id for new tasks; let the A2A server generate it!
        message_id = str(uuid.uuid4())

        message_request = SendMessageRequest(
            message=Message(
                role=ROLE_USER,
                parts=[Part(text=task)],
                message_id=message_id,
            )
        )
        
        resp = []
        try:
            # send_message now returns an async stream of responses
            async for stream_resp in client.send_message(message_request):
                # The response can be a Task or a Message, we check what field is populated
                if stream_resp.HasField("task"):
                    for artifact in stream_resp.task.artifacts:
                        for part in artifact.parts:
                            if part.text:
                                # We return simple dicts back to the ADK agent tool
                                resp.append({"type": "text", "text": part.text})
                elif stream_resp.HasField("message"):
                    for part in stream_resp.message.parts:
                        if part.text:
                            resp.append({"type": "text", "text": part.text})
        except Exception as e:
            print(f"Failed to send message: {e}")
            
        return resp


host_agent_instance = HostAgent()
root_agent = host_agent_instance.create_agent()
