"""
Combined test - runs server and client together
"""
import asyncio
import time
import logging
import threading

logging.basicConfig(level=logging.WARNING)

from a2a.client import create_client
from a2a.helpers import new_text_message, get_stream_response_text
from a2a.types import Role, SendMessageRequest, SendMessageConfiguration
from uuid import uuid4

BASE_URL = "http://127.0.0.1:9998"


def run_server():
    import uvicorn
    from starlette.applications import Starlette

    from a2a.server.request_handlers import DefaultRequestHandler
    from a2a.server.routes import (
        create_agent_card_routes,
        create_jsonrpc_routes,
    )
    from a2a.server.tasks.inmemory_task_store import InMemoryTaskStore
    from a2a.types import AgentCapabilities, AgentCard, AgentSkill, AgentInterface

    from agent_executor import GreetingAgentExecutor

    skill = AgentSkill(
        id="hello_world",
        name="Greet",
        description="Return a greeting",
    )

    agent_card = AgentCard(
        name="Greeting Agent",
        description="A simple agent that returns a greeting",
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        skills=[skill],
        version="1.0.0",
        capabilities=AgentCapabilities(streaming=True),
        supported_interfaces=[
            AgentInterface(
                protocol_binding="JSONRPC",
                url="http://localhost:9998/a2a/jsonrpc",
            ),
        ],
    )

    task_store = InMemoryTaskStore()
    request_handler = DefaultRequestHandler(
        agent_executor=GreetingAgentExecutor(),
        task_store=task_store,
        agent_card=agent_card,
    )

    jsonrpc_routes = create_jsonrpc_routes(
        request_handler=request_handler,
        rpc_url="/a2a/jsonrpc",
    )
    agent_card_routes = create_agent_card_routes(agent_card=agent_card)

    app = Starlette(routes=agent_card_routes + jsonrpc_routes)

    print("Starting server on port 9998...")
    uvicorn.run(app, host="127.0.0.1", port=9998, log_level="error")


def main():
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()

    time.sleep(3)

    async def client_test():
        try:
            client = await create_client(BASE_URL)
        except Exception as e:
            print(f"Failed to connect: {e}")
            import traceback
            traceback.print_exc()
            return

        print("Connected to Greeting Agent")
        print("-" * 40)

        test_messages = ["Hello!", "How are you?", "What is your name?"]

        for user_text in test_messages:
            print(f"\nUser: {user_text}")

            message = new_text_message(user_text, role=Role.ROLE_USER)

            request = SendMessageRequest(
                message=message,
                configuration=SendMessageConfiguration(return_immediately=False),
            )

            try:
                async for response in client.send_message(request):
                    text = get_stream_response_text(response)
                    if text:
                        print(f"Agent: {text}")
            except Exception as e:
                print(f"Error: {e}")
                import traceback
                traceback.print_exc()
                break

        await client.close()
        print("\nDone!")

    asyncio.run(client_test())


if __name__ == "__main__":
    main()