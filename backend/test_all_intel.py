import asyncio
import os
import sys
import json
from dotenv import load_dotenv

# Add current dir to path
sys.path.append(os.getcwd())

async def test_all_intelligence():
    load_dotenv()
    print("="*50)
    print("BIONOVA INTELLIGENCE SYSTEM AUDIT")
    print("="*50)
    
    # 1. Test MCP Tool Execution Directly
    from mcp_server import search_bionova_papers, get_clinical_insights
    
    print("\n[1/3] Testing MCP Tool: search_bionova_papers...")
    try:
        search_results = await search_bionova_papers("Immuno-oncology breakthroughs 2024")
        papers = json.loads(search_results)
        if isinstance(papers, list) and len(papers) > 0:
            print(f"[SUCCESS]: Found {len(papers)} papers.")
            target_pmid = papers[0]['pmid']
            
            print(f"\n[2/3] Testing MCP Tool: get_clinical_insights (PMID: {target_pmid})...")
            insights_raw = await get_clinical_insights(target_pmid)
            insights = json.loads(insights_raw)
            if insights.get("clinical_summary"):
                print("[SUCCESS]: AI Clinical Insights generated.")
            else:
                print("[FAILED]: Clinical insights were empty.")
        else:
            print("[FAILED]: No papers returned from tool.")
    except Exception as e:
        print(f"[ERROR] in Tool Testing: {e}")

    # 2. Test High-Level Grounded Chat
    from app.services.mcp_service import MCPService
    
    print("\n[3/3] Testing Chatbot Grounded Response (Gemini 2.0)...")
    try:
        chat_result = await MCPService.get_grounded_response("What is the impact of CAR-T therapy on solid tumors?")
        if chat_result.get("success"):
            print(f"[SUCCESS]: Chatbot responded using {chat_result.get('source')}")
            # Check if papers were cited
            if chat_result.get("papers"):
                print(f"[LINK] Groundedness confirmed ({len(chat_result['papers'])} papers cited)")
            else:
                print("[WARNING]: Responded using general knowledge (no local papers cited).")
        else:
            print(f"[FAILED]: Chatbot returned: {chat_result.get('reply')}")
    except Exception as e:
        print(f"[ERROR] in Chatbot Testing: {e}")

    print("\n" + "="*50)
    print("AUDIT COMPLETE")
    print("="*50)
    
    # Explicitly close any lingering DB connections if possible
    try:
        from app.db import engine
        await engine.dispose()
        await asyncio.sleep(0.5) # Give a moment for background cleanup
    except:
        pass

if __name__ == "__main__":
    asyncio.run(test_all_intelligence())
