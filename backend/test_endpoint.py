import asyncio
import httpx
from dotenv import load_dotenv
import os

load_dotenv()

async def test_chatbot_endpoint():
    """Test the chatbot endpoint directly to verify it's working"""
    
    # You'll need a valid JWT token - get it from your browser's localStorage
    # For now, let's test without auth to see the error
    
    print("=== TESTING CHATBOT ENDPOINT ===\n")
    
    async with httpx.AsyncClient(timeout=120.0) as client:
        # Test 1: Simple question
        print("[TEST 1] Simple Question: 'What are the symptoms of diabetes?'")
        try:
            response = await client.post(
                "http://127.0.0.1:8000/ai/chatbot",
                json={"message": "What are the symptoms of diabetes?"},
                headers={"Authorization": "Bearer test"}  # This will fail auth, but we can see the endpoint
            )
            print(f"Status: {response.status_code}")
            if response.status_code == 401:
                print("[INFO] Endpoint exists but requires authentication (expected)")
            else:
                print(f"Response: {response.json()}")
        except Exception as e:
            print(f"Error: {e}")
        
        print("\n" + "="*50 + "\n")
        
        # Test 2: Check if we can call the service directly
        print("[TEST 2] Direct Service Call (bypassing auth)")
        from app.services.mcp_service import MCPService
        
        result = await MCPService.get_grounded_response("What are the symptoms of diabetes?")
        print(f"Success: {result['success']}")
        print(f"Source: {result['source']}")
        print(f"Reply: {result['reply'][:200]}...")

if __name__ == "__main__":
    asyncio.run(test_chatbot_endpoint())
