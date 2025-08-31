#!/usr/bin/env python3
"""Test script for MarketingCrewV2Agent to verify functionality"""

import asyncio
import json
import sys
import os
from datetime import datetime, UTC

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.database import get_session
from agents.marketing_crew_v2 import MarketingCrewV2Agent, get_marketing_crew_v2_agent


async def test_agent_initialization():
    """Test agent initialization"""
    print("🧪 Testing MarketingCrewV2Agent initialization...")
    
    try:
        async with get_session() as session:
            agent = await get_marketing_crew_v2_agent(session)
            print(f"✅ Agent initialized: {agent.name}")
            print(f"✅ Tools available: {len(agent.tools)}")
            
            # Verify all required tools are present
            tool_names = [tool.name for tool in agent.tools]
            required_tools = [
                "orchestrate_adaptive_campaign",
                "optimize_agent_allocation", 
                "predict_campaign_success",
                "auto_scale_operations",
                "execute_parallel_campaigns"
            ]
            
            missing_tools = [tool for tool in required_tools if tool not in tool_names]
            if missing_tools:
                print(f"❌ Missing tools: {missing_tools}")
                return False
            else:
                print(f"✅ All required tools present: {required_tools}")
                
            return True
    except Exception as e:
        print(f"❌ Agent initialization failed: {e}")
        return False


async def test_orchestrate_adaptive_campaign():
    """Test orchestrate_adaptive_campaign tool"""
    print("\n🧪 Testing orchestrate_adaptive_campaign...")
    
    try:
        async with get_session() as session:
            agent = await get_marketing_crew_v2_agent(session)
            
            # Test valid campaign orchestration
            campaign_data = {
                "campaign_id": "test_campaign_001",
                "campaign_objectives": {
                    "type": "lead_generation",
                    "platforms": ["facebook", "google"],
                    "budget": {"total": 5000, "daily": 100},
                    "timeline": {"duration_days": 30},
                    "goals": ["increase_conversions", "reduce_cpc"],
                    "target_audience": {
                        "segments": ["tech_professionals", "small_business_owners"]
                    }
                },
                "orchestration_strategy": "intelligent_adaptive",
                "enable_ml_optimization": True,
                "optimization_goals": ["performance", "cost_efficiency"]
            }
            
            result = await agent.orchestrate_adaptive_campaign(
                campaign_data["campaign_id"],
                campaign_data["campaign_objectives"],
                campaign_data["orchestration_strategy"],
                campaign_data["enable_ml_optimization"],
                campaign_data["optimization_goals"]
            )
            
            if result["success"]:
                print("✅ Adaptive campaign orchestration successful")
                print(f"   Campaign ID: {result['data']['campaign_id']}")
                print(f"   Strategy: {result['data']['orchestration_strategy']}")
                print(f"   ML Optimization: {result['data']['ml_optimization_enabled']}")
            else:
                print(f"❌ Adaptive campaign orchestration failed: {result['error']}")
                return False
                
            # Test with invalid input
            result_invalid = await agent.orchestrate_adaptive_campaign(
                "invalid_campaign",
                {},  # Empty objectives
                "intelligent_adaptive"
            )
            
            if not result_invalid["success"]:
                print("✅ Error handling works for invalid input")
            else:
                print("❌ Should have failed with empty objectives")
                return False
                
            return True
    except Exception as e:
        print(f"❌ orchestrate_adaptive_campaign test failed: {e}")
        return False


