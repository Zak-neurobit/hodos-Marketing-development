#!/usr/bin/env python3
"""
Demo of AI Content Generation Features
"""

import asyncio
import httpx
import json
from datetime import datetime
import os

# API configuration
API_BASE_URL = "http://localhost:8001"


async def get_auth_token():
    """Get authentication token"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{API_BASE_URL}/api/v1/auth/token",
            data={
                "username": "test2@hodos.ai",
                "password": "SecureTest123!"
            }
        )
        if response.status_code == 200:
            return response.json()["access_token"]
        else:
            raise Exception("Failed to authenticate")


async def demo_facebook_ad():
    """Demo Facebook ad generation"""
    token = await get_auth_token()
    
    print("\n🎯 FACEBOOK AD COPY GENERATION")
    print("=" * 50)
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{API_BASE_URL}/api/v2/ai/generate/ad-copy",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "product_name": "HODOS Marketing Platform",
                "product_description": "AI-powered marketing automation that creates, manages, and optimizes campaigns across all platforms",
                "target_audience": "Small business owners and marketing agencies",
                "platform": "facebook",
                "tone": "friendly",
                "keywords": ["AI marketing", "automation", "save time"],
                "call_to_action": "Start Free Trial",
                "special_offer": "14-day free trial, no credit card required"
            }
        )
        
        print(f"Response status: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print("\n✅ Generated Facebook Ad Copy:")
            print("\n📝 PRIMARY VERSION:")
            primary = result.get("primary_version", {})
            print(f"Primary Text: {primary.get('primary_text')}")
            print(f"Headline: {primary.get('headline')}")
            print(f"Description: {primary.get('description')}")
            
            print(f"\n🔄 Generated {len(result.get('alternatives', []))} alternative versions for A/B testing")
            print(f"📌 Hashtags: {', '.join(result.get('hashtags', []))}")
        else:
            print(f"❌ Error: {response.text}")


async def demo_google_ads():
    """Demo Google Ads generation"""
    token = await get_auth_token()
    
    print("\n🔍 GOOGLE ADS COPY GENERATION")
    print("=" * 50)
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{API_BASE_URL}/api/v2/ai/generate/ad-copy",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "product_name": "HODOS Marketing",
                "product_description": "Complete marketing automation platform with AI",
                "target_audience": "Marketing professionals",
                "platform": "google",
                "tone": "professional",
                "keywords": ["marketing automation", "AI tools", "campaign management"]
            }
        )
        
        if response.status_code == 200:
            result = response.json()
            print("\n✅ Generated Google Ads Copy:")
            print(f"\n📝 Headlines ({len(result.get('headlines', []))}): ")
            for h in result.get('headlines', [])[:3]:
                print(f"  • {h}")
            print(f"\n📝 Descriptions ({len(result.get('descriptions', []))}): ")
            for d in result.get('descriptions', [])[:2]:
                print(f"  • {d}")


async def demo_social_posts():
    """Demo social media post generation"""
    token = await get_auth_token()
    
    print("\n📱 SOCIAL MEDIA POSTS GENERATION")
    print("=" * 50)
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{API_BASE_URL}/api/v2/ai/generate/social-posts",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "topic": "New AI features in HODOS Marketing",
                "brand_info": "HODOS - Your AI marketing partner",
                "platforms": ["instagram", "linkedin", "twitter"],
                "tone": "casual",
                "post_count": 3,
                "include_hashtags": True
            }
        )
        
        if response.status_code == 200:
            result = response.json()
            print("\n✅ Generated Social Media Posts:")
            for i, post in enumerate(result.get('posts', [])[:3]):
                print(f"\n📄 Post {i+1}:")
                print(f"Content: {post.get('content', '')[:150]}...")
                print(f"Platforms: {', '.join(post.get('platforms', []))}")
                print(f"Type: {post.get('content_type', '')}")
                print(f"Hashtags: {', '.join(post.get('hashtags', [])[:5])}")


async def demo_email():
    """Demo email generation"""
    token = await get_auth_token()
    
    print("\n📧 EMAIL MARKETING COPY GENERATION")
    print("=" * 50)
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{API_BASE_URL}/api/v2/ai/generate/email",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "campaign_type": "promotional",
                "product_info": "HODOS Marketing - Launch Special 50% Off",
                "target_audience": "Marketing professionals on free trial",
                "tone": "friendly",
                "personalization_fields": ["first_name", "company_name"]
            }
        )
        
        if response.status_code == 200:
            result = response.json()
            print("\n✅ Generated Email Copy:")
            print(f"\n📧 Subject: {result.get('subject_line')}")
            print(f"📧 Preview: {result.get('preview_text')}")
            print(f"\n🔄 Alternative subjects for A/B testing:")
            for subj in result.get('alternative_subjects', []):
                print(f"  • {subj}")


async def main():
    """Run all demos"""
    print("\n🤖 HODOS AI CONTENT GENERATION DEMO")
    print("=" * 70)
    print("Showcasing AI-powered marketing content creation")
    
    try:
        await demo_facebook_ad()
        await demo_google_ads()
        await demo_social_posts()
        await demo_email()
        
        print("\n\n✅ Demo completed successfully!")
        print("\n🎯 KEY FEATURES DEMONSTRATED:")
        print("• Platform-specific ad copy (Facebook, Google, etc.)")
        print("• Multi-platform social media content")
        print("• Email marketing campaigns")
        print("• A/B testing variations")
        print("• Tone and style customization")
        print("• Keyword optimization")
        
        print("\n📊 Visit http://localhost:8001/docs for full API documentation")
        print("🤖 Visit http://localhost:7860 for AI Agent Monitoring")
        
    except Exception as e:
        print(f"\n❌ Demo error: {e}")


if __name__ == "__main__":
    asyncio.run(main())