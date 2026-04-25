from dotenv import load_dotenv
from dataclasses import dataclass

from langchain.agents import create_agent
from langchain.agents.middleware import ModelRequest, ModelResponse, dynamic_prompt

load_dotenv()

@dataclass
class Context:
    user_role : str

@dynamic_prompt
def user_role_prompt(request: ModelRequest) -> str:
    user_role = request.runtime.context.user_role
    base_prompt = 'You are a helpful and very concise assistant'

    match user_role:
        case "expert":
            return "Explain the query in high level"
        case "beginner":
            return "Explain the concept like to a kid"
        case _:
            return "You are a guest. you are kicked from the system"

agent = create_agent(
    model = 'gpt-4.1-mini',
    middleware= [user_role_prompt],
    context_schema=Context
)

response = agent.invoke (
    {
        "messages" : [
            {"role" : "user" , "content" : "langchain" }
        ] 
        },
        context= Context(user_role="beginner")
)

print(response["messages"][-1].content)