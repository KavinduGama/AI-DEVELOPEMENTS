"""
ADK-style Agent - "The Speedster"
- Quick, concise responses
- Uses Google ADK patterns
"""
import asyncio
from uuid import uuid4

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.types import TaskState, Role
from a2a.helpers import (
    new_task_from_user_message,
    new_text_artifact_update_event,
    new_text_status_update_event,
)


class ADKStyleExecutor(AgentExecutor):
    """
    Simulates Google ADK agent style:
    - Fast, direct responses
    - Concise answers
    - Uses tools when needed
    """

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task = context.current_task or new_task_from_user_message(context.message)
        await event_queue.enqueue_event(task)

        await event_queue.enqueue_event(
            new_text_status_update_event(
                task_id=task.id,
                context_id=task.context_id,
                state=TaskState.TASK_STATE_WORKING,
                text="ADK Agent: Processing..."
            )
        )

        user_msg = ""
        if context.message.parts:
            user_msg = context.message.parts[0].text or ""

        response = self._adk_style_answer(user_msg)

        await event_queue.enqueue_event(
            new_text_artifact_update_event(
                task_id=task.id,
                context_id=task.context_id,
                name="result",
                text=response
            )
        )

        await event_queue.enqueue_event(
            new_text_status_update_event(
                task_id=task.id,
                context_id=task.context_id,
                state=TaskState.TASK_STATE_COMPLETED,
                text="Done!"
            )
        )

    def _adk_style_answer(self, question: str) -> str:
        """ADK style: Quick, concise answers"""
        q = question.lower().strip()
        
        if "reverse" in q and "string" in q:
            return "```python\ns = 'hello'\nresult = s[::-1]  # 'olleh'\n```"
        elif "list" in q and "python" in q:
            return "List operations: `append()`, `pop()`, `sort()` - see docs.python.org"
        elif "function" in q and "python" in q:
            return "```python\ndef greet(name):\n    return f'Hello, {name}!'\n```"
        elif "api" in q and "rest" in q:
            return "REST = GET/POST/PUT/DELETE. Examples: GET /users, POST /users, PUT /users/1"
        else:
            return f"Quick answer: {question[:50]}... - Need more details?"

    async def cancel(self, context: RequestContext) -> None:
        pass


def create_agent_card():
    from a2a.types import AgentCard, AgentCapabilities, AgentInterface, AgentSkill
    return AgentCard(
        name="ADK Speedster Agent",
        description="Fast, concise answers like Google ADK",
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        version="1.0.0",
        capabilities=AgentCapabilities(streaming=True),
        supported_interfaces=[
            AgentInterface(
                protocol_binding="JSONRPC",
                url="http://localhost:9001/a2a/jsonrpc/",
            ),
        ],
        skills=[
            AgentSkill(
                id="coding",
                name="Coding Helper",
                description="Quick coding answers",
            )
        ],
    )


def create_app():
    from a2a.types import AgentCard, AgentCapabilities, AgentInterface, AgentSkill
    from a2a.server.request_handlers import DefaultRequestHandler
    from a2a.server.tasks import InMemoryTaskStore
    from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
    from starlette.applications import Starlette
    import uvicorn

    agent_card = create_agent_card()
    task_store = InMemoryTaskStore()
    handler = DefaultRequestHandler(
        agent_executor=ADKStyleExecutor(),
        task_store=task_store,
        agent_card=agent_card,
    )

    routes = create_agent_card_routes(agent_card) + create_jsonrpc_routes(handler, "/a2a/jsonrpc/")
    return Starlette(routes=routes)


if __name__ == "__main__":
    import uvicorn
    print("Starting ADK Agent on port 9001...")
    app = create_app()
    uvicorn.run(app, host="127.0.0.1", port=9001)