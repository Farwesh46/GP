import asyncio
import os
import json
from dotenv import load_dotenv

# Load environment
load_dotenv()

async def verify_mcp_grounding():
    print("--- BioNova MCP Integration Verification ---")
    
    # 1. Check if dependencies are installed
    try:
        import mcp
        import google.generativeai
        print("[FOUND] MCP and Gemini dependencies.")
    except ImportError:
        print("[ERROR] Missing dependencies. Run: pip install mcp google-generativeai")
        return

    # 2. Test the MCP Service Grounding
    from app.services.mcp_service import MCPService
    
    test_query = "Search PubMed for 3 papers about 'Glioblastoma' and give me their clinical scores."
    
    print(f"\n[Testing Query]: {test_query}")
    print("Wait... Gemini is orchestrating BioNova tools via MCP...")
    
    try:
        # We call the grounded response directly
        result = await MCPService.get_grounded_response(test_query)
        
        if result and result.get("success"):
            print("\n[SUCCESS] MCP Integration is WORKING!")
            print(f"[Metadata Source]: {result.get('source')}")
            print("-" * 50)
            print("AI RESPONSE:")
            print(result.get("reply"))
            print("-" * 50)
        else:
            print("\n[!] FAILURE: Result returned unsuccessful.")
            print(f"Result: {result}")
            
    except Exception as e:
        import traceback
        print(f"\n[!] RUNTIME ERROR: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(verify_mcp_grounding())
