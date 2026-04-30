"""
Triple Agent Client - Queries all 3 agents and shows responses
"""
import asyncio
from uuid import uuid4

from a2a.client import create_client
from a2a.helpers import new_text_message, get_stream_response_text
from a2a.types import Role, SendMessageRequest, SendMessageConfiguration


AGENTS = {
    "ADK": "http://127.0.0.1:9001",
    "CrewAI": "http://127.0.0.1:9002",
    "LangGraph": "http://127.0.0.1:9003",
}


async def query_agent(url: str, question: str) -> str:
    """Query a single agent and return response"""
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
        return f"Error: {str(e)[:100]}"


async def main():
    print("=" * 60)
    print("  TRIPLE AGENT CLIENT")
    print("  Ask once -> Get 3 answers -> Pick your favorite!")
    print("=" * 60)
    print()
    print("Available agents:")
    for name, url in AGENTS.items():
        print(f"  - {name}: {url}")
    print()
    
    question = input("Your question: ").strip()
    if not question:
        print("No question, exiting...")
        return
    
    print(f"\nQuestion: {question}")
    print("-" * 60)
    
    # Query all 3 agents
    tasks = [query_agent(url, question) for url in AGENTS.values()]
    results = await asyncio.gather(*tasks)
    
    # Display results
    for (name, url), response in zip(AGENTS.items(), results):
        print(f"\n[{name} Agent]")
        print("-" * 40)
        # Show first 600 chars
        print(response[:600])
        if len(response) > 600:
            print(f"... [{len(response)-600} more chars]")
    
    print(f"\n{'='* 60}")
    print("Done! Which answer was most helpful?")


if __name__ == "__main__":
    asyncio.run(main())