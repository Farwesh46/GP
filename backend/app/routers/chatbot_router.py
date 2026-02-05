import os
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional

router = APIRouter()

class ChatRequest(BaseModel):
    message: str

@router.post("/ai/chatbot")
async def chatbot(req: ChatRequest):
    """
    BioNova AI Assistant Hub.
    Single-entry point for Grounded and General AI responses.
    """
    import sys
    from app.services.mcp_service import MCPService
    
    try:
        sys.stderr.write(f"[Router] Chatbot request received: '{req.message[:50]}...'\n")
        result = await MCPService.get_grounded_response(req.message)
        sys.stderr.write(f"[Router] Response generated. Success={result.get('success')}, Source={result.get('source')}\n")
        return result
    except Exception as e:
        sys.stderr.write(f"[Router] CRITICAL ERROR: {e}\n")
        import traceback
        traceback.print_exc()
        return {
            "reply": f"Internal server error: {str(e)}",
            "success": False,
            "source": "Router Error"
        }
