# 06 - Migration from 0.3 to 1.0

## Overview

This guide explains what changed between A2A SDK v0.3 and v1.0, and why the migration was needed.

## Version History

| Version | Key Change |
|---------|------------|
| 0.3 | Initial release with TaskUpdater |
| 1.0 | Direct EventQueue, Task-first required |

## The Key Difference

### v0.3 (Old - Deprecated)

```python
# Using TaskUpdater
from a2a.server.tasks import TaskUpdater

async def execute(self, context, event_queue):
    updater = TaskUpdater(event_queue, context.task_id, context.context_id)
    await updater.submit()
    await updater.start_work()
    await updater.update_status(TaskState.WORKING, message=...)
    await updater.add_artifact(parts)
    await updater.complete()
```

### v1.0 (Current)

```python
# Using EventQueue directly
from a2a.helpers import (
    new_task_from_user_message,
    new_text_status_update_event,
    new_text_artifact_update_event,
)

async def execute(self, context, event_queue):
    task = new_task_from_user_message(context.message)
    await event_queue.enqueue_event(task)
    await event_queue.enqueue_event(new_text_status_update_event(...))
    await event_queue.enqueue_event(new_text_artifact_update_event(...))
    await event_queue.enqueue_event(new_text_status_update_event(..., COMPLETED))
```

## What Changed

### 1. Task Creation

| v0.3 | v1.0 |
|------|------|
| `TaskUpdater(task_id, context_id)` | `new_task_from_user_message(message)` |

**Why:** The task now comes from the incoming message. The message IS the task.

### 2. Status Updates

| v0.3 | v1.0 |
|------|------|
| `await updater.update_status(WORKING, message=...)` | `await event_queue.enqueue_event(new_text_status_update_event(...))` |

**Why:** Direct control over events allows streaming without abstraction.

### 3. Artifacts

| v0.3 | v1.0 |
|------|------|
| `await updater.add_artifact(parts)` | `await event_queue.enqueue_event(new_text_artifact_update_event(...))` |

**Why:** Named artifacts with metadata support.

### 4. Completion

| v0.3 | v1.0 |
|------|------|
| `await updater.complete()` | `await event_queue.enqueue_event(new_text_status_update_event(..., COMPLETED))` |

**Why:** Complete is just another status event.

## The Task-First Rule

**Critical change in v1.0:**

```python
# ❌ WRONG - Will error!
await event_queue.enqueue_event(status_update)  # No task!
await event_queue.enqueue_event(task)

# ✅ CORRECT - Task first!
await event_queue.enqueue_event(task)  # Always first!
await event_queue.enqueue_event(status_update)
```

Error message: "Agent should enqueue Task before TaskStatusUpdateEvent event"

## Import Changes

### Old imports (v0.3)

```python
from a2a.server.tasks import TaskUpdater
from a2a.types.a2a_pb2 import TaskState
from a2a.utils.errors import ServerError
```

### New imports (v1.0)

```python
from a2a.types import Task
from a2a.types.a2a_pb2 import TaskState
from a2a.helpers import (
    new_task_from_user_message,
    new_text_status_update_event,
    new_text_artifact_update_event,
)
from a2a.utils.errors import InternalError
```

## Error Class Changes

| v0.3 | v1.0 | Notes |
|------|------|-------|
| `ServerError` | `InternalError` | Same meaning |

## The Migration Steps

For each agent executor:

1. **Add imports:**
   ```python
   from a2a.types import Task
   from a2a.helpers import (
       new_task_from_user_message,
       new_text_status_update_event,
       new_text_artifact_update_event,
   )
   ```

2. **Remove TaskUpdater:**
   ```python
   # Delete:
   # updater = TaskUpdater(...)
   # await updater.submit()
   # await updater.start_work()
   ```

3. **Create task first:**
   ```python
   task = new_task_from_user_message(context.message)
   await event_queue.enqueue_event(task)
   ```

4. **Replace updater calls with EventQueue:**
   ```python
   # Replace: await updater.update_status(...)
   # With:
   await event_queue.enqueue_event(
       new_text_status_update_event(...)
   )
   
   # Replace: await updater.add_artifact(parts)
   # With:
   await event_queue.enqueue_event(
       new_text_artifact_update_event(...)
   )
   
   # Replace: await updater.complete()
   # With:
   await event_queue.enqueue_event(
       new_text_status_update_event(..., COMPLETED)
   )
   ```

## Why the Change?

1. **Simplicity** - Direct EventQueue is simpler than TaskUpdater abstraction
2. **Control** - Agents have full control over event timing
3. **Streaming** - Makes incremental updates easier
4. **Standard** - Follows the JSON-RPC event pattern more closely
5. **Required** - v1.0 spec requires Task first

## File Changes Summary

This project changed these files:

| File | Change |
|------|--------|
| `karley_agent_adk/agent_executor.py` | TaskUpdater → EventQueue |
| `nate_agent_crewai/agent_executor.py` | TaskUpdater → EventQueue |
| `kaitlynn_agent_langgraph/app/agent_executor.py` | TaskUpdater → EventQueue |
| `host_agent_adk/server.py` | DefaultRequestHandler signature |
| All `pyproject.toml` | `a2a-sdk>=0.2.5` → `a2a-sdk>=1.0.0` |

## Validation

To verify your migration:

```bash
# Run each agent's venv
.venv\Scripts\python.exe -c "from agent_executor import *; print('OK')"

# Test full stack
# Open browser to http://localhost:8000
# Send request to each agent
```

## Next

You now understand A2A 1.0! Continue learning:

- [A2A Official Spec](https://google.github.io/a2a-protocol/) - Full specification
- [AI Agents ADK](https://google.github.io/a2a-adk-python/) - Google's ADK for building agents
- Explore the code in each agent directory to see real implementations