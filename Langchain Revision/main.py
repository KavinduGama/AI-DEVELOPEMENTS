import requests
from dataclasses import dataclass
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain.tools import tool, ToolRuntime
from langgraph.checkpoint.memory import InMemorySaver

load_dotenv()

@dataclass
class Context:
    user_id : str

@dataclass
class ResponseFormat:
    summary:str
    temperature_celsius: float
    temperature_fahrenheit: float
    humidity : float

@tool('get_weather', description='Return weather information for a given city')
def get_weather(city:str):
    response = requests.get(f'https://wttr.in/{city}?format=j1')
    return response.json()

@tool('locate_user', description="Look up a user's city based on the context")
def locate_user(runtime: ToolRuntime[Context]):
    match runtime.context.user_id:
        case 'ABC123':
            return 'Vienna'
        case 'XYZ789':
            return 'Colombo'
        case _:
            return 'New York'

model = init_chat_model('gpt-4.1-mini', temperature=0.2)

checkpointer = InMemorySaver()

agent = create_agent(
    model= model,
    tools= [get_weather,locate_user],
    system_prompt= 'You are a helpful assistant that can provide weather information for a given city',
    context_schema=Context,
    response_format= ResponseFormat,
    checkpointer=checkpointer
)

config = {'configurable' : {'thread_id': 1}}

response = agent.invoke({
    'messages' : [
        {'role' : 'user', 'content' : 'What is the weather like where I am?'}
    ]},
    config= config,
    context= Context(user_id='XYZ789')
)

print(response['structured_response'].summary)

response = agent.invoke({
    'messages' : [
        {'role' : 'user', 'content' : 'Is it like this around this time every year?'}
    ]},
    config= config,
    context= Context(user_id='XYZ789')
)

print(response['structured_response'].summary)