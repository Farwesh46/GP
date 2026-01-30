import httpx
import asyncio
import json
import os

async def verify_flow():
    base_url = "http://localhost:8000"
    email = f"kesavan_verify_{os.urandom(2).hex()}@gmail.com"
    password = "SecurePassword123!"
    
    async with httpx.AsyncClient(timeout=10.0) as client:
        print(f"--- Testing Signup for {email} ---")
        try:
            signup_res = await client.post(
                f"{base_url}/auth/signup",
                json={
                    "email": email,
                    "password": password,
                    "full_name": "Kesavan Verification"
                }
            )
            print(f"Signup Status: {signup_res.status_code}")
            print(f"Signup Body: {signup_res.text}")
            
            if signup_res.status_code != 201:
                print("FAILED: Signup did not return 201 Created")
                return

            print(f"\n--- Testing Login for {email} ---")
            login_res = await client.post(
                f"{base_url}/auth/login",
                json={
                    "email": email,
                    "password": password
                }
            )
            print(f"Login Status: {login_res.status_code}")
            print(f"Login Body: {login_res.text}")
            
            if login_res.status_code == 200:
                print("\nSUCCESS: Both Signup and Login work perfectly at the API level!")
                token = login_res.json().get("access_token")
                
                print("\n--- Testing 'Me' Endpoint ---")
                me_res = await client.get(
                    f"{base_url}/auth/me",
                    headers={"Authorization": f"Bearer {token}"}
                )
                print(f"Me Status: {me_res.status_code}")
                print(f"Me Body: {me_res.text}")
            else:
                print("FAILED: Login unsuccessful")
                
        except Exception as e:
            print(f"Network/Runtime Error: {e}")

if __name__ == "__main__":
    asyncio.run(verify_flow())
