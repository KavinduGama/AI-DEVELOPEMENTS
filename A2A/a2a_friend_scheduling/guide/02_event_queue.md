# 02 - Event Queue System

## What is the EventQueue?

The **EventQueue** is the communication channel between the A2A Host server and the Agent. It's how:
- Tasks are delivered to agents
- Status updates are sent back
- Final results (artifacts) are returned

## How It Works

```python
# In the Host (server.py)
await event_queue.enqueue_event(task)
await event_queue.enqueue_event(status_update)
await event_queue.enqueue_event(artifact)

# In the Agent (agent_executor.py)  
await event_queue.enqueue_event(task)
await event_queue.enqueue_event(status_update)
await event_queue.enqueue_event(result)
```

The EventQueue handles:
1. Serializing events to JSON for transport
2. Delivering via Server-Sent Events (SSE)
3. Managing task lifecycle state

## Event Types

### 1. Task
The task itself - represents the work to be done.

```python
from a2a.helpers import new_task_from_user_message

task = new_task_from_user_message(context.message)
await event_queue.enqueue_event(task)
```

### 2. TaskStatusUpdateEvent
Status changes as the agent works.

```python
from a2a.helpers import new_text_status_update_event

# Working state
await event_queue.enqueue_event(
    new_text_status_update_event(
        task_id=task.id,
        context_id=task.context_id,
        state=TaskState.TASK_STATE_WORKING,
        text="Processing request..."
    )
)

# Completed state
await event_queue.enqueue_event(
    new_text_status_update_event(
        task_id=task.id,
        context_id=task.context_id,
        state=TaskState.TASK_STATE_COMPLETED,
        text="Done!"
    )
)
```

### 3. TaskArtifactUpdateEvent
The actual result data (text, files, etc.).

```python
from a2a.helpers import new_text_artifact_update_event

await event_queue.enqueue_event(
    new_text_artifact_update_event(
        task_id=task.id,
        context_id=task.context_id,
        name="result",
        text="Your schedule is ready!"
    )
)
```

## The Flow Diagram

```
                    EventQueue
                    ┌─────────┐
                    │         │
   ┌────────┐       │  ┌───┐  │       ┌────────┐
   │  Host  │◄─────►│Event│◄─────►│ Agent  │
   │ Server │       │Queue│       │Executor│
   └────────┘       │  └───┘  │       └────────┘
                    │         │
                    └─────────┘
```

## Why Direct EventQueue?

In v0.3, you used `TaskUpdater` which abstracted the EventQueue:

```python
# v0.3 (deprecated)
updater = TaskUpdater(event_queue, task_id, context_id)
await updater.submit()
await updater.add_artifact(parts)
```

In v1.0, you use EventQueue directly:

```python
# v1.0 (current)
task = new_task_from_user_message(message)
await event_queue.enqueue_event(task)
await event_queue.enqueue_event(new_text_artifact_update_event(...))
```

## Why Direct is Better

1. **More control** - You decide exactly when to emit events
2. **Streaming** - Events can be sent incrementally
3. **Flexibility** - Custom event types are easier

## The Task-First Rule

**Critical**: In v1.0, the Task MUST be enqueued BEFORE any status or artifact events.

```python
# ❌ WRONG - Will cause error!
await event_queue.enqueue_event(status_update)  # No task yet!
await event_queue.enqueue_event(task)

# ✅ CORRECT - Task comes first
await event_queue.enqueue_event(task)  # Task first!
await event_queue.enqueue_event(status_update)
```

Error if violated: "Agent should enqueue Task before TaskStatusUpdateEvent event"

## Next

Learn the task lifecycle: [03_task_lifecycle.md](./03_task_lifecycle.md)