import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

print(f"Testing Gemini with key: {api_key}")

genai.configure(api_key=api_key)

models = ["gemini-1.5-flash", "gemini-flash-latest", "gemini-2.0-flash", "gemini-2.0-flash-lite"]

for m in models:
    print(f"\n--- Testing model: {m} ---")
    try:
        model = genai.GenerativeModel(m)
        response = model.generate_content("Say 'Hello, BioNova!'")
        print(f"Success! Response: {response.text}")
    except Exception as e:
        print(f"Error with {m}: {e}")
