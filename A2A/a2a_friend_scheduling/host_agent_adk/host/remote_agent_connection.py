from typing import AsyncIterator, Callable

from a2a.client.client import Client as A2AClient
from a2a.types.a2a_pb2 import (
    AgentCard,
    SendMessageRequest,
    StreamResponse,
    Task,
    TaskArtifactUpdateEvent,
    TaskStatusUpdateEvent,
)
from dotenv import load_dotenv

load_dotenv()

TaskCallbackArg = Task | TaskStatusUpdateEvent | TaskArtifactUpdateEvent
TaskUpdateCallback = Callable[[TaskCallbackArg, AgentCard], Task]


class RemoteAgentConnections:
    """A class to hold the connections to the remote agents."""

    def __init__(self, agent_card: AgentCard, agent_client: A2AClient):
        print(f"agent_card: {agent_card.name}")
        self.agent_client = agent_client
        self.card = agent_card
        self.conversation_name = None
        self.conversation = None
        self.pending_tasks = set()

    def get_agent(self) -> AgentCard:
        return self.card

    async def send_message(
        self, message_request: SendMessageRequest
    ) -> AsyncIterator[StreamResponse]:
        async for response in self.agent_client.send_message(message_request):
            yield response
