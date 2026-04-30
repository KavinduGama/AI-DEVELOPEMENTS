"""
Run agents + client together - using agent.py imports
"""
import asyncio
import threading
import sys
import time

# Import from agent modules
from adk_agent.agent import ADKStyleExecutor, create_agent_card as create_adk_card
from crewai_agent.agent import CrewAIStyleExecutor, create_agent_card as create_crewai_card
from langgraph_agent.agent import LangGraphStyleExecutor, create_agent_card as create_langgraph_card

from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.client import create_client
from a2a.helpers import new_text_message, get_stream_response_text
from a2a.types import Role, SendMessageRequest, SendMessageConfiguration
from starlette.applications import Starlette
import uvicorn


def start_server(port, executor, agent_card, name):
    """Start one A2A server"""
    print(f"Starting {name} on port {port}...")
    task_store = InMemoryTaskStore()
    handler = DefaultRequestHandler(
        agent_executor=executor,
        task_store=task_store,
        agent_card=agent_card,
    )
    routes = create_agent_card_routes(agent_card) + create_jsonrpc_routes(handler, "/a2a/jsonrpc/")
    app = Starlette(routes=routes)
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="error")


async def query_agent(url, question):
    """Query a single agent"""
    try:
        client = await create_client(url)
        message = new_text_message(question, role=Role.ROLE_USER)
        request = SendMessageRequest(
            message=message,
            configuration=SendMessageConfiguration(return_immediately=False),
        )
        responses = []
        async for response in client.send_message(request):
            text = get_stream_response_text(response)
            if text:
                responses.append(text)
        await client.close()
        return "".join(responses)
    except Exception as e:
        return f"Error: {str(e)[:150]}"


async def run_test():
    """Run the client test"""
    await asyncio.sleep(3)  # Wait for servers
    
    print("\n" + "=" * 60)
    print("  TRIPLE AGENT - Running")
    print("=" * 60)
    
    question = "How do I reverse a string in Python?"
    print(f"\nQuestion: {question}")
    print("-" * 60)
    
    # Query all 3 agents
    print("\nQuerying agents...")
    tasks = [
        query_agent("http://127.0.0.1:9001", question),
        query_agent("http://127.0.0.1:9002", question),
        query_agent("http://127.0.0.1:9003", question),
    ]
    results = await asyncio.gather(*tasks)
    
    names = ["ADK (Speedster)", "CrewAI (Team Leader)", "LangGraph (Analyzer)"]
    for name, response in zip(names, results):
        print(f"\n[{name}]")
        print("-" * 40)
        print(response[:450])
        if len(response) > 450:
            print(f"... [{len(response)-450} more]")


def main():
    """Start all servers then run client"""
    print("Starting Triple Agent servers...")
    
    # Start servers in threads
    t1 = threading.Thread(target=start_server, args=(9001, ADKStyleExecutor(), create_adk_card(), "ADK"), daemon=True)
    t2 = threading.Thread(target=start_server, args=(9002, CrewAIStyleExecutor(), create_crewai_card(), "CrewAI"), daemon=True)
    t3 = threading.Thread(target=start_server, args=(9003, LangGraphStyleExecutor(), create_langgraph_card(), "LangGraph"), daemon=True)
    
    t1.start()
    t2.start()
    t3.start()
    
    print("\nServers started. Running client test...")
    asyncio.run(run_test())
    print("\nDone!")


if __name__ == "__main__":
    main()