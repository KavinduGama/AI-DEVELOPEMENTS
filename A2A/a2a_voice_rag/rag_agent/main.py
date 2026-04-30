from agent import RAGAgent

agent = RAGAgent()

while True:
    query = input("Ask RAG: ")
    response = agent.invoke(query, context_id="thread_1")
    print("Answer:", response["content"])