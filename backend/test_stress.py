import asyncio
from app.services.mcp_service import MCPService
from dotenv import load_dotenv

load_dotenv()

async def stress_test():
    """Run 10 consecutive queries to ensure 100% reliability"""
    print("=== CHATBOT STRESS TEST (10 Queries) ===\n")
    
    queries = [
        "What are the symptoms of diabetes?",
        "Find me the latest research on Glaucoma",
        "What is hypertension?",
        "Find research on cancer immunotherapy",
        "What causes Alzheimer's disease?",
        "Find papers on COVID-19 treatments",
        "What is photosynthesis?",
        "Find research on heart disease",
        "What is machine learning?",
        "Find papers on gene therapy"
    ]
    
    success_count = 0
    fail_count = 0
    
    for i, query in enumerate(queries, 1):
        print(f"\n[TEST {i}/10] Query: '{query}'")
        try:
            result = await MCPService.get_grounded_response(query)
            if result['success']:
                success_count += 1
                print(f"[OK] Success! Source: {result['source']}")
                print(f"     Reply: {result['reply'][:80]}...")
            else:
                fail_count += 1
                print(f"[FAIL] Failed! Source: {result['source']}")
                print(f"       Error: {result['reply'][:100]}...")
        except Exception as e:
            fail_count += 1
            print(f"[ERROR] Exception: {e}")
    
    print(f"\n{'='*60}")
    print(f"RESULTS: {success_count}/10 successful ({success_count*10}% success rate)")
    print(f"         {fail_count}/10 failed")
    print(f"{'='*60}")
    
    if success_count == 10:
        print("\n[PERFECT] 100% reliability achieved! Production ready!")
    elif success_count >= 8:
        print("\n[GOOD] High reliability, but needs minor tuning.")
    else:
        print("\n[NEEDS WORK] Reliability issues detected.")

if __name__ == "__main__":
    asyncio.run(stress_test())
