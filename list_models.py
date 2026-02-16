import os
import google.generativeai as genai
from dotenv import load_dotenv

# load .env file
load_dotenv()

# configure API
genai.configure(api_key=os.environ["GOOGLE_API_KEY"])

# list available models
print("Available Gemini models:\n")

for m in genai.list_models():
    if "generateContent" in m.supported_generation_methods:
        print(m.name)
