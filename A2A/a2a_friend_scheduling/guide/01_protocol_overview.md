# 01 - A2A Protocol Overview

## What is A2A?

The **Agent-to-Agent (A2A) Protocol** is a standard for how AI agents communicate with each other. It defines:
- How tasks are sent and received
- How agents describe their capabilities (AgentCard)
- How responses are streamed back to the caller
- The lifecycle states a task goes through

## Why A2A?

Before A2A, every agent framework (ADK, CrewAI, LangGraph) had its own API. This meant:

```
Without A2A:
  ADK Agent <-> Custom API <-> CrewAI Agent
  LangGraph <-> Different API <-> ADK Agent
  
With A2A:
  Any Agent <-> A2A Protocol <-> Any Agent
```

## The Three Actors

### 1. Host (Server)
- The agent that receives user requests
- Acts as the A2A server
- Manages agent discovery via AgentCard

### 2. Agent (Remote)
- The AI that processes tasks
- Exposes an A2A endpoint
- Returns results via events

### 3. User (Client)
- Sends requests to the Host
- Receives streamed responses
- In our case: Web browser → Host at http://localhost:8000

## The Protocol Flow

```
1. User sends task to Host
   │
   ▼
2. Host looks up AgentCard for requested agent
   │
   ▼  
3. Host sends task to remote agent (Karley/Nate/Kaitlynn)
   │
   ▼
4. Remote Agent receives task → executes → returns events
   │
   ▼
5. Host streams events back to User
```

## Task States

A task moves through these states:

```
SUBMITTED → WORKING → (INPUT_REQUIRED) → COMPLETED | FAILED | CANCELLED
```

| State | Meaning |
|-------|---------|
| SUBMITTED | Task received, queued for processing |
| WORKING | Agent is actively processing |
| INPUT_REQUIRED | Agent needs more info from user |
| COMPLETED | Task finished successfully |
| FAILED | Task could not be completed |
| CANCELLED | Task was cancelled |

## Events vs Tasks

- **Task**: The overall unit of work (like an email)
- **Event**: A status update about that task (like email headers, body, read receipt)

The same task can generate multiple events over time.

## Next

Learn how events flow: [02_event_queue.md](./02_event_queue.md)