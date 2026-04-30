"""
LangGraph-style Agent - "The Analyzer"
- Step-by-step analysis
- Breaks down problems
"""
import asyncio

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.types import TaskState, Role
from a2a.helpers import (
    new_task_from_user_message,
    new_text_artifact_update_event,
    new_text_status_update_event,
)


class LangGraphStyleExecutor(AgentExecutor):
    """Simulates LangGraph: Step-by-step analysis"""

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task = context.current_task or new_task_from_user_message(context.message)
        await event_queue.enqueue_event(task)

        await event_queue.enqueue_event(
            new_text_status_update_event(
                task_id=task.id,
                context_id=task.context_id,
                state=TaskState.TASK_STATE_WORKING,
                text="Analyzing..."
            )
        )

        user_msg = context.message.parts[0].text or "" if context.message.parts else ""
        response = self._langgraph_answer(user_msg)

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

    def _langgraph_answer(self, question: str) -> str:
        q = question.lower().strip()
        
        if "reverse" in q and "string" in q:
            return """
ANALYSIS: Reversing a String

STEP 1: Problem
Input: "hello" -> Output: "olleh"

STEP 2: Approaches
A. s[::-1] - Best (fast, Pythonic)
B. ''.join(reversed(s)) - Good (explicit)
C. loop - Slow, avoid

STEP 3: Recommendation
Use slicing:

s = "hello"
result = s[::-1]  # "olleh"
"""
        elif "list" in q and "python" in q:
            return """
ANALYSIS: Python Lists

STEP 1: Operations
- append() - add to end
- pop() - remove from end
- sort() - sort in place

STEP 2: State Changes
[1,2,3] + [4] = [1,2,3,4]

STEP 3: Best Practices
- Use list comprehension
- Prefer built-in methods
"""
        elif "function" in q and "python" in q:
            return """
ANALYSIS: Python Functions

STEP 1: Structure
def name(params):
    return value

STEP 2: Types
- Required: def f(x)
- Default: def f(x, d=1)
- *args: def f(*args)
- **kwargs: def f(**kwargs)

STEP 3: State
Function = state transformer
"""
        elif "api" in q and "rest" in q:
            return """
ANALYSIS: REST API

STEP 1: Methods
GET = read
POST = create
PUT = update
DELETE = delete

STEP 2: State Machine
Request -> Validate -> Process -> Response

STEP 3: Status Codes
200 = OK, 201 = Created
400 = Bad Request
404 = Not Found
500 = Server Error
"""
        else:
            return "Analysis: Your question requires more context. Try asking about Python, APIs, or specific topics."

    async def cancel(self, context: RequestContext) -> None:
        pass


def create_agent_card():
    from a2a.types import AgentCard, AgentCapabilities, AgentInterface, AgentSkill
    return AgentCard(
        name="LangGraph Analyzer",
        description="Step-by-step analysis",
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        version="1.0.0",
        capabilities=AgentCapabilities(streaming=True),
        supported_interfaces=[
            AgentInterface(protocol_binding="JSONRPC", url="http://localhost:9003/a2a/jsonrpc/"),
        ],
        skills=[AgentSkill(id="analysis", name="Analyzer", description="Step-by-step")],
    )


def create_app():
    from a2a.server.request_handlers import DefaultRequestHandler
    from a2a.server.tasks import InMemoryTaskStore
    from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
    from starlette.applications import Starlette
    import uvicorn

    agent_card = create_agent_card()
    task_store = InMemoryTaskStore()
    handler = DefaultRequestHandler(
        agent_executor=LangGraphStyleExecutor(),
        task_store=task_store,
        agent_card=agent_card,
    )
    routes = create_agent_card_routes(agent_card) + create_jsonrpc_routes(handler, "/a2a/jsonrpc/")
    return Starlette(routes=routes)


if __name__ == "__main__":
    import uvicorn
    print("Starting LangGraph Agent on port 9003...")
    uvicorn.run(create_app(), host="127.0.0.1", port=9003)