#!/usr/bin/env python3
"""
Test script for AI agent endpoints
"""

import asyncio
import httpx
from datetime import datetime
import json
import os

# API configuration
API_BASE_URL = "http://localhost:8000"
# You'll need to get a valid token by logging in first
AUTH_TOKEN = os.environ.get("AUTH_TOKEN", "")


async def login():
    """Login to get auth token"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{API_BASE_URL}/api/v1/auth/register",
            json={
                "email": "test@hodos.ai",
                "password": "SecureTest123!",
                "name": "Test User"
            }
        )
        if response.status_code == 409:  # User already exists
            response = await client.post(
                f"{API_BASE_URL}/api/v1/auth/login",
                data={
                    "username": "test@hodos.ai",
                    "password": "SecureTest123!"
                }
            )
        
        if response.status_code == 200:
            token = response.json()["access_token"]
            print(f"✅ Login successful! Token: {token[:20]}...")
            return token
        else:
            print(f"❌ Login failed: {response.text}")
            return None


async def test_agent_metrics(token: str):
    """Test agent metrics endpoint"""
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{API_BASE_URL}/api/v1/agents/agent-metrics",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        if response.status_code == 200:
            print("\n📊 Agent Metrics:")
            print(json.dumps(response.json(), indent=2))
        else:
            print(f"❌ Failed to get agent metrics: {response.text}")


async def test_campaign_analysis(token: str):
    """Test campaign analysis endpoint"""
    async with httpx.AsyncClient() as client:
        # First, create a workspace and campaign for testing
        # In a real scenario, you'd use existing IDs
        
        response = await client.post(
            f"{API_BASE_URL}/api/v1/agents/analyze-campaign",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "campaign_id": "550e8400-e29b-41d4-a716-446655440000",  # Sample UUID
                "deep_analysis": True
            }
        )
        
        if response.status_code == 200:
            print("\n🔍 Campaign Analysis Response:")
            print(json.dumps(response.json(), indent=2))
        else:
            print(f"❌ Failed to analyze campaign: {response.text}")


async def main():
    """Main test function"""
    print("🧪 Testing HODOS AI Agent Endpoints")
    print("=" * 50)
    
    # Login first
    token = await login()
    if not token:
        print("Cannot proceed without authentication")
        return
    
    # Test endpoints
    await test_agent_metrics(token)
    await test_campaign_analysis(token)
    
    print("\n✅ Tests completed!")
    print("\n💡 Visit the monitoring interface at: http://localhost:7860")


if __name__ == "__main__":
    asyncio.run(main())