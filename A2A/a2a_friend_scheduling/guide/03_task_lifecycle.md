# 03 - Task Lifecycle

## What is a Task?

A **Task** represents a unit of work in A2A. It's the container that holds:
- The user's request (message)
- A unique ID
- Context ID (for session tracking)
- Current state

## Task States

A task moves through a lifecycle:

```
SUBMITTED → WORKING → INPUT_REQUIRED → COMPLETED
    │          │              │
    └──────────┴──────────────┴── FAILED
                     │
                     └─────────────── CANCELLED
```

| State | Description | When Used |
|-------|-------------|------------|
| SUBMITTED | Task received | Automatically when task is created |
| WORKING | Agent processing | During execution |
| INPUT_REQUIRED | Need more info | When agent has a question |
| COMPLETED | Success | Final result returned |
| FAILED | Error occurred | Something went wrong |
| CANCELLED | User cancelled | Task was cancelled |

## Creating a Task

There are two ways:

### 1. From the incoming request (most common)

```python
from a2a.helpers import new_task_from_user_message

# context.message comes from the HTTP request
task = new_task_from_user_message(context.message)
# task.id - unique task ID
# task.context_id - session/conversation ID
```

### 2. From context (if already exists)

```python
# If task already exists in context (e.g., streaming follow-up)
task = context.current_task or new_task_from_user_message(context.message)
```

## The Full Lifecycle Example

```python
from a2a.types import Task
from a2a.types.a2a_pb2 import TaskState
from a2a.helpers import (
    new_task_from_user_message,
    new_text_status_update_event,
    new_text_artifact_update_event,
)

async def execute(self, context, event_queue):
    # Step 1: Create task (SUBMITTED state)
    task = context.current_task or new_task_from_user_message(context.message)
    await event_queue.enqueue_event(task)
    
    # Step 2: Tell user we're working
    await event_queue.enqueue_event(
        new_text_status_update_event(
            task_id=task.id,
            context_id=task.context_id,
            state=TaskState.TASK_STATE_WORKING,
            text="Processing your request..."
        )
    )
    
    # Step 3: Do the actual work
    result = await self.agent.process(task.message)
    
    # Step 4: Return the result as artifact
    await event_queue.enqueue_event(
        new_text_artifact_update_event(
            task_id=task.id,
            context_id=task.context_id,
            name="result",
            text=result
        )
    )
    
    # Step 5: Mark as completed
    await event_queue.enqueue_event(
        new_text_status_update_event(
            task_id=task.id,
            context_id=task.context_id,
            state=TaskState.TASK_STATE_COMPLETED,
            text="Done!"
        )
    )
```

## Visual Timeline

```
Time →
─────────────────────────────────────────────────────────────────►

Host sends ──► Task ──► Status ──► Artifact ──► Status
request       (SUB)   (WORKING)   (result)    (COMPLETED)
                              
─────────────────────────────────────────────────────────────────►

Task State:  SUBMITTED → WORKING ───────────→ COMPLETED
```

## Task ID vs Context ID

| ID | Purpose |
|----|---------|
| **task_id** | Unique per task. Changes with each new task request. |
| **context_id** | Session/conversation ID. Stays same across related tasks. |

```python
# Single conversation, multiple tasks
context_id = "session-abc-123"  # Same throughout conversation

task_id = "task-001"  # First request
task_id = "task-002"  # Second request  
task_id = "task-003"  # Third request
```

## The Task Object

```python
# Task fields
{
    "id": "task-abc-123",           # Unique task ID
    "contextId": "context-xyz",     # Session ID
    "status": {
        "state": "SUBMITTED",       # Current state
        "message": "...",          # Optional status message
        ...
    },
    "message": {
        "role": "user",
        "parts": [{"text": "..."}]
    }
}
```

## Next

Learn about the AgentExecutor interface: [04_agent_executor.md](./04_agent_executor.md)