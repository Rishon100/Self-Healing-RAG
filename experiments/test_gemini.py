
import os
from dotenv import load_dotenv
from google import genai

# 1. Load the API key from .env
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env")

# 2. Connect to Gemini
client = genai.Client(api_key=api_key)

# 3. Send a test question
response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents="Explain Machine Learning in two simple sentences."
)

# 4. Display Gemini's answer
print("Gemini's answer:")
print(response.text)
