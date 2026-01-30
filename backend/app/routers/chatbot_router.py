import os
import google.generativeai as genai
from fastapi import APIRouter
from pydantic import BaseModel
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

router = APIRouter()

# Configure Gemini
api_key = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=api_key)

class ChatRequest(BaseModel):
    message: str

@router.post("/ai/chatbot")
async def chatbot(req: ChatRequest):
    """
    BioNova AI Assistant powered by Google Gemini.
    """
    try:
        # User explicitly requested gemini-1.5-flash
        # Using a fallback to flash-latest if 1.5-flash is not explicitly available in this region/key
        try:
            model = genai.GenerativeModel("gemini-1.5-flash")
            response = model.generate_content(req.message)
        except Exception as e:
            if "404" in str(e):
                # Fallback to the latest flash model available
                model = genai.GenerativeModel("gemini-flash-latest")
                response = model.generate_content(req.message)
            else:
                raise e

        if not response or not response.text:
             return {"reply": "I received an empty response. Please try again.", "success": False}

        return {
            "reply": response.text,
            "success": True
        }

    except Exception as e:
        print("Gemini Error:", e)
        # Handle Quota exceeded (429) gracefully
        if "429" in str(e) or "quota" in str(e).lower():
            return {
                "reply": "The AI assistant is currently at capacity. Please try again in a minute.",
                "success": False
            }
        return {
            "reply": "AI assistant is temporarily unavailable.",
            "success": False
        }
