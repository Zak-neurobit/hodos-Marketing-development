#!/usr/bin/env python3
"""
Simple test to check if API endpoints are working
"""

import requests
import json

# Test authentication
print("Testing authentication...")
response = requests.post(
    "http://localhost:8001/api/v1/auth/token",
    data={"username": "test2@hodos.ai", "password": "SecureTest123!"}
)

if response.status_code == 200:
    token = response.json()["access_token"]
    print(f"✅ Auth successful! Token: {token[:20]}...")
else:
    print(f"❌ Auth failed: {response.status_code} - {response.text}")
    exit(1)

# Test simple endpoint
print("\nTesting health endpoint...")
response = requests.get("http://localhost:8001/health")
print(f"Health check: {response.json()}")

# Check available endpoints
print("\nChecking API docs...")
response = requests.get("http://localhost:8001/docs")
if response.status_code == 200:
    print("✅ API docs available at http://localhost:8001/docs")

# Test AI content endpoint exists
print("\nChecking AI content v2 endpoints...")
headers = {"Authorization": f"Bearer {token}"}

# Try a simple request with timeout
print("\nTesting Facebook ad copy generation (with timeout)...")
try:
    response = requests.post(
        "http://localhost:8001/api/v2/ai/generate/ad-copy",
        headers=headers,
        json={
            "product_name": "Test Product",
            "product_description": "A simple test",
            "target_audience": "Everyone",
            "platform": "facebook",
            "tone": "professional"
        },
        timeout=30  # 30 second timeout
    )
    
    print(f"Response status: {response.status_code}")
    if response.status_code == 200:
        print("✅ AI endpoint working!")
        print(f"Response preview: {str(response.json())[:200]}...")
    else:
        print(f"❌ Error: {response.text}")
        
except requests.exceptions.Timeout:
    print("❌ Request timed out after 30 seconds")
except Exception as e:
    print(f"❌ Error: {e}")