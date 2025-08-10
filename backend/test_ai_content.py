#!/usr/bin/env python3
"""
Test script for AI Content Generation
"""

import asyncio
import httpx
import json
from datetime import datetime
import os

# API configuration
API_BASE_URL = "http://localhost:8001"
AUTH_TOKEN = os.environ.get("AUTH_TOKEN", "")


async def get_auth_token():
    """Get authentication token"""
    async with httpx.AsyncClient() as client:
        # Try to login
        response = await client.post(
            f"{API_BASE_URL}/api/v1/auth/token",
            data={
                "username": "test@hodos.ai",
                "password": "SecureTest123!"
            }
        )
        
        if response.status_code == 200:
            data = response.json()
            return data.get("access_token", data.get("token"))
        else:
            print("Login failed, trying to register...")
            # Register first
            reg_response = await client.post(
                f"{API_BASE_URL}/api/v1/auth/register",
                json={
                    "email": "test@hodos.ai",
                    "password": "SecureTest123!",
                    "name": "Test User"
                }
            )
            
            if reg_response.status_code in [200, 409]:  # 409 = user exists
                # Try login again
                login_response = await client.post(
                    f"{API_BASE_URL}/api/v1/auth/token",
                    data={
                        "username": "test@hodos.ai",
                        "password": "SecureTest123!"
                    }
                )
                if login_response.status_code == 200:
                    data = login_response.json()
                    return data.get("access_token", data.get("token"))
            
            raise Exception(f"Failed to authenticate: {response.text}")


async def test_ad_copy_generation(token: str):
    """Test Facebook ad copy generation"""
    print("\n🎯 Testing Facebook Ad Copy Generation")
    print("=" * 50)
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{API_BASE_URL}/api/v2/ai/generate/ad-copy",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "product_name": "CloudBoost Pro",
                "product_description": "AI-powered cloud optimization tool that reduces AWS costs by 40% through intelligent resource allocation",
                "target_audience": "CTOs and DevOps managers at growing startups",
                "platform": "facebook",
                "tone": "professional",
                "keywords": ["cloud optimization", "cost savings", "AWS"],
                "call_to_action": "Start Free Trial",
                "special_offer": "30-day free trial, no credit card required"
            }
        )
        
        print(f"Response status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("\n✅ Ad Copy Generated Successfully!")
            print(f"\nPrimary Version:")
            print(json.dumps(result.get("primary_version", {}), indent=2))
            print(f"\nAlternatives: {len(result.get('alternatives', []))} versions")
            print(f"Hashtags: {', '.join(result.get('hashtags', []))}")
        else:
            print(f"❌ Error: {response.status_code} - {response.text}")


async def test_google_ads_generation(token: str):
    """Test Google Ads copy generation"""
    print("\n🎯 Testing Google Ads Copy Generation")
    print("=" * 50)
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{API_BASE_URL}/api/v2/ai/generate/ad-copy",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "product_name": "FitTrack Pro",
                "product_description": "Smart fitness tracker with AI coaching that adapts workouts to your progress",
                "target_audience": "Health-conscious professionals aged 25-45",
                "platform": "google",
                "tone": "inspirational",
                "keywords": ["fitness tracker", "AI coaching", "personalized workouts"],
                "call_to_action": "Shop Now"
            }
        )
        
        if response.status_code == 200:
            result = response.json()
            print("\n✅ Google Ads Copy Generated Successfully!")
            print(f"\nHeadlines: {result.get('headlines', [])[:3]}")
            print(f"\nDescriptions: {result.get('descriptions', [])[:2]}")
        else:
            print(f"❌ Error: {response.status_code} - {response.text}")


async def test_email_generation(token: str):
    """Test email copy generation"""
    print("\n📧 Testing Email Copy Generation")
    print("=" * 50)
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{API_BASE_URL}/api/v2/ai/generate/email",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "campaign_type": "promotional",
                "product_info": "Summer Sale - 50% off all premium plans",
                "target_audience": "Existing free tier users",
                "tone": "friendly",
                "personalization_fields": ["first_name", "usage_level"]
            }
        )
        
        if response.status_code == 200:
            result = response.json()
            print("\n✅ Email Copy Generated Successfully!")
            print(f"\nSubject Line: {result.get('subject_line', '')}")
            print(f"Preview Text: {result.get('preview_text', '')}")
            print(f"Alternative Subjects: {result.get('alternative_subjects', [])}")
        else:
            print(f"❌ Error: {response.status_code} - {response.text}")


