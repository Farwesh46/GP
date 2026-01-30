import httpx
import asyncio
import time

async def test_search():
    url = "http://localhost:8000/papers/search"
    payload = {
        "query": "liver",
        "max_papers": 5,
        "search_type": "prompt"
    }
    
    # We need a token since search is protected
    # Let's assume a test user exists or we just test the logic if possible
    # For now, I'll try to find a token from a previous login or skip if needed
    # Better: Use the verify_api.py logic to get a token first
    
    print("Pre-fetching token...")
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            login_res = await client.post(
                "http://localhost:8000/auth/login",
                json={"email": "kesavan@gmail.com", "password": "your_password_here"} # Need valid creds
            )
            if login_res.status_code != 200:
                print(f"Login failed: {login_res.text}")
                return
            token = login_res.json().get("access_token")
            
            print(f"Starting Search Pipeline for 'liver'...")
            start = time.time()
            res = await client.post(
                url,
                json=payload,
                headers={"Authorization": f"Bearer {token}"}
            )
            end = time.time()
            
            print(f"Status: {res.status_code}")
            if res.status_code == 200:
                data = res.json()
                print(f"Success! Total Time: {end - start:.2f}s")
                print(f"Meta Insight: {data.get('meta_insight')[:100]}...")
                print(f"Results Count: {len(data.get('all_results'))}")
            else:
                print(f"Failed: {res.text}")
                
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_search())
