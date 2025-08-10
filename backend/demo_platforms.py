#!/usr/bin/env python3
"""
Demo of Multi-Platform Ad Management
"""

import asyncio
import httpx
import json
from datetime import datetime, timedelta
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


async def demo_platform_connection():
    """Demo connecting platform accounts"""
    token = await get_auth_token()
    
    print("\n🔗 PLATFORM CONNECTION DEMO")
    print("=" * 50)
    
    # Note: In a real scenario, these would be actual API credentials
    # For demo purposes, showing the structure
    
    platforms_config = {
        "facebook": {
            "platform": "facebook",
            "credentials": {
                "access_token": "demo_facebook_token",
                "app_id": "demo_app_id",
                "app_secret": "demo_app_secret"
            },
            "account_name": "Demo Facebook Account"
        },
        "google": {
            "platform": "google",
            "credentials": {
                "developer_token": "demo_google_token",
                "client_id": "demo_client_id",
                "client_secret": "demo_client_secret",
                "refresh_token": "demo_refresh_token",
                "customer_id": "1234567890"
            },
            "account_name": "Demo Google Ads Account"
        },
        "tiktok": {
            "platform": "tiktok",
            "credentials": {
                "access_token": "demo_tiktok_token",
                "app_id": "demo_app_id",
                "secret": "demo_secret"
            },
            "account_name": "Demo TikTok Account"
        }
    }
    
    print("\n📱 Platform Connection Structure:")
    for platform, config in platforms_config.items():
        print(f"\n{platform.upper()}:")
        print(f"  - Credentials: {list(config['credentials'].keys())}")
        print(f"  - Account Name: {config['account_name']}")


async def demo_campaign_creation():
    """Demo creating campaigns across platforms"""
    token = await get_auth_token()
    
    print("\n🚀 MULTI-PLATFORM CAMPAIGN CREATION")
    print("=" * 50)
    
    # Example campaign data
    campaign_data = {
        "name": "Summer Sale 2025",
        "objective": "conversions",
        "platforms": ["facebook", "google", "tiktok"],
        "account_mapping": {
            "facebook": "act_123456789",
            "google": "1234567890",
            "tiktok": "7654321098"
        },
        "budget_daily": 100.00,
        "start_time": datetime.now().isoformat(),
        "end_time": (datetime.now() + timedelta(days=30)).isoformat()
    }
    
    print("\n📋 Campaign Details:")
    print(f"  Name: {campaign_data['name']}")
    print(f"  Objective: {campaign_data['objective']}")
    print(f"  Platforms: {', '.join(campaign_data['platforms'])}")
    print(f"  Daily Budget: ${campaign_data['budget_daily']}")
    print(f"  Duration: 30 days")
    
    print("\n✨ What would happen:")
    print("  1. Create identical campaign structure on each platform")
    print("  2. Apply platform-specific optimizations")
    print("  3. Set up consistent tracking across platforms")
    print("  4. Return campaign IDs for each platform")


async def demo_campaign_management():
    """Demo campaign management features"""
    print("\n🎯 CAMPAIGN MANAGEMENT FEATURES")
    print("=" * 50)
    
    print("\n1️⃣ Bulk Operations:")
    print("  • Pause underperforming campaigns across all platforms")
    print("  • Resume seasonal campaigns with one click")
    print("  • Delete ended campaigns in bulk")
    
    print("\n2️⃣ Cross-Platform Duplication:")
    print("  • Found a winning Facebook campaign?")
    print("  • Duplicate to Google Ads and TikTok instantly")
    print("  • Automatic format adaptation for each platform")
    
    print("\n3️⃣ Unified Reporting:")
    print("  • See all campaign metrics in one dashboard")
    print("  • Compare performance across platforms")
    print("  • Identify best-performing channels")


