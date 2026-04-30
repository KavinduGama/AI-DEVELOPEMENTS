# 04 - AgentExecutor Interface

## What is AgentExecutor?

**AgentExecutor** is the core interface that every A2A agent must implement. It's how the A2A server communicates with your AI agent.

```python
from a2a.server.agent_execution import AgentExecutor

class MyAgentExecutor(AgentExecutor):
    async def execute(self, context, event_queue):
        # Your agent logic here
        pass
```

## The Interface

```python
class AgentExecutor(ABC):
    """Main interface for agent execution."""
    
    @abstractmethod
    async def execute(
        self, 
        context: RequestContext, 
        event_queue: EventQueue
    ) -> None:
        """Execute a task and send events."""
        pass
    
    @abstractmethod
    async def cancel(
        self, 
        context: RequestContext, 
        event_queue: EventQueue
    ) -> None:
        """Handle task cancellation."""
        pass
```

## The Two Methods

### 1. execute(context, event_queue)

Called when a task arrives. Your agent:
1. Receives the user's request via context
2. Processes it (call AI, run logic, etc.)
3. Sends events back via event_queue

```python
async def execute(self, context, event_queue):
    # Get user's message
    query = context.get_user_input()
    
    # Process with your AI
    result = await self.agent.run(query)
    
    # Send result back
    await event_queue.enqueue_event(
        new_text_artifact_update_event(...)
    )
    
    # Mark complete
    await event_queue.enqueue_event(
        new_text_status_update_event(..., COMPLETED)
    )
```

### 2. cancel(context, event_queue)

Called when user cancels. You can:
- Stop ongoing work
- Clean up resources
- Send cancellation event

```python
async def cancel(self, context, event_queue):
    # Optional: implement cancellation
    await self.agent.stop()
    await event_queue.enqueue_event(
        new_text_status_update_event(
            task_id=task.id,
            context_id=task.context_id,
            state=TaskState.TASK_STATE_CANCELLED
        )
    )
    
    # Or raise unsupported
    raise UnsupportedOperationError()
```

## RequestContext

The context contains everything about the incoming request:

```python
class RequestContext:
    task_id: str              # Unique task ID
    context_id: str           # Session/conversation ID
    message: Message         # User's message (parts)
    current_task: Task       # If task already exists
    
    def get_user_input(self) -> str:
        """Extract text from message."""
        pass
```

## EventQueue

The queue for sending events back:

```python
class EventQueue:
    async def enqueue_event(self, event):
        """Send an event back to the caller."""
        pass
```

## Putting It Together

Here's a complete example:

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
    def __init__(self):
        self.agent = MyAI()
    
    async def execute(self, context: RequestContext, event_queue: EventQueue):
        # 1. Validate
        if not context.task_id or not context.context_id:
            raise ValueError("Missing task_id or context_id")
        if not context.message:
            raise ValueError("Missing message")
        
        # 2. Create task
        task = context.current_task or new_task_from_user_message(context.message)
        await event_queue.enqueue_event(task)
        
        # 3. Get user input
        query = context.get_user_input()
        
        # 4. Process
        result = await self.agent.run(query)
        
        # 5. Send artifact
        await event_queue.enqueue_event(
            new_text_artifact_update_event(
                task_id=task.id,
                context_id=task.context_id,
                name="result",
                text=result
            )
        )
        
        # 6. Complete
        await event_queue.enqueue_event(
            new_text_status_update_event(
                task_id=task.id,
                context_id=task.context_id,
                state=TaskState.TASK_STATE_COMPLETED,
                text="Done!"
            )
        )
    
    async def cancel(self, context, event_queue):
        raise UnsupportedOperationError()
```

## Error Handling

Use built-in error types:

```python
from a2a.utils.errors import (
    InternalError,           # 500 - Server error
    InvalidParamsError,      # 400 - Bad input
    UnsupportedOperationError, # 501 - Not implemented
)

# Example
try:
    result = await self.agent.run(query)
except ValueError as e:
    raise InvalidParamsError(error_message=str(e))
except Exception as e:
    raise InternalError(error=e)
```

## Next

Learn the helper functions: [05_helper_functions.md](./05_helper_functions.md)