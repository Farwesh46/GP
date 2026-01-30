import asyncio
import sys
import os
import httpx

async def test_login():
    url = "http://localhost:8000/auth/login"
    payload = {
        "email": "kesavan@gmail.com",
        "password": "your_password_here" # User should replace this or I test with a known test user
    }
    
    print(f"Testing Login at {url}...")
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(url, json=payload)
            print(f"Status Code: {response.status_code}")
            print(f"Response: {response.text}")
        except Exception as e:
            print(f"Connection Error: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python test_login.py <email> <password>")
    else:
        email = sys.argv[1]
        password = sys.argv[2]
        asyncio.run(test_login_with_args(email, password))

async def test_login_with_args(email, password):
    url = "http://localhost:8000/auth/login"
    payload = {"email": email, "password": password}
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(url, json=payload)
            print(f"Status Code: {response.status_code}")
            print(f"Response: {response.json() if response.status_code == 200 else response.text}")
        except Exception as e:
            print(f"Error: {e}")
