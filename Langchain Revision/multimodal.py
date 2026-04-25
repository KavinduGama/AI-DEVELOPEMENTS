from base64 import b64encode
from dotenv import load_dotenv

from langchain.chat_models import init_chat_model
from langchain.messages import HumanMessage

load_dotenv()

model = init_chat_model('gpt-4.1-mini')

message = HumanMessage(  
    content = [
        {'type' : 'text', 'text' : 'Describes the contents in this image'},
        {
            'type' : 'image', 
            'base64' : b64encode(open('image.png', 'rb').read()).decode('utf-8'), 
            'mime_type': 'image/png'}
    ])


response = model.invoke([message])
print(response.text)