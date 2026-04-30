import asyncio
import logging
from collections.abc import AsyncGenerator

from a2a.server.agent_execution import AgentExecutor
from a2a.server.agent_execution.context import RequestContext
from a2a.server.events.event_queue import EventQueue
from a2a.server.tasks import TaskUpdater
from a2a.types.a2a_pb2 import (
    Part,
    TaskState,
)
from a2a.types import Task
from a2a.helpers import new_task_from_user_message, new_text_artifact_update_event, new_text_status_update_event
from a2a.utils.errors import UnsupportedOperationError, InternalError
from google.adk import Runner
from google.adk.events import Event
from google.genai import types

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)


class KarleyAgentExecutor(AgentExecutor):
    """An AgentExecutor that runs Karley's ADK-based Agent."""

    def __init__(self, runner: Runner):
        self.runner = runner
        self._running_sessions = {}

    def _run_agent(
        self, session_id, new_message: types.Content
    ) -> AsyncGenerator[Event, None]:
        return self.runner.run_async(
            session_id=session_id, user_id="karley_agent", new_message=new_message
        )

    async def _process_request(
        self,
        new_message: types.Content,
        session_id: str,
        task_id: str,
        context_id: str,
        event_queue: EventQueue,
    ) -> None:
        session_obj = await self._upsert_session(session_id)
        session_id = session_obj.id

        async for event in self._run_agent(session_id, new_message):
            if event.is_final_response():
                parts = convert_genai_parts_to_a2a(
                    event.content.parts if event.content and event.content.parts else []
                )
                logger.debug("Yielding final response: %s", parts)
                await event_queue.enqueue_event(
                    new_text_artifact_update_event(
                        task_id=task_id,
                        context_id=context_id,
                        name="result",
                        text=parts[0].text if parts and parts[0].text else str(parts)
                    )
                )
                await event_queue.enqueue_event(
                    new_text_status_update_event(
                        task_id=task_id,
                        context_id=context_id,
                        state=TaskState.TASK_STATE_COMPLETED,
                        text="Done!"
                    )
                )
                break
            if not event.get_function_calls():
                logger.debug("Yielding update response")
                text = ""
                if event.content and event.content.parts:
                    for p in event.content.parts:
                        if p.text:
                            text += p.text + " "
                if text:
                    await event_queue.enqueue_event(
                        new_text_status_update_event(
                            task_id=task_id,
                            context_id=context_id,
                            state=TaskState.TASK_STATE_WORKING,
                            text=text.strip()
                        )
                    )
            else:
                logger.debug("Skipping event")

    async def execute(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ):
        if not context.task_id or not context.context_id:
            raise ValueError("RequestContext must have task_id and context_id")
        if not context.message:
            raise ValueError("RequestContext must have a message")

        # Create and enqueue Task FIRST (required by A2A v1.0)
        task = context.current_task or new_task_from_user_message(context.message)
        await event_queue.enqueue_event(task)
        
        # Then process the request
        await self._process_request(
            types.UserContent(
                parts=convert_a2a_parts_to_genai(context.message.parts),
            ),
            context.context_id,
            task.id,
            task.context_id,
            event_queue,
        )

    async def cancel(self, context: RequestContext, event_queue: EventQueue):
        raise InternalError(error=UnsupportedOperationError())

    async def _upsert_session(self, session_id: str):
        session = await self.runner.session_service.get_session(
            app_name=self.runner.app_name, user_id="karley_agent", session_id=session_id
        )
        if session is None:
            session = await self.runner.session_service.create_session(
                app_name=self.runner.app_name,
                user_id="karley_agent",
                session_id=session_id,
            )
        if session is None:
            raise RuntimeError(f"Failed to get or create session: {session_id}")
        return session


def convert_a2a_parts_to_genai(parts: list[Part]) -> list[types.Part]:
    """Convert a list of A2A Part types into a list of Google Gen AI Part types."""
    return [convert_a2a_part_to_genai(part) for part in parts]


def convert_a2a_part_to_genai(part: Part) -> types.Part:
    """Convert a single A2A Part type into a Google Gen AI Part type."""
    if part.HasField("text"):
        return types.Part(text=part.text)
    if part.HasField("url"):
        return types.Part(
            file_data=types.FileData(
                file_uri=part.url, mime_type=part.media_type
            )
        )
    if part.HasField("data"):
        return types.Part(
            inline_data=types.Blob(
                data=part.data,
                mime_type=part.media_type or "application/octet-stream",
            )
        )
    raise ValueError(f"Unsupported part type: {part}")


def convert_genai_parts_to_a2a(parts: list[types.Part]) -> list[Part]:
    """Convert a list of Google Gen AI Part types into a list of A2A Part types."""
    return [
        convert_genai_part_to_a2a(part)
        for part in parts
        if (part.text or part.file_data or part.inline_data)
    ]


def convert_genai_part_to_a2a(part: types.Part) -> Part:
    """Convert a single Google Gen AI Part type into an A2A Part type."""
    if part.text:
        return Part(text=part.text)
    if part.file_data:
        if not part.file_data.file_uri:
            raise ValueError("File URI is missing")
        return Part(
            url=part.file_data.file_uri,
            media_type=part.file_data.mime_type,
        )
    if part.inline_data:
        if not part.inline_data.data:
            raise ValueError("Inline data is missing")
        return Part(
            data=part.inline_data.data,
            media_type=part.inline_data.mime_type,
        )
    raise ValueError(f"Unsupported part type: {part}")
