import asyncio
from app.services.mcp_service import MCPService
from dotenv import load_dotenv
import os

load_dotenv()

async def comprehensive_verify():
    print("=== BIONOVA AI STRESS VERIFICATION ===\n")
    
    test_queries = [
        ("Diabetes Symptoms", "What are the common symptoms of Type 2 Diabetes?"),
        ("Glaucoma Research", "Find me the latest research on Glaucoma"),
        ("Photosynthesis", "Find me the latest research on photosynthesis?"),
        ("General Science", "Explain how a battery works.")
    ]
    
    for label, query in test_queries:
        print(f"--- Testing {label} ---")
        print(f"Query: '{query}'")
        try:
            result = await MCPService.get_grounded_response(query)
            print(f"Success: {result['success']}")
            print(f"Source: {result['source']}")
            if result['success']:
                print(f"Reply Preview: {result['reply'][:200]}...")
            else:
                print(f"Error Message: {result['reply']}")
            
            papers = result.get('papers', [])
            if papers:
                print(f"Papers Found: {len(papers)}")
                for p in papers:
                    print(f" - {p['title'][:60]}...")
        except Exception as e:
            print(f"CRITICAL SYSTEM ERROR: {e}")
        print("\n")

if __name__ == "__main__":
    asyncio.run(comprehensive_verify())