async def test_predict_campaign_success():
    """Test predict_campaign_success tool"""
    print("\n🧪 Testing predict_campaign_success...")
    
    try:
        async with get_session() as session:
            agent = await get_marketing_crew_v2_agent(session)
            
            # Test valid campaign prediction
            campaign_data = {
                "campaign_id": "prediction_test_001",
                "budget": 10000,
                "duration_days": 30,
                "target_audience": {
                    "size": 100000,
                    "demographics": "25-45_professionals"
                },
                "platforms": ["facebook", "google", "linkedin"],
                "content_types": ["video", "image", "text"],
                "objectives": ["lead_generation", "brand_awareness"]
            }
            
            result = await agent.predict_campaign_success(
                campaign_data,
                prediction_model="ensemble_hybrid",
                include_confidence_intervals=True,
                feature_importance=True
            )
            
            if result["success"]:
                print("✅ Campaign success prediction successful")
                print(f"   Success Probability: {result['data']['success_probability']:.2f}")
                print(f"   Confidence Score: {result['data']['confidence_score']:.2f}")
                print(f"   Model Used: {result['data']['prediction_model']}")
            else:
                print(f"❌ Campaign success prediction failed: {result['error']}")
                return False
                
            # Test with missing required fields
            invalid_data = {"budget": 1000}  # Missing required fields
            result_invalid = await agent.predict_campaign_success(invalid_data)
            
            if not result_invalid["success"]:
                print("✅ Error handling works for missing required fields")
            else:
                print("❌ Should have failed with missing required fields")
                return False
                
            return True
    except Exception as e:
        print(f"❌ predict_campaign_success test failed: {e}")
        return False


async def test_optimize_agent_allocation():
    """Test optimize_agent_allocation tool"""
    print("\n🧪 Testing optimize_agent_allocation...")
    
    try:
        async with get_session() as session:
            agent = await get_marketing_crew_v2_agent(session)
            
            # Test valid agent allocation optimization
            current_allocation = {
                "content_generator": {"count": 2, "utilization": 0.85, "performance": 0.78},
                "analytics_specialist": {"count": 1, "utilization": 0.95, "performance": 0.92},
                "campaign_optimizer": {"count": 1, "utilization": 0.60, "performance": 0.88},
                "social_media_manager": {"count": 3, "utilization": 0.70, "performance": 0.82}
            }
            
            target_metrics = {
                "throughput_improvement": 0.25,
                "cost_reduction": 0.15,
                "quality_score": 0.85,
                "response_time_ms": 2000
            }
            
            result = await agent.optimize_agent_allocation(
                current_allocation,
                optimization_criteria="performance_optimized",
                target_metrics=target_metrics,
                time_horizon="24h"
            )
            
            if result["success"]:
                print("✅ Agent allocation optimization successful")
                print(f"   Optimization Criteria: {result['data']['optimization_criteria']}")
                print(f"   Optimization Confidence: {result['data']['optimization_confidence']:.2f}")
                print(f"   Cost Savings: ${result['data']['cost_analysis']['cost_savings']:.2f}")
            else:
                print(f"❌ Agent allocation optimization failed: {result['error']}")
                return False
                
            # Test with empty allocation
            result_invalid = await agent.optimize_agent_allocation({})
            
            if not result_invalid["success"]:
                print("✅ Error handling works for empty allocation data")
            else:
                print("❌ Should have failed with empty allocation data")
                return False
                
            return True
    except Exception as e:
        print(f"❌ optimize_agent_allocation test failed: {e}")
        return False