async def test_social_posts_generation(token: str):
    """Test social media posts generation"""
    print("\n📱 Testing Social Media Posts Generation")
    print("=" * 50)
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{API_BASE_URL}/api/v2/ai/generate/social-posts",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "topic": "AI Marketing Tools Launch",
                "brand_info": "HODOS - Making marketing simple with AI",
                "platforms": ["instagram", "linkedin", "twitter"],
                "tone": "casual",
                "post_count": 3,
                "include_hashtags": True
            }
        )
        
        if response.status_code == 200:
            result = response.json()
            print("\n✅ Social Posts Generated Successfully!")
            posts = result.get("posts", [])
            for i, post in enumerate(posts[:2]):
                print(f"\nPost {i+1}:")
                print(f"Content: {post.get('content', '')[:100]}...")
                print(f"Platforms: {', '.join(post.get('platforms', []))}")
                print(f"Type: {post.get('content_type', '')}")
        else:
            print(f"❌ Error: {response.status_code} - {response.text}")


async def test_image_generation(token: str):
    """Test image generation"""
    print("\n🎨 Testing Image Generation")
    print("=" * 50)
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{API_BASE_URL}/api/v2/ai/generate/image",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "prompt": "Modern office workspace with AI holographic displays showing marketing analytics",
                "style": "professional",
                "size": "INSTAGRAM_SQUARE",
                "brand_colors": ["#0066CC", "#00AA44"],
                "enhance_prompt": True
            },
            timeout=60.0  # Image generation can take time
        )
        
        if response.status_code == 200:
            result = response.json()
            print("\n✅ Image Generated Successfully!")
            print(f"Style: {result['metadata']['style']}")
            print(f"Size: {result['metadata']['size']}")
            print(f"Image data length: {len(result.get('image', ''))} characters")
        else:
            print(f"❌ Error: {response.status_code} - {response.text}")


async def test_copy_optimization(token: str):
    """Test copy optimization"""
    print("\n🔧 Testing Copy Optimization")
    print("=" * 50)
    
    original_copy = """
    Check out our new product! It's really good and helps you save time. 
    Many people like it. Click here to learn more.
    """
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{API_BASE_URL}/api/v2/ai/optimize/copy",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "original_copy": original_copy,
                "platform": "facebook",
                "performance_data": {
                    "ctr": 1.2,
                    "conversion_rate": 0.8,
                    "cpa": 45.00
                },
                "optimization_goal": "increase_ctr"
            }
        )
        
        if response.status_code == 200:
            result = response.json()
            print("\n✅ Copy Optimized Successfully!")
            optimized = result.get("optimized_versions", [])
            if optimized:
                print(f"\nOptimized Version 1:")
                print(f"Copy: {optimized[0].get('copy', '')}")
                print(f"Changes: {', '.join(optimized[0].get('changes_made', []))}")
                print(f"Expected: {optimized[0].get('expected_improvement', '')}")
        else:
            print(f"❌ Error: {response.status_code} - {response.text}")


async def main():
    """Run all tests"""
    print("🧪 Testing HODOS AI Content Generation")
    print("=" * 70)
    
    try:
        # Get auth token
        token = await get_auth_token()
        print(f"✅ Authenticated successfully!")
        
        # Run tests
        await test_ad_copy_generation(token)
        await test_google_ads_generation(token)
        await test_email_generation(token)
        await test_social_posts_generation(token)
        await test_copy_optimization(token)
        
        # Image generation might fail without valid OpenAI API key
        try:
            await test_image_generation(token)
        except Exception as e:
            print(f"\n⚠️  Image generation skipped (needs OpenAI API key): {e}")
        
        print("\n\n✅ All tests completed!")
        print("\n💡 Next steps:")
        print("1. Visit http://localhost:8000/docs to see all API endpoints")
        print("2. Visit http://localhost:7860 for AI Agent Monitoring")
        print("3. Set OPENAI_API_KEY environment variable for full functionality")
        
    except Exception as e:
        import traceback
        print(f"\n❌ Test failed: {e}")
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())