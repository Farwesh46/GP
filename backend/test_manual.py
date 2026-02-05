
# ------------------------------------------------------------------
# MANUAL TEST SCRIPT FOR BIONOVA BACKEND
# ------------------------------------------------------------------
# Usage:
# 1. Open Terminal (Command Prompt / Powershell)
# 2. cd c:\GP\backend
# 3. python test_manual.py
# ------------------------------------------------------------------

import asyncio
import os
import sys
import json
from dotenv import load_dotenv

# Setup path
sys.path.append(os.getcwd())
load_dotenv()

async def manual_test():
    print("--- [START] BIONOVA MANUAL TEST ---")
    
    # 1. Test MCP Search Tool
    print("\n[STEP 1] Testing MCP Search Tool...")
    try:
        from mcp_server import search_bionova_papers
        query = "Immunotherapy"
        result = await search_bionova_papers(query, max_results=2)
        print(f"Result Preview: {result[:100]}...")
        if "pmid" in result:
             print("[PASS] MCP Tool returned valid data.")
        else:
             print("[FAIL] MCP Tool returned empty/invalid data.")
    except Exception as e:
        print(f"[FAIL] Step 1 Error: {e}")

    # 2. Test Grounded Response (Chatbot)
    print("\n[STEP 2] Testing Chatbot AI...")
    try:
        from app.services.mcp_service import MCPService
        print("Sending Query: 'What is the role of T-cells in cancer?'")
        response = await MCPService.get_grounded_response("What is the role of T-cells in cancer?")
        
        print(f"\nResponse Source: {response.get('source')}")
        print(f"Success Status: {response.get('success')}")
        print(f"Reply Length: {len(response.get('reply', ''))} chars")
        
        if response.get("success"):
            print("[PASS] Chatbot generated a response.")
        else:
            print("[FAIL] Chatbot failed to generate response.")
    except Exception as e:
        print(f"[FAIL] Step 2 Error: {e}")

    # Cleanup
    try:
        from app.db import engine
        await engine.dispose()
    except:
        pass
    print("\n--- [END] TEST COMPLETE ---")

if __name__ == "__main__":
    try:
        asyncio.run(manual_test())
    except Exception as e:
        print(f"Execution Error: {e}")
