import asyncio
from app.services.mcp_service import MCPService
from dotenv import load_dotenv

load_dotenv()

async def test_chatbot():
    print("=== CHATBOT DEBUG TEST ===\n")
    
    # Test 1: Simple general question (should skip search)
    print("[TEST 1] Simple Question: 'What is the capital of France?'")
    result1 = await MCPService.get_grounded_response("What is the capital of France?")
    print(f"Success: {result1['success']}")
    print(f"Source: {result1['source']}")
    print(f"Reply: {result1['reply'][:100]}...\n")
    
    # Test 2: Research query (should trigger search)
    print("[TEST 2] Research Query: 'Find me the latest research on Glaucoma'")
    result2 = await MCPService.get_grounded_response("Find me the latest research on Glaucoma")
    print(f"Success: {result2['success']}")
    print(f"Source: {result2['source']}")
    print(f"Reply: {result2['reply'][:100]}...")
    print(f"Papers Found: {len(result2.get('papers', []))}")

if __name__ == "__main__":
    asyncio.run(test_chatbot())
