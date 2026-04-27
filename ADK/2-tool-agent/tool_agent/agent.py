import datetime
import os
from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools import google_search_tool

load_dotenv()

def get_current_time() -> dict:
    """
    Get the current time in the format YYYY-MM-DD HH:MM:SS
    """
    return {
        "current_time" : datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

root_agent = Agent(
    name = "greeting_agent",
    model=LiteLlm(model="openai/gpt-4o"),
    description = "Greeting agent",
    instruction = """
    You are a helpful assistant that greets the user,
    Ask for the user's name and greet them by name.
    """,
    tools = [get_current_time]
)