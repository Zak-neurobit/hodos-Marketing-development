#!/usr/bin/env python3
"""
Test OpenAI API directly
"""

import asyncio
import httpx
from core.config import settings

async def test_openai():
    print("Testing OpenAI API directly...")
    print(f"API Key: {settings.OPENAI_API_KEY[:20]}...")
    print(f"Model: {settings.OPENAI_MODEL}")
    
    client = httpx.AsyncClient(
        base_url="https://api.openai.com/v1",
        headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"}
    )
    
    try:
        # Test with a simple completion
        response = await client.post(
            "/chat/completions",
            json={
                "model": settings.OPENAI_MODEL,
                "messages": [
                    {"role": "user", "content": "Say 'Hello, HODOS Marketing!' in a creative way."}
                ],
                "temperature": 0.7,
                "max_tokens": 50
            },
            timeout=30.0
        )
        
        print(f"\nResponse status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ OpenAI API working!")
            print(f"Response: {data['choices'][0]['message']['content']}")
        else:
            print(f"❌ Error: {response.text}")
            
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        await client.aclose()

if __name__ == "__main__":
    asyncio.run(test_openai())