
import os
import asyncio
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

async def test_gemini():
    print(f"Testing with API Key: {api_key[:10]}...")
    if not api_key:
        print("FAIL: No API Key found.")
        return

    genai.configure(api_key=api_key)
    
    # Try more models from the list
    models_to_test = ["gemini-1.5-flash", "gemini-2.0-flash", "gemini-flash-latest", "gemini-pro-latest"]
    
    for m in models_to_test:
        print(f"\n--- Testing Model: {m} ---")
        try:
            model = genai.GenerativeModel(m)
            response = await asyncio.to_thread(model.generate_content, "Say HELLO if you work.")
            if response and hasattr(response, 'text'):
                print(f"SUCCESS with {m}: {response.text}")
            else:
                print(f"FAIL: No text in response for {m}")
        except Exception as e:
            print(f"ERROR with {m}: {e}")

if __name__ == "__main__":
    asyncio.run(test_gemini())
