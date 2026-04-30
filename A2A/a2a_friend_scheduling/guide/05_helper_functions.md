# 05 - Helper Functions

## What are Helpers?

The A2A SDK provides **helper functions** that make it easy to create common events. They're in `a2a.helpers`:

```python
from a2a.helpers import (
    new_task_from_user_message,
    new_text_status_update_event,
    new_text_artifact_update_event,
)
```

## new_task_from_user_message

Creates a Task from the incoming user message.

```python
from a2a.helpers import new_task_from_user_message

# Most common usage
task = new_task_from_user_message(context.message)

# Returns a Task object with:
# - task.id - unique ID
# - task.context_id - session ID
# - task.message - the user's message
# - task.status.state = SUBMITTED
```

**When to use:**
- At the start of `execute()` method
- Creates the task that holds the work

```python
async def execute(self, context, event_queue):
    # Create task from incoming message
    task = context.current_task or new_task_from_user_message(context.message)
    await event_queue.enqueue_event(task)
    # ... continue processing
```

## new_text_status_update_event

Creates a status update event with text message.

```python
from a2a.types.a2a_pb2 import TaskState
from a2a.helpers import new_text_status_update_event

# Working state
event = new_text_status_update_event(
    task_id=task.id,
    context_id=task.context_id,
    state=TaskState.TASK_STATE_WORKING,
    text="Processing your request..."
)

# Completed state
event = new_text_status_update_event(
    task_id=task.id,
    context_id=task.context_id,
    state=TaskState.TASK_STATE_COMPLETED,
    text="Done!"
)

# Input required
event = new_text_status_update_event(
    task_id=task.id,
    context_id=task.context_id,
    state=TaskState.TASK_STATE_INPUT_REQUIRED,
    text="What date would you prefer?"
)
```

**Task States** (from `a2a.types.a2a_pb2`):

```python
TaskState.TASK_STATE_SUBMITTED       # Task received
TaskState.TASK_STATE_WORKING        # Processing
TaskState.TASK_STATE_INPUT_REQUIRED  # Need user input
TaskState.TASK_STATE_COMPLETED     # Success
TaskState.TASK_STATE_FAILED       # Error
TaskState.TASK_STATE_CANCELLED   # Cancelled
```

## new_text_artifact_update_event

Creates an artifact (result) event with text content.

```python
from a2a.helpers import new_text_artifact_update_event

# Basic usage
event = new_text_artifact_update_event(
    task_id=task.id,
    context_id=task.context_id,
    name="result",              # Artifact name
    text="Your schedule is ready!"
)

# With additional metadata
event = new_text_artifact_update_event(
    task_id=task.id,
    context_id=task.context_id,
    name="schedule",
    text="Monday: 9am, Tuesday: 10am",
    metadata={"format": "text"}
)
```

**What is an Artifact?**
- The actual result data from the agent
- Can be text, JSON, or binary (file)
- Different from status which is just progress

## Complete Example

```python
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.types import Task
from a2a.types.a2a_pb2 import TaskState
from a2a.helpers import (
    new_task_from_user_message,
    new_text_status_update_event,
    new_text_artifact_update_event,
)

class MyAgentExecutor(AgentExecutor):
    async def execute(self, context: RequestContext, event_queue: EventQueue):
        # 1. Create task (ALWAYS first!)
        task = context.current_task or new_task_from_user_message(context.message)
        await event_queue.enqueue_event(task)
        
        # 2. Signal we're working
        await event_queue.enqueue_event(
            new_text_status_update_event(
                task_id=task.id,
                context_id=task.context_id,
                state=TaskState.TASK_STATE_WORKING,
                text="Thinking..."
            )
        )
        
        # 3. Process the request
        query = context.get_user_input()
        result = await self.process(query)
        
        # 4. Send the result as artifact
        await event_queue.enqueue_event(
            new_text_artifact_update_event(
                task_id=task.id,
                context_id=task.context_id,
                name="result",
                text=result
            )
        )
        
        # 5. Mark complete
        await event_queue.enqueue_event(
            new_text_status_update_event(
                task_id=task.id,
                context_id=task.context_id,
                state=TaskState.TASK_STATE_COMPLETED,
                text="Done!"
            )
        )
```

## Required Imports Summary

```python
# Task and helpers
from a2a.types import Task
from a2a.helpers import (
    new_task_from_user_message,
    new_text_status_update_event,
    new_text_artifact_update_event,
)

# Task states
from a2a.types.a2a_pb2 import TaskState

# Error handling
from a2a.utils.errors import (
    InternalError,
    InvalidParamsError,
    UnsupportedOperationError,
)

# Interface
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
```

## Next

Migration guide: [06_migration_guide.md](./06_migration_guide.md)