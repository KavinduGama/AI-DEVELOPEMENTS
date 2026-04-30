"""
Run all 3 triple agents + client
"""
import asyncio
import threading
import time
import sys

# Add parent to path
sys.path.insert(0, ".")

def start_adk_agent():
    import uvicorn
    from starlette.applications import Starlette
    from adk_agent.agent import create_app as create_adk_app
    from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
    from a2a.server.request_handlers import DefaultRequestHandler
    from a2a.server.tasks import InMemoryTaskStore
    from adk_agent.agent import ADKStyleExecutor, create_agent_card

    agent_card = create_agent_card()
    task_store = InMemoryTaskStore()
    handler = DefaultRequestHandler(
        agent_executor=ADKStyleExecutor(),
        task_store=task_store,
        agent_card=agent_card,
    )

    routes = create_agent_card_routes(agent_card) + create_jsonrpc_routes(handler, "/a2a/jsonrpc/")
    app = Starlette(routes=routes)
    
    print("Starting ADK (Speedster) Agent on port 9001...")
    uvicorn.run(app, host="127.0.0.1", port=9001, log_level="error")


def start_crewai_agent():
    import uvicorn
    from starlette.applications import Starlette
    from crewai_agent.agent import CrewAIStyleExecutor, create_agent_card
    from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
    from a2a.server.request_handlers import DefaultRequestHandler
    from a2a.server.tasks import InMemoryTaskStore

    agent_card = create_agent_card()
    task_store = InMemoryTaskStore()
    handler = DefaultRequestHandler(
        agent_executor=CrewAIStyleExecutor(),
        task_store=task_store,
        agent_card=agent_card,
    )

    routes = create_agent_card_routes(agent_card) + create_jsonrpc_routes(handler, "/a2a/jsonrpc/")
    app = Starlette(routes=routes)
    
    print("Starting CrewAI (Team Leader) Agent on port 9002...")
    uvicorn.run(app, host="127.0.0.1", port=9002, log_level="error")


def start_langgraph_agent():
    import uvicorn
    from starlette.applications import Starlette
    from langgraph_agent.agent import LangGraphStyleExecutor, create_agent_card
    from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
    from a2a.server.request_handlers import DefaultRequestHandler
    from a2a.server.tasks import InMemoryTaskStore

    agent_card = create_agent_card()
    task_store = InMemoryTaskStore()
    handler = DefaultRequestHandler(
        agent_executor=LangGraphStyleExecutor(),
        task_store=task_store,
        agent_card=agent_card,
    )

    routes = create_agent_card_routes(agent_card) + create_jsonrpc_routes(handler, "/a2a/jsonrpc/")
    app = Starlette(routes=routes)
    
    print("Starting LangGraph (Analyzer) Agent on port 9003...")
    uvicorn.run(app, host="127.0.0.1", port=9003, log_level="error")


def main():
    print("="*60)
    print("  TRIPLE AGENT SERVER")
    print("="*60)
    
    # Start all 3 agents in separate threads
    adk_thread = threading.Thread(target=start_adk_agent, daemon=True)
    crewai_thread = threading.Thread(target=start_crewai_agent, daemon=True)
    langgraph_thread = threading.Thread(target=start_langgraph_agent, daemon=True)
    
    adk_thread.start()
    crewai_thread.start()
    langgraph_thread.start()
    
    # Wait for servers to start
    print("\nWaiting for agents to start...")
    time.sleep(3)
    
    print("\nAll 3 agents running!")
    print("   - ADK Agent:        http://127.0.0.1:9001")
    print("   - CrewAI Agent:      http://127.0.0.1:9002")
    print("   - LangGraph Agent: http://127.0.0.1:9003")
    print("\nNow run: python client.py")
    print("   Or press Ctrl+C to stop all\n")
    
    # Keep running
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping agents...")


if __name__ == "__main__":
    main()