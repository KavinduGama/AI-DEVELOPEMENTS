"""
CrewAI-style Agent - "The Team Leader"  
- Detailed, thorough answers
- Multi-step explanations
- Uses agent crews pattern
"""
import asyncio
from uuid import uuid4

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.types import TaskState, Role
from a2a.helpers import (
    new_task_from_user_message,
    new_text_artifact_update_event,
    new_text_status_update_event,
)


class CrewAIStyleExecutor(AgentExecutor):
    """
    Simulates CrewAI agent style:
    - Detailed, thorough responses
    - Multi-step approach
    - Uses agent roles
    """

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task = context.current_task or new_task_from_user_message(context.message)
        await event_queue.enqueue_event(task)

        await event_queue.enqueue_event(
            new_text_status_update_event(
                task_id=task.id,
                context_id=task.context_id,
                state=TaskState.TASK_STATE_WORKING,
                text="CrewAI Agent: Analyzing request..."
            )
        )

        user_msg = ""
        if context.message.parts:
            user_msg = context.message.parts[0].text or ""

        response = self._crewai_style_answer(user_msg)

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

    def _crewai_style_answer(self, question: str) -> str:
        """CrewAI style: Detailed, multi-step"""
        q = question.lower().strip()
        
        if "reverse" in q and "string" in q:
            return """
## CrewAI Approach: Reversing a String

### Step 1: Understand the Problem
We need to reverse a string in Python - this means reading it backwards.

### Step 2: Multiple Solutions

**Option 1: Slicing (Recommended)**
```python
s = "hello"
reversed_s = s[::-1]
print(reversed_s)  # "olleh"
```

**Option 2: Using reversed()**
```python
s = "hello"
reversed_s = ''.join(reversed(s))
```

**Option 3: Manual Loop**
```python
s = "hello"
reversed_s = ""
for char in s:
    reversed_s = char + reversed_s
```

### Step 3: When to Use Each
- Slicing: Best for performance
- reversed(): Clean, readable
- Loop: When you need more control

### Result
All methods produce: "olleh"
"""
        elif "list" in q and "python" in q:
            return """
## Python Lists - Complete Guide

### Overview
Lists are ordered, mutable collections in Python.

### Common Operations

**Creation:**
```python
my_list = [1, 2, 3]
empty = []
```

**Adding Elements:**
- `append()` - Add to end
- `insert()` - Add at position
- `extend()` - Add multiple

**Removing Elements:**
- `remove()` - Remove by value
- `pop()` - Remove by index
- `del` - Delete by index

**Useful Methods:**
- `sort()` - Sort in place
- `reverse()` - Reverse in place
- `count()` - Count occurrences

### Best Practices
1. Use list comprehension for transformations
2. Prefer built-in methods over loops
3. Watch for index errors
"""
        elif "function" in q and "python" in q:
            return """
## Python Functions - Complete Guide

### Definition
```python
def function_name(parameters):
    # code
    return value
```

### Types of Parameters

**1. Required:**
```python
def greet(name):
    print(f"Hello, {name}!")
```

**2. Default:**
```python
def greet(name, greeting="Hello"):
    print(f"{greeting}, {name}!")
```

**3. *args (variable):**
```python
def sum_all(*numbers):
    return sum(numbers)
```

**4. **kwargs (keyword):**
```python
def config(**settings):
    for key, value in settings.items():
        print(f"{key}: {value}")
```

### Return Values
- Can return single value
- Can return multiple as tuple
- Can return None (implicit)
"""
        elif "api" in q and "rest" in q:
            return """
## REST API - Complete Guide

### What is REST?
Representational State Transfer - an architectural style for APIs.

### HTTP Methods

| Method | Purpose | Example |
|--------|---------|----------|
| GET | Read | GET /users |
| POST | Create | POST /users |
| PUT | Update (full) | PUT /users/1 |
| PATCH | Update (partial) | PATCH /users/1 |
| DELETE | Delete | DELETE /users/1 |

### Status Codes

- 200: Success
- 201: Created
- 400: Bad Request
- 401: Unauthorized
- 404: Not Found
- 500: Server Error

### Best Practices
1. Use nouns for resources: /users not /getUsers
2. Version your API: /v1/users
3. Use pagination: /users?page=2
4. Return appropriate status codes
"""
        else:
            return f"""
## Question: {question}

### Analysis
Your question requires a detailed answer. Let me break this down:

1. **Understanding the problem**
   - This appears to be about: {question}

2. **Key points to consider**
   - Context matters
   - There may be multiple approaches
   - Best practices should be followed

3. **Recommendation**
   For more specific guidance, please ask a more detailed question!
"""

    async def cancel(self, context: RequestContext) -> None:
        pass


def create_agent_card():
    from a2a.types import AgentCard, AgentCapabilities, AgentInterface, AgentSkill
    return AgentCard(
        name="CrewAI Team Agent",
        description="Detailed, thorough answers like CrewAI",
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        version="1.0.0",
        capabilities=AgentCapabilities(streaming=True),
        supported_interfaces=[
            AgentInterface(
                protocol_binding="JSONRPC",
                url="http://localhost:9002/a2a/jsonrpc/",
            ),
        ],
        skills=[
            AgentSkill(
                id="detailed-coding",
                name="Detailed Coding Helper",
                description="Thorough coding explanations",
            )
        ],
    )


def create_app():
    from a2a.types import AgentCard, AgentCapabilities, AgentInterface, AgentSkill
    from a2a.server.request_handlers import DefaultRequestHandler
    from a2a.server.tasks import InMemoryTaskStore
    from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
    from starlette.applications import Starlette
    import uvicorn

    agent_card = create_agent_card()
    task_store = InMemoryTaskStore()
    handler = DefaultRequestHandler(
        agent_executor=CrewAIStyleExecutor(),
        task_store=task_store,
        agent_card=agent_card,
    )

    routes = create_agent_card_routes(agent_card) + create_jsonrpc_routes(handler, "/a2a/jsonrpc/")
    return Starlette(routes=routes)


if __name__ == "__main__":
    import uvicorn
    print("Starting CrewAI Agent on port 9002...")
    app = create_app()
    uvicorn.run(app, host="127.0.0.1", port=9002)