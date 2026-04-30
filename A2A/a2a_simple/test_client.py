import asyncio

import httpx
from a2a.client import create_client, A2ACardResolver
from a2a.helpers import new_text_message, get_stream_response_text
from a2a.types import Role, SendMessageRequest, SendMessageConfiguration

BASE_URL = "http://localhost:9998"


async def main() -> None:
    async with httpx.AsyncClient() as httpx_client:
        resolver = A2ACardResolver(
            httpx_client=httpx_client,
            base_url=BASE_URL,
        )

        try:
            print(f"Fetching agent card from: {BASE_URL}/.well-known/agent-card.json")
            agent_card = await resolver.get_agent_card()
            print(f"Connected to: {agent_card.name}")
            print(f"Description: {agent_card.description}")
            print()

            client = await create_client(agent_card)

            message = new_text_message("Hello, how are you?", role=Role.ROLE_USER)

            # Must wrap in SendMessageRequest with configuration
            request = SendMessageRequest(
                message=message,
                configuration=SendMessageConfiguration(return_immediately=False),
            )
            
            print("Sending message...")
            async for response in client.send_message(request):
                text = get_stream_response_text(response)
                if text:
                    print(text, end="")
            print()

        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()
            raise


if __name__ == "__main__":
    asyncio.run(main())