async def test_execute_parallel_campaigns():
    """Test execute_parallel_campaigns tool"""
    print("\n🧪 Testing execute_parallel_campaigns...")
    
    try:
        async with get_session() as session:
            agent = await get_marketing_crew_v2_agent(session)
            
            # Test valid parallel campaign execution
            campaign_definitions = [
                {
                    "campaign_id": "parallel_001",
                    "type": "lead_generation",
                    "budget": 5000,
                    "duration_days": 14,
                    "platforms": ["facebook"],
                    "target_audience": {"size": 50000}
                },
                {
                    "campaign_id": "parallel_002", 
                    "type": "brand_awareness",
                    "budget": 3000,
                    "duration_days": 21,
                    "platforms": ["google"],
                    "target_audience": {"size": 75000}
                },
                {
                    "campaign_id": "parallel_003",
                    "type": "retargeting",
                    "budget": 2000,
                    "duration_days": 7,
                    "platforms": ["facebook", "google"],
                    "target_audience": {"size": 25000}
                }
            ]
            
            result = await agent.execute_parallel_campaigns(
                campaign_definitions,
                execution_strategy="optimized_parallel",
                max_parallel_limit=5,
                performance_monitoring=True
            )
            
            if result["success"]:
                print("✅ Parallel campaign execution successful")
                print(f"   Total Campaigns: {result['data']['total_campaigns']}")
                print(f"   Campaigns Executed: {result['data']['campaigns_executed']}")
                print(f"   Execution Strategy: {result['data']['execution_strategy']}")
                print(f"   Efficiency: {result['data']['efficiency_metrics']['overall_efficiency']:.2f}")
            else:
                print(f"❌ Parallel campaign execution failed: {result['error']}")
                return False
                
            # Test with empty campaign list
            result_invalid = await agent.execute_parallel_campaigns([])
            
            if not result_invalid["success"]:
                print("✅ Error handling works for empty campaign list")
            else:
                print("❌ Should have failed with empty campaign list")
                return False
                
            return True
    except Exception as e:
        print(f"❌ execute_parallel_campaigns test failed: {e}")
        return False


async def test_auto_scale_operations():
    """Test auto_scale_operations tool"""
    print("\n🧪 Testing auto_scale_operations...")
    
    try:
        async with get_session() as session:
            agent = await get_marketing_crew_v2_agent(session)
            
            # Test valid auto-scaling
            performance_thresholds = {
                "cpu_utilization": 0.75,
                "memory_usage": 0.80,
                "queue_length": 50,
                "response_time_ms": 3000,
                "throughput_ops_sec": 100,
                "error_rate": 0.05
            }
            
            result = await agent.auto_scale_operations(
                scaling_trigger="demand_based",
                scaling_mode="predictive_scale",
                performance_thresholds=performance_thresholds,
                cost_optimization=True,
                max_scale_factor=5.0
            )
            
            if result["success"]:
                print("✅ Auto-scale operations successful")
                print(f"   Scaling Trigger: {result['data']['scaling_trigger']}")
                print(f"   Scaling Mode: {result['data']['scaling_mode']}")
                if result['data']['scaling_executed']:
                    print(f"   Scaling Executed: Yes")
                    print(f"   Cost Impact: ${result['data']['cost_impact']['scaling_cost']:.2f}")
                else:
                    print(f"   Scaling Executed: No - {result['data']['message']}")
            else:
                print(f"❌ Auto-scale operations failed: {result['error']}")
                return False
                
            # Test with invalid scale factor
            result_invalid = await agent.auto_scale_operations(max_scale_factor=-1)
            
            if not result_invalid["success"]:
                print("✅ Error handling works for invalid scale factor")
            else:
                print("❌ Should have failed with invalid scale factor")
                return False
                
            return True
    except Exception as e:
        print(f"❌ auto_scale_operations test failed: {e}")
        return False


async def main():
    """Run all tests"""
    print("🚀 Starting MarketingCrewV2Agent Tests")
    print("=" * 50)
    
    tests = [
        test_agent_initialization,
        test_orchestrate_adaptive_campaign,
        test_predict_campaign_success,
        test_optimize_agent_allocation,
        test_execute_parallel_campaigns,
        test_auto_scale_operations
    ]
    
    passed = 0
    failed = 0
    
    for test_func in tests:
        try:
            result = await test_func()
            if result:
                passed += 1
                print(f"✅ {test_func.__name__} PASSED")
            else:
                failed += 1
                print(f"❌ {test_func.__name__} FAILED")
        except Exception as e:
            failed += 1
            print(f"❌ {test_func.__name__} FAILED with exception: {e}")
    
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("🎉 All tests passed! MarketingCrewV2Agent is working correctly.")
        return True
    else:
        print(f"⚠️  {failed} tests failed. Please check the implementation.")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)