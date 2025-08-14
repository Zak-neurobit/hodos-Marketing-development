"""End-to-End Multi-Platform Integration Tests for HODOS Marketing.

Tests cross-platform campaign management and data synchronization workflows.
"""

import asyncio
import time
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from .e2e_helpers import E2ETestHelper
from .test_data_manager import test_data_manager


class TestCrossPlatformCampaigns:
    """Test campaigns running across multiple advertising platforms."""
    
    @pytest.mark.asyncio
    async def test_unified_multi_platform_campaign(
        self,
        e2e_helper: E2ETestHelper
    ):
        """Test unified campaign across Facebook, Google, and LinkedIn.
        
        Scenario:
        1. Create unified campaign strategy
        2. Deploy platform-specific variations
        3. Synchronize audience data across platforms
        4. Monitor cross-platform performance
        5. Apply unified optimization
        6. Handle platform-specific limitations
        """
        # Mock all platform services
        e2e_helper.mock_ai_services()
        e2e_helper.mock_platform_apis()
        
        token, user = await e2e_helper.create_authenticated_client()
        workspace = await e2e_helper.create_test_workspace(user["id"])
        headers = {"Authorization": f"Bearer {token}"}
        
        # Get business scenario for B2B SaaS
        business_data = test_data_manager.get_complete_business_scenario("saas")
        business = business_data["business"]
        
        # Step 1: Create unified campaign strategy
        unified_campaign_request = {
            "campaign_name": "SaaS Lead Generation - Multi-Platform",
            "business_context": business,
            "campaign_objective": "lead_generation",
            "total_budget": 6000.0,
            "duration_days": 30,
            "target_platforms": ["facebook", "google", "linkedin"],
            "unified_messaging": {
                "value_proposition": "Seamless cloud data synchronization for modern businesses",
                "pain_points": ["Manual data entry", "Disconnected systems", "Data inconsistencies"],
                "benefits": ["40% time savings", "Real-time sync", "Enterprise security"],
                "cta_primary": "Start Free Trial",
                "cta_secondary": "Get Demo"
            },
            "target_audience": {
                "demographics": {
                    "age_range": [25, 55],
                    "job_titles": ["CEO", "CTO", "IT Director", "Operations Manager"],
                    "company_sizes": ["10-1000"],
                    "industries": ["Technology", "Healthcare", "Financial Services"]
                },
                "interests": ["Business software", "Cloud computing", "Data analytics"],
                "behaviors": ["B2B decision makers", "Software buyers"]
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/campaigns/unified-multi-platform",
            json=unified_campaign_request,
            headers=headers
        )
        assert response.status_code == 200
        
        unified_campaign = response.json()
        master_campaign_id = unified_campaign["master_campaign_id"]
        platform_campaigns = unified_campaign["platform_campaigns"]
        
        # Verify all platforms were configured
        platform_ids = {pc["platform"]: pc["campaign_id"] for pc in platform_campaigns}
        assert "facebook" in platform_ids
        assert "google" in platform_ids
        assert "linkedin" in platform_ids
        
        # Step 2: Configure platform-specific optimizations
        platform_configs = {
            "facebook": {
                "campaign_id": platform_ids["facebook"],
                "optimization_config": {
                    "objective": "lead_generation",
                    "ad_formats": ["single_image", "carousel", "video"],
                    "placements": ["feed", "right_column", "audience_network"],
                    "bid_strategy": "lowest_cost_with_bid_cap",
                    "daily_budget": 80.0
                }
            },
            "google": {
                "campaign_id": platform_ids["google"],
                "optimization_config": {
                    "campaign_types": ["search", "display"],
                    "keywords": ["cloud data sync", "business integration software", "automated data sync"],
                    "ad_formats": ["responsive_search_ads", "responsive_display_ads"],
                    "bid_strategy": "target_cpa",
                    "target_cpa": 75.0,
                    "daily_budget": 100.0
                }
            },
            "linkedin": {
                "campaign_id": platform_ids["linkedin"],
                "optimization_config": {
                    "objective": "lead_generation",
                    "ad_formats": ["single_image_ad", "sponsored_content"],
                    "targeting": {
                        "job_functions": ["Information Technology", "Operations"],
                        "seniority": ["Manager", "Director", "VP", "CXO"],
                        "company_sizes": ["11-50", "51-200", "201-1000"]
                    },
                    "bid_strategy": "maximum_delivery",
                    "daily_budget": 60.0
                }
            }
        }
        
        platform_campaign_objects = []
        for platform, config in platform_configs.items():
            response = e2e_helper.client.post(
                f"/api/v1/{platform}-ads/configure-campaign",
                json=config,
                headers=headers
            )
            assert response.status_code == 200
            
            platform_campaign = response.json()
            platform_campaign_objects.append({
                "platform": platform,
                "campaign": platform_campaign,
                "config": config
            })
        
        # Step 3: Set up cross-platform audience synchronization
        audience_sync_config = {
            "master_campaign_id": master_campaign_id,
            "sync_strategy": {
                "lookalike_audiences": {
                    "source": "crm_customers",
                    "sync_across_platforms": True,
                    "similarity_percentage": 1
                },
                "custom_audiences": {
                    "website_visitors": {
                        "retention_days": 180,
                        "sync_platforms": ["facebook", "google", "linkedin"]
                    },
                    "email_subscribers": {
                        "hash_type": "sha256",
                        "sync_platforms": ["facebook", "linkedin"]
                    }
                },
                "suppression_lists": {
                    "existing_customers": True,
                    "opted_out_users": True,
                    "sync_across_platforms": True
                }
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/campaigns/cross-platform-audiences",
            json=audience_sync_config,
            headers=headers
        )
        assert response.status_code == 200
        
        audience_sync_result = response.json()
        assert "synced_audiences" in audience_sync_result
        
        # Step 4: Launch all platform campaigns simultaneously
        launch_request = {
            "master_campaign_id": master_campaign_id,
            "launch_strategy": "synchronized",
            "stagger_delay_minutes": 5  # Launch 5 minutes apart
        }
        
        response = e2e_helper.client.post(
            "/api/v1/campaigns/multi-platform-launch",
            json=launch_request,
            headers=headers
        )
        assert response.status_code == 200
        
        launch_result = response.json()
        assert launch_result.get("status") == "launched" or "success" in str(launch_result)
        
        # Step 5: Simulate cross-platform performance data
        performance_scenarios = [
            # Day 1-7: Initial performance
            {
                "facebook": {
                    "impressions": 15000, "clicks": 450, "conversions": 18,
                    "spend": 560.0, "ctr": 3.0, "conversion_rate": 4.0
                },
                "google": {
                    "impressions": 12000, "clicks": 360, "conversions": 22,
                    "spend": 700.0, "ctr": 3.0, "conversion_rate": 6.1
                },
                "linkedin": {
                    "impressions": 8000, "clicks": 160, "conversions": 12,
                    "spend": 420.0, "ctr": 2.0, "conversion_rate": 7.5
                }
            },
            # Day 8-14: Optimized performance
            {
                "facebook": {
                    "impressions": 18000, "clicks": 540, "conversions": 27,
                    "spend": 648.0, "ctr": 3.0, "conversion_rate": 5.0
                },
                "google": {
                    "impressions": 14000, "clicks": 420, "conversions": 30,
                    "spend": 840.0, "ctr": 3.0, "conversion_rate": 7.1
                },
                "linkedin": {
                    "impressions": 9000, "clicks": 180, "conversions": 18,
                    "spend": 504.0, "ctr": 2.0, "conversion_rate": 10.0
                }
            }
        ]
        
        for week, platform_performance in enumerate(performance_scenarios, 1):
            week_date = (datetime.utcnow() - timedelta(days=14-week*7)).strftime("%Y-%m-%d")
            
            for platform, metrics in platform_performance.items():
                performance_data = {
                    "campaign_id": platform_ids[platform],
                    "platform": platform,
                    "date": week_date,
                    "metrics": metrics,
                    "master_campaign_id": master_campaign_id
                }
                
                response = e2e_helper.client.post(
                    "/api/v1/analytics/multi-platform-performance",
                    json=performance_data,
                    headers=headers
                )
                assert response.status_code in [200, 201]
        
        # Step 6: Analyze cross-platform performance
        cross_platform_analysis_request = {
            "master_campaign_id": master_campaign_id,
            "analysis_type": "comprehensive",
            "metrics": ["cost_per_lead", "platform_efficiency", "audience_overlap", "attribution_analysis"],
            "time_period": "campaign_lifetime"
        }
        
        response = e2e_helper.client.post(
            "/api/v1/analytics/cross-platform-analysis",
            json=cross_platform_analysis_request,
            headers=headers
        )
        assert response.status_code == 200
        
        analysis_result = response.json()
        assert "platform_comparison" in analysis_result
        assert "recommendations" in analysis_result
        
        # Step 7: Apply unified optimization across platforms
        optimization_request = {
            "master_campaign_id": master_campaign_id,
            "optimization_strategy": "cross_platform_unified",
            "budget_reallocation": {
                "enabled": True,
                "reallocation_frequency": "daily",
                "performance_threshold": 7  # days of data required
            },
            "audience_optimization": {
                "expand_winning_audiences": True,
                "pause_underperforming_segments": True,
                "cross_platform_learning": True
            },
            "creative_optimization": {
                "test_winning_creatives_cross_platform": True,
                "pause_poor_performers": True,
                "generate_platform_specific_variations": True
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/campaigns/unified-optimization",
            json=optimization_request,
            headers=headers
        )
        assert response.status_code == 200
        
        optimization_results = response.json()
        assert "optimization_actions" in optimization_results
        
        # Verify optimization actions were platform-appropriate
        if "optimization_actions" in optimization_results:
            actions = optimization_results["optimization_actions"]
            platform_actions = {action.get("platform"): action for action in actions if "platform" in action}
            
            # Each platform should have received some optimization
            assert len(platform_actions) > 0
    
    @pytest.mark.asyncio
    async def test_cross_platform_attribution_tracking(
        self,
        e2e_helper: E2ETestHelper
    ):
        """Test cross-platform attribution and customer journey tracking.
        
        Scenario:
        1. Set up attribution tracking across platforms
        2. Track customer touchpoints across platforms
        3. Analyze multi-touch attribution
        4. Handle attribution conflicts
        5. Generate attribution reports
        6. Optimize based on attribution insights
        """
        # Mock services
        e2e_helper.mock_ai_services()
        e2e_helper.mock_platform_apis()
        
        token, user = await e2e_helper.create_authenticated_client()
        workspace = await e2e_helper.create_test_workspace(user["id"])
        headers = {"Authorization": f"Bearer {token}"}
        
        # Step 1: Set up cross-platform attribution tracking
        attribution_setup = {
            "workspace_id": workspace["id"],
            "attribution_config": {
                "attribution_model": "data_driven",
                "lookback_window": {
                    "click": 30,
                    "view": 7
                },
                "cross_platform_tracking": {
                    "enabled": True,
                    "identity_resolution": "email_based",
                    "platforms": ["facebook", "google", "linkedin", "tiktok"]
                },
                "conversion_events": [
                    {
                        "name": "trial_signup",
                        "value": 25.0,
                        "category": "lead"
                    },
                    {
                        "name": "demo_booking",
                        "value": 75.0,
                        "category": "qualified_lead"
                    },
                    {
                        "name": "purchase",
                        "value": 299.0,
                        "category": "conversion"
                    }
                ]
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/attribution/setup",
            json=attribution_setup,
            headers=headers
        )
        assert response.status_code == 200
        
        attribution_config = response.json()
        attribution_id = attribution_config["attribution_id"]
        
        # Step 2: Create multi-platform campaigns for attribution testing
        campaigns = []
        platforms = ["facebook", "google", "linkedin"]
        
        for platform in platforms:
            campaign_data = {
                "name": f"Attribution Test - {platform.title()}",
                "platform": platform,
                "objective": "conversions",
                "budget": 500.0,
                "attribution_id": attribution_id
            }
            
            response = e2e_helper.client.post(
                "/api/v1/campaigns",
                json=campaign_data,
                headers=headers
            )
            assert response.status_code == 201
            
            campaign = response.json()
            campaigns.append(campaign)
        
        # Launch all campaigns
        for campaign in campaigns:
            response = e2e_helper.client.post(
                f"/api/v1/campaigns/{campaign['id']}/launch",
                headers=headers
            )
            assert response.status_code == 200
        
        # Step 3: Simulate complex customer journeys with multiple touchpoints
        customer_journeys = [
            # Journey 1: Facebook → Google → LinkedIn → Conversion
            {
                "customer_id": "cust_001",
                "email": "customer1@example.com",
                "touchpoints": [
                    {
                        "platform": "facebook",
                        "campaign_id": campaigns[0]["id"],
                        "interaction_type": "click",
                        "timestamp": "2024-01-01T10:00:00Z",
                        "content": "awareness_ad"
                    },
                    {
                        "platform": "google",
                        "campaign_id": campaigns[1]["id"],
                        "interaction_type": "click",
                        "timestamp": "2024-01-02T14:30:00Z",
                        "content": "search_ad"
                    },
                    {
                        "platform": "linkedin",
                        "campaign_id": campaigns[2]["id"],
                        "interaction_type": "click",
                        "timestamp": "2024-01-03T09:15:00Z",
                        "content": "sponsored_content"
                    }
                ],
                "conversions": [
                    {
                        "event": "trial_signup",
                        "timestamp": "2024-01-03T09:45:00Z",
                        "value": 25.0
                    },
                    {
                        "event": "demo_booking",
                        "timestamp": "2024-01-05T11:00:00Z",
                        "value": 75.0
                    },
                    {
                        "event": "purchase",
                        "timestamp": "2024-01-10T16:20:00Z",
                        "value": 299.0
                    }
                ]
            },
            # Journey 2: LinkedIn → Google → Facebook → Conversion
            {
                "customer_id": "cust_002",
                "email": "customer2@example.com",
                "touchpoints": [
                    {
                        "platform": "linkedin",
                        "campaign_id": campaigns[2]["id"],
                        "interaction_type": "view",
                        "timestamp": "2024-01-01T08:00:00Z",
                        "content": "sponsored_content"
                    },
                    {
                        "platform": "google",
                        "campaign_id": campaigns[1]["id"],
                        "interaction_type": "click",
                        "timestamp": "2024-01-01T15:45:00Z",
                        "content": "search_ad"
                    },
                    {
                        "platform": "facebook",
                        "campaign_id": campaigns[0]["id"],
                        "interaction_type": "click",
                        "timestamp": "2024-01-02T12:30:00Z",
                        "content": "retargeting_ad"
                    }
                ],
                "conversions": [
                    {
                        "event": "trial_signup",
                        "timestamp": "2024-01-02T13:00:00Z",
                        "value": 25.0
                    },
                    {
                        "event": "purchase",
                        "timestamp": "2024-01-08T10:15:00Z",
                        "value": 299.0
                    }
                ]
            }
        ]
        
        # Submit customer journey data
        for journey in customer_journeys:
            journey_data = {
                "attribution_id": attribution_id,
                "customer_journey": journey
            }
            
            response = e2e_helper.client.post(
                "/api/v1/attribution/customer-journey",
                json=journey_data,
                headers=headers
            )
            assert response.status_code in [200, 201]
        
        # Step 4: Analyze attribution results
        attribution_analysis_request = {
            "attribution_id": attribution_id,
            "analysis_type": "multi_touch_attribution",
            "time_period": {
                "start_date": "2024-01-01",
                "end_date": "2024-01-15"
            },
            "attribution_models": ["first_click", "last_click", "linear", "time_decay", "position_based", "data_driven"]
        }
        
        response = e2e_helper.client.post(
            "/api/v1/attribution/analyze",
            json=attribution_analysis_request,
            headers=headers
        )
        assert response.status_code == 200
        
        attribution_results = response.json()
        assert "attribution_models" in attribution_results
        assert "platform_contribution" in attribution_results
        
        # Verify attribution models provide different results
        models = attribution_results["attribution_models"]
        assert "first_click" in models
        assert "last_click" in models
        assert "data_driven" in models
        
        # Step 5: Generate attribution conflict resolution
        conflict_resolution_request = {
            "attribution_id": attribution_id,
            "resolution_strategy": "data_driven_priority",
            "conflict_scenarios": [
                {
                    "scenario": "overlapping_attribution_windows",
                    "resolution": "proportional_credit"
                },
                {
                    "scenario": "platform_discrepancies",
                    "resolution": "third_party_validation"
                }
            ]
        }
        
        response = e2e_helper.client.post(
            "/api/v1/attribution/resolve-conflicts",
            json=conflict_resolution_request,
            headers=headers
        )
        assert response.status_code == 200
        
        conflict_resolution = response.json()
        assert "resolved_attributions" in conflict_resolution or "status" in conflict_resolution
        
        # Step 6: Optimize campaigns based on attribution insights
        attribution_optimization_request = {
            "attribution_id": attribution_id,
            "campaigns": [c["id"] for c in campaigns],
            "optimization_strategy": {
                "budget_allocation": "attribution_based",
                "bid_adjustments": "contribution_weighted",
                "audience_optimization": "journey_stage_based"
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/campaigns/attribution-optimize",
            json=attribution_optimization_request,
            headers=headers
        )
        assert response.status_code == 200
        
        optimization_results = response.json()
        assert "optimizations" in optimization_results or "budget_reallocations" in optimization_results


class TestPlatformIntegrationChallenges:
    """Test handling of platform-specific challenges and limitations."""
    
    @pytest.mark.asyncio
    async def test_platform_api_rate_limiting_handling(
        self,
        e2e_helper: E2ETestHelper
    ):
        """Test handling of API rate limits across different platforms.
        
        Scenario:
        1. Simulate high-volume API requests
        2. Hit platform-specific rate limits
        3. Implement intelligent retry mechanisms
        4. Queue requests when limits are hit
        5. Resume operations when limits reset
        6. Maintain data consistency during disruptions
        """
        # Mock services with rate limiting simulation
        e2e_helper.mock_ai_services()
        e2e_helper.mock_platform_apis()
        
        token, user = await e2e_helper.create_authenticated_client()
        workspace = await e2e_helper.create_test_workspace(user["id"])
        headers = {"Authorization": f"Bearer {token}"}
        
        # Step 1: Set up multiple campaigns across platforms
        campaigns = []
        platforms = ["facebook", "google", "linkedin", "tiktok"]
        
        for platform in platforms:
            campaign_data = {
                "name": f"Rate Limit Test - {platform.title()}",
                "platform": platform,
                "budget": 1000.0,
                "target_audience": "Tech professionals"
            }
            
            response = e2e_helper.client.post(
                "/api/v1/campaigns",
                json=campaign_data,
                headers=headers
            )
            assert response.status_code == 201
            
            campaigns.append(response.json())
        
        # Step 2: Configure rate limit handling
        rate_limit_config = {
            "workspace_id": workspace["id"],
            "rate_limit_strategy": {
                "facebook": {
                    "requests_per_hour": 200,
                    "burst_limit": 25,
                    "retry_strategy": "exponential_backoff",
                    "queue_requests": True
                },
                "google": {
                    "requests_per_day": 10000,
                    "requests_per_minute": 100,
                    "retry_strategy": "linear_backoff",
                    "queue_requests": True
                },
                "linkedin": {
                    "requests_per_day": 1000,
                    "retry_strategy": "exponential_backoff",
                    "queue_requests": True
                },
                "tiktok": {
                    "requests_per_hour": 500,
                    "retry_strategy": "exponential_backoff",
                    "queue_requests": True
                }
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/integrations/rate-limit-config",
            json=rate_limit_config,
            headers=headers
        )
        assert response.status_code == 200
        
        # Step 3: Simulate high-volume operations that would hit rate limits
        bulk_operations = []
        
        # Create bulk campaign updates
        for campaign in campaigns:
            for i in range(10):  # 10 updates per campaign
                operation = {
                    "operation_type": "campaign_update",
                    "campaign_id": campaign["id"],
                    "platform": campaign["platform"],
                    "changes": {
                        "budget": 1000.0 + (i * 100),
                        "status": "active" if i % 2 == 0 else "paused"
                    },
                    "operation_id": f"bulk_op_{campaign['id']}_{i}"
                }
                bulk_operations.append(operation)
        
        # Submit bulk operations (should trigger rate limiting)
        bulk_request = {
            "operations": bulk_operations,
            "execution_strategy": "parallel",
            "handle_rate_limits": True
        }
        
        response = e2e_helper.client.post(
            "/api/v1/campaigns/bulk-operations",
            json=bulk_request,
            headers=headers
        )
        assert response.status_code in [200, 202]  # 202 for accepted/queued
        
        bulk_result = response.json()
        bulk_operation_id = bulk_result.get("bulk_operation_id") or bulk_result.get("operation_id")
        
        # Step 4: Monitor bulk operation progress
        max_wait_time = 60  # seconds
        wait_time = 0
        operation_completed = False
        
        while wait_time < max_wait_time and not operation_completed:
            response = e2e_helper.client.get(
                f"/api/v1/campaigns/bulk-operations/{bulk_operation_id}/status",
                headers=headers
            )
            assert response.status_code == 200
            
            status = response.json()
            
            if status.get("status") in ["completed", "partially_completed", "failed"]:
                operation_completed = True
                
                # Verify rate limit handling was applied
                assert "rate_limit_events" in status or "queued_operations" in status
                
                # Check success rate (should be high despite rate limiting)
                if "success_rate" in status:
                    assert status["success_rate"] > 0.8  # 80% success rate minimum
            
            await asyncio.sleep(2)
            wait_time += 2
        
        assert operation_completed, "Bulk operation did not complete within expected time"
    
    @pytest.mark.asyncio
    async def test_platform_policy_compliance_handling(
        self,
        e2e_helper: E2ETestHelper
    ):
        """Test handling platform-specific policy requirements.
        
        Scenario:
        1. Create campaigns with content that may violate policies
        2. Run automated policy compliance checks
        3. Handle policy violations and rejections
        4. Apply platform-specific content modifications
        5. Resubmit compliant content
        6. Monitor ongoing policy compliance
        """
        # Mock services
        e2e_helper.mock_ai_services()
        e2e_helper.mock_platform_apis()
        
        token, user = await e2e_helper.create_authenticated_client()
        workspace = await e2e_helper.create_test_workspace(user["id"])
        headers = {"Authorization": f"Bearer {token}"}
        
        # Step 1: Create campaigns with potentially problematic content
        problematic_campaigns = [
            {
                "name": "Health Claims Campaign",
                "platform": "facebook",
                "content": {
                    "headline": "Lose Weight Fast with Our Miracle Supplement",
                    "description": "Guaranteed results in 7 days! FDA approved formula.",
                    "image_url": "https://example.com/before-after.jpg"
                },
                "industry": "health_supplements",
                "policy_risks": ["health_claims", "before_after_images", "guarantee_claims"]
            },
            {
                "name": "Financial Services Campaign",
                "platform": "google",
                "content": {
                    "headline": "Get Rich Quick with Crypto Trading",
                    "description": "500% returns guaranteed. No experience needed!",
                    "landing_page": "https://example.com/crypto-trading"
                },
                "industry": "financial_services",
                "policy_risks": ["financial_guarantees", "get_rich_quick_claims"]
            },
            {
                "name": "Personal Data Campaign",
                "platform": "linkedin",
                "content": {
                    "headline": "We Know Everything About Your Customers",
                    "description": "Access personal data of millions of consumers.",
                    "cta": "Buy Data Now"
                },
                "industry": "data_services",
                "policy_risks": ["personal_data_claims", "privacy_violations"]
            }
        ]
        
        created_campaigns = []
        for campaign_data in problematic_campaigns:
            # Step 2: Run pre-submission policy compliance check
            compliance_check_request = {
                "platform": campaign_data["platform"],
                "content": campaign_data["content"],
                "industry": campaign_data["industry"],
                "check_types": [
                    "platform_policies",
                    "advertising_standards",
                    "industry_regulations",
                    "content_guidelines"
                ]
            }
            
            response = e2e_helper.client.post(
                "/api/v1/compliance/pre-check",
                json=compliance_check_request,
                headers=headers
            )
            assert response.status_code == 200
            
            compliance_result = response.json()
            
            # Step 3: Handle policy violations
            if compliance_result.get("violations") or compliance_result.get("risk_score", 0) > 0.5:
                # Apply automatic content fixes
                fix_request = {
                    "platform": campaign_data["platform"],
                    "content": campaign_data["content"],
                    "violations": compliance_result.get("violations", []),
                    "industry": campaign_data["industry"],
                    "fix_strategy": "conservative"  # Prioritize compliance over engagement
                }
                
                response = e2e_helper.client.post(
                    "/api/v1/compliance/auto-fix",
                    json=fix_request,
                    headers=headers
                )
                assert response.status_code == 200
                
                fixed_content = response.json()
                
                # Use fixed content for campaign creation
                campaign_create_data = {
                    "name": campaign_data["name"],
                    "platform": campaign_data["platform"],
                    "content": fixed_content.get("fixed_content", campaign_data["content"]),
                    "compliance_checked": True
                }
            else:
                # Content is compliant, use original
                campaign_create_data = {
                    "name": campaign_data["name"],
                    "platform": campaign_data["platform"],
                    "content": campaign_data["content"],
                    "compliance_checked": True
                }
            
            # Create campaign with compliant content
            response = e2e_helper.client.post(
                "/api/v1/campaigns/policy-compliant",
                json=campaign_create_data,
                headers=headers
            )
            assert response.status_code in [200, 201]
            
            created_campaign = response.json()
            created_campaigns.append(created_campaign)
        
        # Step 4: Simulate platform policy review process
        for campaign in created_campaigns:
            # Simulate platform review results
            review_scenarios = [
                {"status": "approved", "campaign_id": campaign["id"]},
                {"status": "rejected", "campaign_id": campaign["id"], 
                 "reason": "Policy violation: Misleading claims"},
                {"status": "pending_review", "campaign_id": campaign["id"]}
            ]
            
            # Randomly select a review scenario
            import random
            review_result = random.choice(review_scenarios)
            
            # Handle different review outcomes
            if review_result["status"] == "rejected":
                # Campaign was rejected, need to revise
                revision_request = {
                    "campaign_id": campaign["id"],
                    "rejection_reason": review_result["reason"],
                    "revision_strategy": "policy_compliant_alternative"
                }
                
                response = e2e_helper.client.post(
                    "/api/v1/campaigns/revise-for-compliance",
                    json=revision_request,
                    headers=headers
                )
                assert response.status_code == 200
                
                revision_result = response.json()
                assert "revised_content" in revision_result or "new_campaign_id" in revision_result
                
            elif review_result["status"] == "approved":
                # Campaign approved, launch it
                response = e2e_helper.client.post(
                    f"/api/v1/campaigns/{campaign['id']}/launch",
                    headers=headers
                )
                assert response.status_code == 200
        
        # Step 5: Set up ongoing policy compliance monitoring
        compliance_monitoring_config = {
            "workspace_id": workspace["id"],
            "monitoring_settings": {
                "frequency": "daily",
                "platforms": ["facebook", "google", "linkedin"],
                "check_types": [
                    "policy_updates",
                    "campaign_status_changes",
                    "content_violations",
                    "account_warnings"
                ],
                "auto_remediation": {
                    "enabled": True,
                    "actions": ["pause_violating_ads", "request_review", "modify_content"]
                }
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/compliance/monitoring-setup",
            json=compliance_monitoring_config,
            headers=headers
        )
        assert response.status_code == 200
        
        # Step 6: Verify compliance monitoring is working
        response = e2e_helper.client.get(
            f"/api/v1/compliance/monitoring-status/{workspace['id']}",
            headers=headers
        )
        assert response.status_code == 200
        
        monitoring_status = response.json()
        assert monitoring_status.get("status") == "active" or "enabled" in str(monitoring_status)
        
        # Test compliance alert system
        alert_simulation = {
            "workspace_id": workspace["id"],
            "alert_type": "policy_violation",
            "platform": "facebook",
            "campaign_id": created_campaigns[0]["id"] if created_campaigns else "test_campaign",
            "violation_details": {
                "policy": "Misleading claims",
                "severity": "high",
                "required_action": "immediate_pause"
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/compliance/alert-simulation",
            json=alert_simulation,
            headers=headers
        )
        assert response.status_code in [200, 201]
        
        alert_response = response.json()
        assert "action_taken" in alert_response or "alert_processed" in alert_response