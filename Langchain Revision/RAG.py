from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.tools import create_retriever_tool

load_dotenv()

embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

texts = [
    "I love apples.",
    "I enjoy oranges.",
    "I think pears taste very good.",
    "I hate bananas.",
    "I dislike raspberries.",
    "I despise mangos.",
    "I love Linux.",
    "I hate Windows."
]

docs = embeddings.embed_documents(texts)
vector_store = FAISS.from_texts(texts,embeddings)

# print(docs)
# print(vector_store.similarity_search("Study"))

retriever = vector_store.as_retriever(search_kwargs={"k":3})
retriever_tool = create_retriever_tool(
    retriever, 
    name="kb_search", 
    description="Search the small knowledge base and return the results."
    )

agent = create_agent(
    model='gpt-4.1-mini',
    tools=[retriever_tool],
    system_prompt=(
        "You are a helpful assistant. for Questions about macs, apples, or laptops. "
        "First call the kb_search tool to retrieve context, then answer succinctly"
    )
)

response = agent.invoke({
    "messages" : [
        {"role" : "user", "content" : "What three fruits the person like and what three fruits the person dislike"}
    ]
})

print(response)
print(response["messages"][-1].content)

