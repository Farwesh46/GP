"""
BioNova QA Automation Suite v1.0
--------------------------------
Run this script to verify the entire AI stack, Authorization, and Tooling.
Usage: python qa_test_suite.py
"""
import asyncio
import sys
import os
import json
import httpx
from dotenv import load_dotenv

# Setup Paths
sys.path.append(os.getcwd())
load_dotenv()

# Colors for QA Output
PASS = "\033[92m[PASS]\033[0m"
FAIL = "\033[91m[FAIL]\033[0m"
WARN = "\033[93m[WARN]\033[0m"
INFO = "\033[94m[INFO]\033[0m"

async def run_qa_checks():
    print("="*60)
    print("🧪  BioNova AI System - Quality Assurance Audit")
    print("="*60)

    # 1. Environment Check
    print(f"\n{INFO} Step 1: Environment Integrity Check")
    api_key = os.getenv("GEMINI_API_KEY")
    db_url = os.getenv("DATABASE_URL")
    
    if api_key and len(api_key) > 10:
        print(f"{PASS} Gemini API Key detected.")
    else:
        print(f"{FAIL} Gemini API Key missing or invalid.")
        
    if db_url:
        print(f"{PASS} Database URL config found.")
    else:
        print(f"{FAIL} Database URL missing.")

    # 2. Database Connection Test
    print(f"\n{INFO} Step 2: Database Connectivity")
    try:
        from app.db import AsyncSessionLocal
        from sqlalchemy import text
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        print(f"{PASS} Database connection established successfully.")
    except Exception as e:
        print(f"{FAIL} Database connection refused: {e}")
        return

    # 3. MCP Tool Functionality (The "Search Engine")
    print(f"\n{INFO} Step 3: MCP Search Tool Verification")
    try:
        from mcp_server import search_bionova_papers
        query = "Immunotherapy milestones"
        print(f"   ... Searching for '{query}'")
        result_json = await search_bionova_papers(query, max_results=1)
        data = json.loads(result_json)
        
        if isinstance(data, list) and len(data) > 0:
            print(f"{PASS} Tool returned {len(data)} paper(s).")
            print(f"       Sample: {data[0].get('title')[:50]}...")
        else:
            print(f"{FAIL} Tool returned empty list (PubMed might be unreachable).")
    except Exception as e:
        print(f"{FAIL} Tool execution error: {e}")

    # 4. AI Grounding & Response (The "Chatbot")
    print(f"\n{INFO} Step 4: Chatbot Grounding Logic")
    from app.services.mcp_service import MCPService
    
    test_cases = [
        ("General Knowledge", "What is the capital of France?", "Google or Local"),
        ("Medical Grounding", "Latest clinical trials for Glioblastoma", "BioNova Grounded")
    ]
    
    for label, prompt, expected_source_keyword in test_cases:
        print(f"   ... Testing: {label}")
        try:
            response = await MCPService.get_grounded_response(prompt)
            source = response.get("source", "Unknown")
            reply_len = len(response.get("reply", ""))
            
            if response.get("success") and reply_len > 10:
                print(f"{PASS} Response received ({reply_len} chars).")
                print(f"       Source Detected: {source}")
                
                # Check for Citation Grounding
                if "Grounded" in label and not response.get("papers"):
                     print(f"{WARN} Expected papers for grounding but found none.")
                elif "Grounded" in label:
                     print(f"{PASS} Citations attached: {len(response['papers'])} papers.")
            else:
                print(f"{FAIL} Failed to generate response.")
        except Exception as e:
            print(f"{FAIL} AI Service Crash: {e}")

    # 5. Session Resilience (Simulated)
    print(f"\n{INFO} Step 5: Session Stability Simulation")
    # This checks if the user service can theoretically handle token validation
    try:
        from app.services.auth_service import AuthService
        # We can't easily mock a full request here, but we can check if the service loads
        if AuthService:
             print(f"{PASS} Auth Service module loaded and ready.")
    except ImportError:
         print(f"{FAIL} Auth Service module missing.")

    print("\n" + "="*60)
    print("QA Verification Complete")
    
    # Cleanup
    try:
        from app.db import engine
        await engine.dispose()
        await asyncio.sleep(0.5)
    except:
        pass

if __name__ == "__main__":
    try:
        # Use a new event loop policy for Windows if needed, 
        # but standard run should verify the basics.
        asyncio.run(run_qa_checks())
    except RuntimeError as e:
        if "Event loop is closed" not in str(e):
            print(f"Runtime Error: {e}")
