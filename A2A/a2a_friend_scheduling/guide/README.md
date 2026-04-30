# A2A Protocol 1.0 - Complete Guide

This guide explains the Agent-to-Agent (A2A) Protocol v1.0 implementation used in this project.

## Table of Contents

1. [A2A Protocol Overview](./01_protocol_overview.md) - What is A2A?
2. [Event Queue System](./02_event_queue.md) - How events flow between agents
3. [Task Lifecycle](./03_task_lifecycle.md) - How tasks move through states
4. [AgentExecutor Interface](./04_agent_executor.md) - The core interface agents implement
5. [Helper Functions](./05_helper_functions.md) - Utility functions for event creation
6. [Migration from 0.3 to 1.0](./06_migration_guide.md) - What changed and why

## Quick Reference

```python
# OLD (v0.3) - Using TaskUpdater
updater = TaskUpdater(event_queue, task_id, context_id)
await updater.submit()
await updater.start_work()
await updater.update_status(TaskState.WORKING, message=...)
await updater.add_artifact(parts)
await updater.complete()

# NEW (v1.0) - Using EventQueue directly
task = new_task_from_user_message(context.message)
await event_queue.enqueue_event(task)  # MUST be first!
await event_queue.enqueue_event(new_text_status_update_event(...))
await event_queue.enqueue_event(new_text_artifact_update_event(...))
await event_queue.enqueue_event(new_text_status_update_event(..., COMPLETED))
```

## Key Concepts

| Concept | Description |
|---------|-------------|
| **Agent** | An AI service that can receive tasks and return results |
| **Task** | A unit of work with lifecycle states (submitted, working, completed, etc.) |
| **Event** | A message about task state change (status update, artifact, etc.) |
| **EventQueue** | Queue that delivers events between Host and Agent |
| **AgentExecutor** | Interface that agents implement to handle tasks |

## Architecture

```
Host Agent (port 8000)
       |
       | A2A Protocol (JSON-RPC over HTTP/SSE)
       v
Remote Agent (e.g., Karley on port 10002)
       |
       | Internal
       v
AgentExecutor.execute(context, event_queue)
       |
       | Events via EventQueue
       v
Task Lifecycle
```

Start with [01_protocol_overview.md](./01_protocol_overview.md) to begin learning.