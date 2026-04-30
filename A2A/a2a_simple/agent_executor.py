import logging

from a2a.helpers import new_text_message, new_text_artifact_update_event, new_text_status_update_event, new_task_from_user_message
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.types import Role, TaskState

logger = logging.getLogger(__name__)


class GreetingAgentExecutor(AgentExecutor):
    """Simple greeting executor using helper utilities."""

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        # Get user message
        user_msg = ""
        if context.message.parts:
            user_msg = context.message.parts[0].text or ""

        # Send task first (required for task mode)
        task = context.current_task or new_task_from_user_message(context.message)
        await event_queue.enqueue_event(task)

        # Send working status
        await event_queue.enqueue_event(
            new_text_status_update_event(
                task_id=task.id,
                context_id=task.context_id,
                state=TaskState.TASK_STATE_WORKING,
                text="Processing..."
            )
        )

        # Generate response
        response = self._generate_response(user_msg)

        # Send artifact
        await event_queue.enqueue_event(
            new_text_artifact_update_event(
                task_id=task.id,
                context_id=task.context_id,
                name="result",
                text=response
            )
        )

        # Send completed status
        await event_queue.enqueue_event(
            new_text_status_update_event(
                task_id=task.id,
                context_id=task.context_id,
                state=TaskState.TASK_STATE_COMPLETED,
                text="Done!"
            )
        )

    def _generate_response(self, user_input: str) -> str:
        msg = user_input.lower().strip()
        if "hello" in msg or "hi" in msg or "hey" in msg:
            return "Hello! I am Kavindu's greeting agent!"
        elif "how are you" in msg:
            return "I'm doing great, thank you for asking!"
        elif "name" in msg:
            return "My name is Greeting Agent!"
        else:
            return f"You said: '{user_input}'. That's a nice message!"

    async def cancel(self, context: RequestContext) -> None:
        logger.info("Task cancelled")