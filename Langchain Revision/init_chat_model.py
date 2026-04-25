from langchain.chat_models import init_chat_model
from dotenv import load_dotenv
from langchain.messages import HumanMessage, AIMessage, SystemMessage

load_dotenv()

gpt4o = init_chat_model("gpt-4o")

conversation = [
    SystemMessage("You are a helpful assistant for questioning regarding programming"),
    HumanMessage("What is A2A protocol in Agents?")
]

# response = gpt4o.invoke(conversation)
# print(response)
# conversation.append(AIMessage(response.content))
# print(conversation)

#stream 
for chunk in gpt4o.stream(conversation):
    print(chunk.text, end='', flush=True)