from typing import Any, AsyncIterable, Literal
from pydantic import BaseModel
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import AIMessage
from dotenv import load_dotenv
import os 
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

memory = MemorySaver()

# ---------- Response Format ----------
class ResponseFormat(BaseModel):
    status: Literal["input_required", "completed", "error"] = "input_required"
    message: str

# ---------- RAG Agent ----------
class RAGAgent:
    SYSTEM_INSTRUCTION = (
        "You are a RAG assistant. Answer ONLY from provided knowledge. "
        "If the answer is not in the knowledge base, say you don't know."
        "Set status to completed when answered."
    )

    def __init__(self):
        self.model = ChatOpenAI(model="gpt-4o-mini")

        # ---- Knowledge Base ----
        docs = [
            Document(page_content="Kavindu is 26 years old."),
            Document(page_content="Kavindu works at TechLabs as an Intern Software Engineer"),
            Document(page_content="Kavindu studies at Open University of Sri Lanka"),
        ]

        embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
        self.vectorstore = FAISS.from_documents(docs, embeddings)

        # ---- Tool (retriever) ----
        def retrieve(query: str) -> str:
            docs = self.vectorstore.similarity_search(query, k=2)
            return "\n".join([d.page_content for d in docs])

        self.tools = [retrieve]

        self.graph = create_react_agent(
            self.model,
            tools=self.tools,
            checkpointer=memory,
            prompt=self.SYSTEM_INSTRUCTION,
            response_format=ResponseFormat,
        )

    # ---------- Invoke ----------
    def invoke(self, query: str, context_id: str):
        config: RunnableConfig = {"configurable": {"thread_id": context_id}}

        self.graph.invoke(
            {"messages": [("user", query)]},
            config
        )

        return self._get_response(config)

    # ---------- Stream ----------
    async def stream(self, query: str, context_id: str) -> AsyncIterable[dict[str, Any]]:
        config: RunnableConfig = {"configurable": {"thread_id": context_id}}

        for item in self.graph.stream(
            {"messages": [("user", query)]},
            config,
            stream_mode="values",
        ):
            msg = item["messages"][-1]

            if isinstance(msg, AIMessage) and msg.tool_calls:
                yield {
                    "is_task_complete": False,
                    "require_user_input": False,
                    "content": "Retrieving knowledge..."
                }

        yield self._get_response(config)

    # ---------- Response ----------
    def _get_response(self, config):
        state = self.graph.get_state(config)
        structured = state.values.get("structured_response")

        if structured:
            return {
                "is_task_complete": structured.status == "completed",
                "require_user_input": structured.status != "completed",
                "content": structured.message
            }

        return {
            "is_task_complete": False,
            "require_user_input": True,
            "content": "Error processing request."
        }