async def demo_budget_optimization():
    """Demo budget optimization"""
    print("\n💰 BUDGET OPTIMIZATION ENGINE")
    print("=" * 50)
    
    # Example optimization scenario
    campaigns = [
        {"name": "FB - Summer Sale", "platform": "facebook", "spend": 500, "revenue": 2500, "roas": 5.0},
        {"name": "Google - Summer Sale", "platform": "google", "spend": 500, "revenue": 1500, "roas": 3.0},
        {"name": "TikTok - Summer Sale", "platform": "tiktok", "spend": 500, "revenue": 1000, "roas": 2.0}
    ]
    
    total_budget = 3000
    
    print(f"\n📊 Current Performance (Total Budget: ${total_budget}):")
    for camp in campaigns:
        print(f"  {camp['name']}: Spend ${camp['spend']} → Revenue ${camp['revenue']} (ROAS: {camp['roas']}x)")
    
    print(f"\n🤖 AI-Optimized Budget Allocation:")
    # Weighted by ROAS
    total_roas = sum(c['roas'] for c in campaigns)
    for camp in campaigns:
        optimized_budget = (camp['roas'] / total_roas) * total_budget
        print(f"  {camp['name']}: ${optimized_budget:.2f} (was ${camp['spend']})")
    
    print("\n✨ Benefits:")
    print("  • Automatically shift budget to best performers")
    print("  • React to performance changes in real-time")
    print("  • Maximize overall ROAS across all platforms")


async def demo_api_structure():
    """Show API endpoint structure"""
    print("\n🔧 API ENDPOINTS")
    print("=" * 50)
    
    endpoints = [
        {
            "method": "POST",
            "path": "/api/v1/platforms/connect",
            "description": "Connect a new platform account"
        },
        {
            "method": "GET",
            "path": "/api/v1/platforms/accounts",
            "description": "List connected platform accounts"
        },
        {
            "method": "POST",
            "path": "/api/v1/platforms/campaigns/create",
            "description": "Create campaign on single platform"
        },
        {
            "method": "POST",
            "path": "/api/v1/platforms/campaigns/multi-platform",
            "description": "Create campaign across multiple platforms"
        },
        {
            "method": "POST",
            "path": "/api/v1/platforms/campaigns/pause",
            "description": "Pause multiple campaigns"
        },
        {
            "method": "POST",
            "path": "/api/v1/platforms/campaigns/metrics",
            "description": "Get campaign performance metrics"
        },
        {
            "method": "POST",
            "path": "/api/v1/platforms/campaigns/optimize-budget",
            "description": "Optimize budget allocation with AI"
        }
    ]
    
    for endpoint in endpoints:
        print(f"\n{endpoint['method']} {endpoint['path']}")
        print(f"  → {endpoint['description']}")


async def main():
    """Run all demos"""
    print("\n🤖 HODOS MULTI-PLATFORM AD MANAGEMENT DEMO")
    print("=" * 70)
    print("Manage campaigns across Facebook, Google, TikTok, LinkedIn from one place")
    
    try:
        # Run demos that don't require auth
        await demo_platform_connection()
        await demo_campaign_creation()
        await demo_campaign_management()
        await demo_budget_optimization()
        await demo_api_structure()
        
        print("\n\n✅ Demo completed!")
        print("\n🎯 KEY FEATURES:")
        print("• One-click multi-platform campaign creation")
        print("• Unified campaign management across all platforms")
        print("• AI-powered budget optimization")
        print("• Cross-platform performance tracking")
        print("• Bulk operations and automation")
        
        print("\n💡 NEXT STEPS:")
        print("1. Connect your platform accounts")
        print("2. Create your first multi-platform campaign")
        print("3. Let AI optimize your budget allocation")
        print("4. Track performance in unified dashboard")
        
        print("\n📊 Visit http://localhost:8001/docs for full API documentation")
        
    except Exception as e:
        print(f"\n❌ Demo error: {e}")


if __name__ == "__main__":
    asyncio.run(main())