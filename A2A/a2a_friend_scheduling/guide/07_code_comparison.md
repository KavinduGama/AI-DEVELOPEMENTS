# 07 - Code Comparison Examples

## Comparing Old vs New Code

This file shows the actual code changes made to each agent in this project.

## BEFORE (v0.3) - Using TaskUpdater

### Karley (ADK)

```python
# karley_agent_adk/agent_executor.py (BEFORE)
async def execute(self, context: RequestContext, event_queue: EventQueue):
    updater = TaskUpdater(event_queue, context.task_id, context.context_id)
    await updater.submit()
    await updater.start_work()
    
    await self._process_request(
        types.UserContent(...),
        context.context_id,
        updater,
    )
```

## AFTER (v1.0) - Using EventQueue

### Karley (ADK)

```python
# karley_agent_adk/agent_executor.py (AFTER)
async def execute(self, context: RequestContext, event_queue: EventQueue):
    # Step 1: Create task first!
    task = context.current_task or new_task_from_user_message(context.message)
    await event_queue.enqueue_event(task)
    
    # Step 2: Process request
    await self._process_request(
        types.UserContent(...),
        context.context_id,
        task.id,
        task.context_id,
        event_queue,
    )

async def _process_request(self, new_message, session_id, task_id, context_id, event_queue):
    # ... run agent ...
    
    # Step 3: Send artifact
    await event_queue.enqueue_event(
        new_text_artifact_update_event(
            task_id=task_id,
            context_id=context_id,
            name="result",
            text=result
        )
    )
    
    # Step 4: Mark complete
    await event_queue.enqueue_event(
        new_text_status_update_event(
            task_id=task_id,
            context_id=context_id,
            state=TaskState.TASK_STATE_COMPLETED,
            text="Done!"
        )
    )
```

## Nate (CrewAI) - Comparison

### BEFORE

```python
# nate_agent_crewai/agent_executor.py (BEFORE)
async def execute(self, context, event_queue):
    updater = TaskUpdater(event_queue, context.task_id, context.context_id)
    await updater.submit()
    await updater.start_work()
    
    result = self.agent.invoke(query)
    
    parts = [Part(text=result)]
    await updater.add_artifact(parts)
    await updater.complete()
```

### AFTER

```python
# nate_agent_crewai/agent_executor.py (AFTER)
async def execute(self, context, event_queue):
    # Task first!
    task = context.current_task or new_task_from_user_message(context.message)
    await event_queue.enqueue_event(task)
    
    # Working status
    await event_queue.enqueue_event(
        new_text_status_update_event(
            task_id=task.id,
            context_id=task.context_id,
            state=TaskState.TASK_STATE_WORKING,
            text="Processing request..."
        )
    )
    
    # Do work
    result = self.agent.invoke(query)
    
    # Send artifact
    await event_queue.enqueue_event(
        new_text_artifact_update_event(
            task_id=task.id,
            context_id=task.context_id,
            name="result",
            text=result
        )
    )
    
    # Complete
    await event_queue.enqueue_event(
        new_text_status_update_event(
            task_id=task.id,
            context_id=task.context_id,
            state=TaskState.TASK_STATE_COMPLETED,
            text="Done!"
        )
    )
```

## Kaitlynn (LangGraph) - Comparison

### BEFORE

```python
# kaitlynn_agent_langgraph/app/agent_executor.py (BEFORE)
async def execute(self, context, event_queue):
    updater = TaskUpdater(event_queue, context.task_id, context.context_id)
    await updater.submit()
    await updater.start_work()
    
    async for item in self.agent.stream(query, context.context_id):
        if not is_task_complete and not require_user_input:
            await updater.update_status(
                TaskState.TASK_STATE_WORKING,
                message=updater.new_agent_message(parts),
            )
        elif require_user_input:
            await updater.update_status(
                TaskState.TASK_STATE_INPUT_REQUIRED,
                message=updater.new_agent_message(parts),
            )
        else:
            await updater.add_artifact(parts, name="scheduling_result")
            await updater.complete()
```

### AFTER

```python
# kaitlynn_agent_langgraph/app/agent_executor.py (AFTER)
async def execute(self, context, event_queue):
    # Task first!
    task = context.current_task or new_task_from_user_message(context.message)
    await event_queue.enqueue_event(task)
    
    # Working status
    await event_queue.enqueue_event(
        new_text_status_update_event(
            task_id=task.id,
            context_id=task.context_id,
            state=TaskState.TASK_STATE_WORKING,
            text="Processing request..."
        )
    )
    
    # Stream results
    async for item in self.agent.stream(query, context.context_id):
        if not is_task_complete and not require_user_input:
            await event_queue.enqueue_event(
                new_text_status_update_event(
                    task_id=task.id,
                    context_id=task.context_id,
                    state=TaskState.TASK_STATE_WORKING,
                    text=content
                )
            )
        elif require_user_input:
            await event_queue.enqueue_event(
                new_text_status_update_event(
                    task_id=task.id,
                    context_id=task.context_id,
                    state=TaskState.TASK_STATE_INPUT_REQUIRED,
                    text=content
                )
            )
        else:
            await event_queue.enqueue_event(
                new_text_artifact_update_event(
                    task_id=task.id,
                    context_id=task.context_id,
                    name="scheduling_result",
                    text=content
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
```

## Import Changes

### BEFORE (v0.3)

```python
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import TaskUpdater
from a2a.types.a2a_pb2 import Part
from a2a.utils.errors import ServerError
```

### AFTER (v1.0)

```python
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.types import Task
from a2a.types.a2a_pb2 import Part, TaskState
from a2a.helpers import (
    new_task_from_user_message,
    new_text_status_update_event,
    new_text_artifact_update_event,
)
from a2a.utils.errors import InternalError
```

## Pattern Summary

| Step | v0.3 Pattern | v1.0 Pattern |
|------|--------------|--------------|
| 1 | `TaskUpdater(event_queue, task_id, context_id)` | `task = new_task_from_user_message(message)` |
| 2 | `await updater.submit()` | `await event_queue.enqueue_event(task)` |
| 3 | `await updater.start_work()` | `await event_queue.enqueue_event(new_text_status_update_event(..., WORKING))` |
| 4 | `await updater.update_status(...)` | `await event_queue.enqueue_event(new_text_status_update_event(...))` |
| 5 | `await updater.add_artifact(parts)` | `await event_queue.enqueue_event(new_text_artifact_update_event(...))` |
| 6 | `await updater.complete()` | `await event_queue.enqueue_event(new_text_status_update_event(..., COMPLETED))` |

## The Key Insight

The **core pattern** is the same:
1. Create/identify task
2. Send status updates (progress)
3. Send artifact (result)
4. Send completion status

What changed is **how** we send these messages:
- v0.3: Through TaskUpdater abstraction
- v1.0: Directly through EventQueue

This gives agents more control and makes the protocol simpler to understand.