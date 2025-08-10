#!/usr/bin/env python3
"""
Demo of Campaign Optimization Engine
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


async def demo_campaign_analysis():
    """Demo campaign performance analysis"""
    token = await get_auth_token()
    
    print("\n📊 CAMPAIGN PERFORMANCE ANALYSIS")
    print("=" * 50)
    
    # Example campaign analysis request
    analysis_request = {
        "platform": "facebook",
        "campaign_id": "fb_campaign_123",
        "lookback_days": 7
    }
    
    print("\n🔍 Analyzing campaign:")
    print(f"  Platform: {analysis_request['platform']}")
    print(f"  Campaign ID: {analysis_request['campaign_id']}")
    print(f"  Lookback: {analysis_request['lookback_days']} days")
    
    # Simulated analysis results
    analysis_results = {
        "campaign_id": "fb_campaign_123",
        "platform": "facebook",
        "date_range": {
            "start": "2025-01-02",
            "end": "2025-01-09"
        },
        "metrics": {
            "impressions": 125000,
            "clicks": 2500,
            "conversions": 125,
            "spend": 750.00,
            "roas": 4.2,
            "ctr": 2.0,
            "conversion_rate": 5.0,
            "cpc": 0.30,
            "cpm": 6.00
        },
        "performance_score": 78.5,
        "recommendations": [
            {
                "type": "improvement",
                "message": "High performance detected",
                "action": "Consider increasing budget to scale results"
            },
            {
                "type": "optimization",
                "message": "CTR above average",
                "action": "Test similar creatives in other campaigns"
            }
        ]
    }
    
    print("\n📈 Performance Metrics:")
    metrics = analysis_results["metrics"]
    print(f"  Spend: ${metrics['spend']:,.2f}")
    print(f"  Revenue: ${metrics['spend'] * metrics['roas']:,.2f}")
    print(f"  ROAS: {metrics['roas']}x")
    print(f"  Conversions: {metrics['conversions']}")
    print(f"  CTR: {metrics['ctr']}%")
    print(f"  CPC: ${metrics['cpc']}")
    
    print(f"\n⭐ Performance Score: {analysis_results['performance_score']}/100")
    
    print("\n💡 AI Recommendations:")
    for rec in analysis_results["recommendations"]:
        print(f"  • {rec['message']}")
        print(f"    → {rec['action']}")


async def demo_budget_optimization():
    """Demo AI budget optimization"""
    print("\n🤖 AI BUDGET OPTIMIZATION")
    print("=" * 50)
    
    # Example campaigns for optimization
    campaigns = [
        {"platform": "facebook", "campaign_id": "fb_123", "current_spend": 500},
        {"platform": "google", "campaign_id": "goog_456", "current_spend": 500},
        {"platform": "tiktok", "campaign_id": "tt_789", "current_spend": 500}
    ]
    
    total_budget = 2000
    
    print(f"\n💰 Current Budget Allocation (Total: ${total_budget})")
    for camp in campaigns:
        print(f"  {camp['platform'].capitalize()}: ${camp['current_spend']}")
    
    # Simulated optimization results
    optimization_result = {
        "strategy": "maximize_roas",
        "total_budget": 2000,
        "allocations": {
            "facebook:fb_123": 900,
            "google:goog_456": 700,
            "tiktok:tt_789": 400
        },
        "expected_improvements": {
            "expected_conversions": 225,
            "expected_revenue": 8500,
            "expected_roas": 4.25,
            "conversion_lift": 25.0,
            "revenue_lift": 30.5
        },
        "recommendations": [
            {
                "campaign": "facebook:fb_123",
                "type": "budget_increase",
                "message": "Budget increase recommended due to strong performance",
                "action": "Monitor closely for sustained performance at higher spend"
            },
            {
                "campaign": "tiktok:tt_789",
                "type": "budget_decrease",
                "message": "Significant budget reduction recommended due to poor performance",
                "action": "Review targeting and creatives before reducing budget"
            }
        ]
    }
    
    print(f"\n🎯 Optimization Strategy: {optimization_result['strategy'].replace('_', ' ').title()}")
    
    print("\n📊 Optimized Budget Allocation:")
    for key, budget in optimization_result["allocations"].items():
        platform = key.split(":")[0]
        print(f"  {platform.capitalize()}: ${budget:,.2f}")
    
    print("\n📈 Expected Improvements:")
    improvements = optimization_result["expected_improvements"]
    print(f"  Revenue Lift: +{improvements['revenue_lift']}%")
    print(f"  Conversion Lift: +{improvements['conversion_lift']}%")
    print(f"  Expected ROAS: {improvements['expected_roas']}x")
    print(f"  Expected Revenue: ${improvements['expected_revenue']:,.2f}")


async def demo_ab_testing():
    """Demo A/B testing capabilities"""
    print("\n🔬 A/B TESTING ENGINE")
    print("=" * 50)
    
    # Example A/B test setup
    print("\n🚀 Creating A/B Test:")
    print("  Base Campaign: Summer Sale - Facebook")
    print("  Test Duration: 14 days")
    print("  Traffic Split: 50/25/25")
    
    test_variations = [
        {
            "name": "Variant A - Higher Budget",
            "changes": {"budget_daily": "+20%"},
            "hypothesis": "Higher budget will improve reach without hurting efficiency"
        },
        {
            "name": "Variant B - Lower CPA Target",
            "changes": {"target_cpa": "-15%"},
            "hypothesis": "Lower CPA target will improve quality at slight volume cost"
        }
    ]
    
    print("\n🧪 Test Variants:")
    for i, variant in enumerate(test_variations, 1):
        print(f"\n  Variant {i}: {variant['name']}")
        print(f"  Changes: {variant['changes']}")
        print(f"  Hypothesis: {variant['hypothesis']}")
    
    # Simulated test results
    print("\n📊 Test Results (After 14 Days):")
    
    test_results = {
        "control": {
            "name": "Control - Original",
            "metrics": {
                "spend": 700,
                "conversions": 140,
                "roas": 3.5,
                "ctr": 1.8,
                "performance_score": 72
            }
        },
        "variant_a": {
            "name": "Variant A - Higher Budget",
            "metrics": {
                "spend": 840,
                "conversions": 185,
                "roas": 3.8,
                "ctr": 2.1,
                "performance_score": 81
            }
        },
        "variant_b": {
            "name": "Variant B - Lower CPA Target",
            "metrics": {
                "spend": 650,
                "conversions": 118,
                "roas": 3.2,
                "ctr": 1.9,
                "performance_score": 69
            }
        }
    }
    
    for key, result in test_results.items():
        print(f"\n  {result['name']}:")
        metrics = result['metrics']
        print(f"    Spend: ${metrics['spend']}")
        print(f"    Conversions: {metrics['conversions']}")
        print(f"    ROAS: {metrics['roas']}x")
        print(f"    Performance Score: {metrics['performance_score']}")
    
    print("\n🏆 Winner: Variant A - Higher Budget")
    print("  ROAS Lift: +8.6%")
    print("  Conversion Lift: +32.1%")
    print("  Confidence Level: 95%")
    print("\n✅ Recommendation: Implement Variant A immediately")


async def demo_optimization_rules():
    """Demo automated optimization rules"""
    print("\n⚙️ AUTOMATED OPTIMIZATION RULES")
    print("=" * 50)
    
    print("\n📋 Active Rules:")
    
    rules = [
        {
            "name": "Pause Low ROAS",
            "condition": "ROAS < 1.5 and Spend > $100",
            "action": "Pause campaign",
            "status": "Active",
            "applications": 3
        },
        {
            "name": "Scale High Performers",
            "condition": "ROAS > 4.0 and Spend > $50",
            "action": "Increase budget by 50%",
            "status": "Active",
            "applications": 7
        },
        {
            "name": "Reduce Low CTR Budget",
            "condition": "CTR < 0.5% and Impressions > 10,000",
            "action": "Reduce budget by 50%",
            "status": "Active",
            "applications": 2
        },
        {
            "name": "Pause Zero Conversions",
            "condition": "Conversions = 0 and Spend > $200",
            "action": "Pause campaign",
            "status": "Active",
            "applications": 1
        }
    ]
    
    for rule in rules:
        print(f"\n  • {rule['name']}")
        print(f"    Condition: {rule['condition']}")
        print(f"    Action: {rule['action']}")
        print(f"    Applied: {rule['applications']} times")
    
    print("\n\n🎯 Recent Rule Applications:")
    
    applications = [
        {
            "timestamp": "2025-01-09 10:30:00",
            "campaign": "Facebook - Winter Clearance",
            "rule": "Scale High Performers",
            "action": "Increased budget from $100 to $150",
            "result": "ROAS improved from 4.2x to 4.5x"
        },
        {
            "timestamp": "2025-01-09 09:15:00",
            "campaign": "Google - Brand Terms",
            "rule": "Pause Low ROAS",
            "action": "Campaign paused",
            "result": "Saved $75/day in unprofitable spend"
        },
        {
            "timestamp": "2025-01-08 14:00:00",
            "campaign": "TikTok - Product Launch",
            "rule": "Reduce Low CTR Budget",
            "action": "Reduced budget from $200 to $100",
            "result": "CTR improved after creative refresh"
        }
    ]
    
    for app in applications:
        print(f"\n  {app['timestamp']} - {app['campaign']}")
        print(f"  Rule: {app['rule']}")
        print(f"  Action: {app['action']}")
        print(f"  Result: {app['result']}")


async def demo_cross_platform_optimization():
    """Demo cross-platform optimization"""
    print("\n🌐 CROSS-PLATFORM OPTIMIZATION")
    print("=" * 50)
    
    print("\n📊 Campaign Group: Summer Sale 2025")
    print("Total Monthly Budget: $10,000")
    
    platform_performance = {
        "Facebook": {
            "campaigns": 3,
            "spend": 3000,
            "revenue": 12000,
            "roas": 4.0,
            "conversions": 300
        },
        "Google": {
            "campaigns": 2,
            "spend": 4000,
            "revenue": 14000,
            "roas": 3.5,
            "conversions": 280
        },
        "TikTok": {
            "campaigns": 2,
            "spend": 2000,
            "revenue": 5000,
            "roas": 2.5,
            "conversions": 150
        },
        "LinkedIn": {
            "campaigns": 1,
            "spend": 1000,
            "revenue": 2000,
            "roas": 2.0,
            "conversions": 40
        }
    }
    
    print("\n📈 Current Performance by Platform:")
    total_spend = 0
    total_revenue = 0
    
    for platform, metrics in platform_performance.items():
        print(f"\n  {platform}:")
        print(f"    Campaigns: {metrics['campaigns']}")
        print(f"    Spend: ${metrics['spend']:,}")
        print(f"    Revenue: ${metrics['revenue']:,}")
        print(f"    ROAS: {metrics['roas']}x")
        print(f"    Conversions: {metrics['conversions']}")
        total_spend += metrics['spend']
        total_revenue += metrics['revenue']
    
    print(f"\n  Total: ${total_spend:,} → ${total_revenue:,} (ROAS: {total_revenue/total_spend:.1f}x)")
    
    print("\n🤖 AI Cross-Platform Recommendations:")
    
    recommendations = [
        {
            "action": "Budget Reallocation",
            "detail": "Shift $1,000 from LinkedIn to Facebook",
            "reason": "Facebook showing 2x better ROAS",
            "impact": "+$2,000 monthly revenue"
        },
        {
            "action": "Campaign Consolidation",
            "detail": "Merge underperforming Google campaigns",
            "reason": "Reduce management overhead and improve data density",
            "impact": "+15% efficiency gain"
        },
        {
            "action": "Creative Syndication",
            "detail": "Port top Facebook creatives to TikTok",
            "reason": "Proven creatives may improve TikTok ROAS",
            "impact": "Potential +0.5x ROAS improvement"
        },
        {
            "action": "Dayparting Alignment",
            "detail": "Sync ad schedules across all platforms",
            "reason": "Users convert best 6-9 PM across all channels",
            "impact": "+8% conversion rate"
        }
    ]
    
    for rec in recommendations:
        print(f"\n  ✨ {rec['action']}")
        print(f"     {rec['detail']}")
        print(f"     Why: {rec['reason']}")
        print(f"     Expected Impact: {rec['impact']}")


async def main():
    """Run all optimization demos"""
    print("\n🚀 HODOS CAMPAIGN OPTIMIZATION ENGINE DEMO")
    print("=" * 70)
    print("AI-powered optimization for maximum marketing performance")
    
    try:
        # Run demos
        await demo_campaign_analysis()
        await demo_budget_optimization()
        await demo_ab_testing()
        await demo_optimization_rules()
        await demo_cross_platform_optimization()
        
        print("\n\n✅ Demo completed!")
        print("\n🎯 KEY FEATURES:")
        print("• AI-powered budget optimization across campaigns")
        print("• Automated A/B testing with statistical analysis")
        print("• Performance-based optimization rules")
        print("• Cross-platform budget allocation")
        print("• Real-time campaign performance scoring")
        
        print("\n💡 BENEFITS:")
        print("• Increase ROAS by 30%+ with AI optimization")
        print("• Save 10+ hours/week on manual optimization")
        print("• Never miss optimization opportunities")
        print("• Data-driven decisions backed by AI")
        print("• Automated scaling of winning campaigns")
        
        print("\n📊 Visit http://localhost:8001/docs for optimization API")
        
    except Exception as e:
        print(f"\n❌ Demo error: {e}")


if __name__ == "__main__":
    asyncio.run(main())