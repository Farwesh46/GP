import asyncio
import os
import sys
from dotenv import load_dotenv

# Add current dir to path
sys.path.append(os.getcwd())

async def test_mcp_service():
    load_dotenv()
    print(f"API KEY: {os.getenv('GEMINI_API_KEY')[:10]}...")
    
    from app.services.mcp_service import MCPService
    
    print("Testing Grounded Response...")
    result = await MCPService.get_grounded_response("What are the latest predictors for Stage II Lung Cancer?")
    
    if result:
        print(f"[SUCCESS] Source: {result.get('source')}")
        print(f"Papers found: {len(result.get('papers', []))}")
    else:
        print("[FAILED] MCPService returned None (Fallback triggered)")

    # Cleanup to prevent Event loop closed error
    try:
        from app.db import engine
        await engine.dispose()
        await asyncio.sleep(0.5)
    except:
        pass

if __name__ == "__main__":
    asyncio.run(test_mcp_service())
