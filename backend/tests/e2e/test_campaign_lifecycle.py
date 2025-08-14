"""End-to-End Campaign Lifecycle Tests for HODOS Marketing.

Tests complete campaign management workflows from creation to optimization.
"""

import asyncio
import time
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from .e2e_helpers import E2ETestHelper
from .test_data_manager import test_data_manager


class TestCampaignCreationToLaunch:
    """Test campaign creation and launch workflows."""
    
    @pytest.mark.asyncio
    async def test_complete_facebook_campaign_lifecycle(
        self,
        e2e_helper: E2ETestHelper
    ):
        """Test complete Facebook campaign from creation to optimization.
        
        Scenario:
        1. Create campaign with AI assistance
        2. Generate multiple ad creatives
        3. Set up audience targeting
        4. Configure budget and bidding
        5. Launch campaign
        6. Monitor performance
        7. Apply AI optimizations
        8. Scale successful elements
        """
        # Mock external services
        e2e_helper.mock_ai_services()
        e2e_helper.mock_platform_apis()
        
        # Set up authenticated user and workspace
        token, user = await e2e_helper.create_authenticated_client()
        workspace = await e2e_helper.create_test_workspace(user["id"])
        headers = {"Authorization": f"Bearer {token}"}
        
        # Step 1: AI-assisted campaign creation
        business_scenario = test_data_manager.get_complete_business_scenario("saas")
        campaign_template = business_scenario["campaigns"][0]
        
        ai_campaign_request = {
            "business_info": business_scenario["business"],
            "campaign_goal": "lead_generation",
            "budget": 2000.0,
            "duration_days": 30,
            "platform": "facebook",
            "target_audience": campaign_template["target_audience"]
        }
        
        response = e2e_helper.client.post(
            "/api/v1/ai/create-campaign",
            json=ai_campaign_request,
            headers=headers
        )
        assert response.status_code == 200
        
        campaign_data = response.json()
        campaign = campaign_data["campaign"]
        campaign_id = campaign["id"]
        
        assert campaign["platform"] == "facebook"
        assert campaign["status"] == "draft"
        
        # Step 2: Generate multiple ad creatives with A/B testing
        creative_requests = [
            {
                "campaign_id": campaign_id,
                "creative_type": "image_ad",
                "tone": "professional",
                "focus": "problem_solution",
                "variation_id": "A"
            },
            {
                "campaign_id": campaign_id,
                "creative_type": "image_ad", 
                "tone": "casual",
                "focus": "benefits",
                "variation_id": "B"
            },
            {
                "campaign_id": campaign_id,
                "creative_type": "video_ad",
                "tone": "professional",
                "focus": "testimonial",
                "variation_id": "C"
            }
        ]
        
        created_creatives = []
        for creative_request in creative_requests:
            response = e2e_helper.client.post(
                "/api/v1/ai/generate-creative",
                json=creative_request,
                headers=headers
            )
            assert response.status_code == 200
            
            creative = response.json()
            created_creatives.append(creative)
            
            # Verify creative contains required elements
            assert "headline" in creative or "title" in creative
            assert "description" in creative or "body" in creative
            assert "variation_id" in creative
        
        assert len(created_creatives) == 3
        
        # Step 3: Configure advanced audience targeting
        audience_config = {
            "campaign_id": campaign_id,
            "target_audiences": [
                {
                    "name": "Lookalike - Existing Customers",
                    "type": "lookalike",
                    "source": "customer_list",
                    "size": "1_percent",
                    "locations": ["US", "CA", "GB"]
                },
                {
                    "name": "Interest-Based Targeting",
                    "type": "interest_behavioral",
                    "interests": campaign_template["target_audience"]["interests"],
                    "behaviors": ["Business decision makers", "IT purchasing"],
                    "locations": campaign_template["target_audience"]["locations"]
                },
                {
                    "name": "Custom Audience - Website Visitors",
                    "type": "custom",
                    "source": "website_traffic",
                    "retention_days": 180,
                    "exclusions": ["existing_customers"]
                }
            ]
        }
        
        response = e2e_helper.client.post(
            "/api/v1/campaigns/audience-targeting",
            json=audience_config,
            headers=headers
        )
        assert response.status_code == 200
        
        # Step 4: Configure budget allocation and bidding strategy
        budget_config = {
            "campaign_id": campaign_id,
            "budget_type": "daily",
            "daily_budget": 66.67,  # $2000 / 30 days
            "bid_strategy": "lowest_cost",
            "optimization_goal": "conversions",
            "audience_budget_allocation": {
                "lookalike": 40,    # 40% to lookalike
                "interest_behavioral": 35,  # 35% to interests
                "custom": 25        # 25% to custom
            },
            "creative_budget_allocation": "automatic"  # Let AI optimize
        }
        
        response = e2e_helper.client.post(
            "/api/v1/campaigns/budget-config",
            json=budget_config,
            headers=headers
        )
        assert response.status_code == 200
        
        # Step 5: Set up conversion tracking
        conversion_config = {
            "campaign_id": campaign_id,
            "pixel_id": "fb_pixel_test_123",
            "conversion_events": [
                {
                    "event_name": "Lead",
                    "optimization_priority": "primary",
                    "value": 50.0
                },
                {
                    "event_name": "Sign-up",
                    "optimization_priority": "secondary",
                    "value": 25.0
                }
            ],
            "attribution_window": {
                "click": 7,
                "view": 1
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/conversion-tracking/setup",
            json=conversion_config,
            headers=headers
        )
        assert response.status_code == 200
        
        # Step 6: Launch campaign with pre-launch checks
        pre_launch_response = e2e_helper.client.get(
            f"/api/v1/campaigns/{campaign_id}/pre-launch-check",
            headers=headers
        )
        assert pre_launch_response.status_code == 200
        
        pre_launch_data = pre_launch_response.json()
        assert pre_launch_data.get("ready_to_launch", True)  # Mocked to be ready
        
        # Launch the campaign
        launch_response = e2e_helper.client.post(
            f"/api/v1/campaigns/{campaign_id}/launch",
            headers=headers
        )
        assert launch_response.status_code == 200
        
        launch_data = launch_response.json()
        assert launch_data.get("status") == "active" or "launched" in str(launch_data)
        
        # Step 7: Monitor initial performance
        await asyncio.sleep(2)  # Simulate time passing
        
        # Simulate initial performance data
        initial_performance = {
            "campaign_id": campaign_id,
            "metrics": {
                "impressions": 1500,
                "clicks": 45,
                "conversions": 3,
                "spend": 135.50,
                "cpc": 3.01,
                "ctr": 3.0,
                "conversion_rate": 6.67
            },
            "creative_performance": [
                {"variation_id": "A", "clicks": 18, "conversions": 2, "ctr": 3.2},
                {"variation_id": "B", "clicks": 15, "conversions": 1, "ctr": 2.8},
                {"variation_id": "C", "clicks": 12, "conversions": 0, "ctr": 2.9}
            ],
            "audience_performance": [
                {"audience": "lookalike", "clicks": 20, "conversions": 2, "cpc": 2.85},
                {"audience": "interest_behavioral", "clicks": 18, "conversions": 1, "cpc": 3.15},
                {"audience": "custom", "clicks": 7, "conversions": 0, "cpc": 3.45}
            ]
        }
        
        response = e2e_helper.client.post(
            "/api/v1/analytics/campaign-performance",
            json=initial_performance,
            headers=headers
        )
        assert response.status_code in [200, 201]
        
        # Get performance analytics
        analytics_response = e2e_helper.client.get(
            f"/api/v1/campaigns/{campaign_id}/analytics",
            headers=headers
        )
        assert analytics_response.status_code == 200
        
        analytics_data = analytics_response.json()
        assert "impressions" in analytics_data or "summary" in analytics_data
        
        # Step 8: Apply AI optimizations based on performance
        optimization_request = {
            "campaign_id": campaign_id,
            "optimization_type": "performance_based",
            "focus_areas": ["creative_optimization", "audience_reallocation", "bid_adjustment"],
            "performance_threshold": 48,  # Hours of data
            "confidence_level": 0.8
        }
        
        response = e2e_helper.client.post(
            "/api/v1/campaigns/ai-optimize",
            json=optimization_request,
            headers=headers
        )
        assert response.status_code == 200
        
        optimization_results = response.json()
        assert "recommendations" in optimization_results or "optimizations" in optimization_results
        
        # Verify optimization recommendations are actionable
        if "recommendations" in optimization_results:
            recommendations = optimization_results["recommendations"]
            expected_recommendation_types = ["budget_reallocation", "creative_adjustment", "audience_targeting"]
            
            for rec in recommendations:
                assert "type" in rec
                assert "description" in rec
                assert "impact_estimate" in rec
    
    @pytest.mark.asyncio
    async def test_google_ads_campaign_lifecycle(
        self,
        e2e_helper: E2ETestHelper
    ):
        """Test Google Ads campaign lifecycle with search and display components.
        
        Scenario:
        1. Create multi-component Google campaign
        2. Set up search ads with keyword research
        3. Create display remarketing campaign  
        4. Configure Smart Bidding
        5. Launch and monitor performance
        6. Apply automated optimizations
        """
        # Mock services
        e2e_helper.mock_ai_services()
        e2e_helper.mock_platform_apis()
        
        token, user = await e2e_helper.create_authenticated_client()
        workspace = await e2e_helper.create_test_workspace(user["id"])
        headers = {"Authorization": f"Bearer {token}"}
        
        # Step 1: Create Google Ads campaign structure
        business_data = test_data_manager.get_complete_business_scenario("saas")
        
        google_campaign_request = {
            "business_info": business_data["business"],
            "campaign_structure": {
                "campaign_type": "search_display_combo",
                "search_component": {
                    "campaign_name": "SaaS Lead Gen - Search",
                    "target_keywords": [
                        "cloud data sync software",
                        "business data integration",
                        "automated data synchronization"
                    ],
                    "match_types": ["exact", "phrase", "broad_modified"],
                    "landing_page": "https://example.com/cloud-sync-demo"
                },
                "display_component": {
                    "campaign_name": "SaaS Lead Gen - Display",
                    "targeting": "remarketing",
                    "ad_formats": ["responsive_display", "image"],
                    "placements": "automatic"
                }
            },
            "budget": 3000.0,
            "duration_days": 45
        }
        
        response = e2e_helper.client.post(
            "/api/v1/google-ads/create-campaign-structure",
            json=google_campaign_request,
            headers=headers
        )
        assert response.status_code == 200
        
        campaign_structure = response.json()
        search_campaign_id = campaign_structure["search_campaign"]["id"]
        display_campaign_id = campaign_structure["display_campaign"]["id"]
        
        # Step 2: AI-powered keyword expansion for search campaign
        keyword_expansion_request = {
            "campaign_id": search_campaign_id,
            "seed_keywords": google_campaign_request["campaign_structure"]["search_component"]["target_keywords"],
            "expansion_criteria": {
                "search_volume_min": 100,
                "competition_level": ["low", "medium"],
                "cost_per_click_max": 10.0,
                "relevance_score_min": 0.7
            },
            "negative_keywords": [
                "free", "cheap", "crack", "pirated"
            ]
        }
        
        response = e2e_helper.client.post(
            "/api/v1/google-ads/expand-keywords",
            json=keyword_expansion_request,
            headers=headers
        )
        assert response.status_code == 200
        
        keyword_data = response.json()
        assert "keywords" in keyword_data
        assert len(keyword_data["keywords"]) >= 3  # Should have at least seed keywords
        
        # Step 3: Create ad variations for search campaign
        search_ad_request = {
            "campaign_id": search_campaign_id,
            "ad_groups": [
                {
                    "name": "Data Sync Solutions",
                    "keywords": keyword_data["keywords"][:5],
                    "ads": [
                        {
                            "headlines": [
                                "Seamless Data Sync Software",
                                "Connect Your Business Apps",
                                "Automated Integration"
                            ],
                            "descriptions": [
                                "Sync data between all your business applications automatically. Free 14-day trial.",
                                "Stop manual data entry. Our AI-powered sync keeps everything connected in real-time."
                            ]
                        }
                    ]
                }
            ]
        }
        
        response = e2e_helper.client.post(
            "/api/v1/google-ads/create-ad-groups",
            json=search_ad_request,
            headers=headers
        )
        assert response.status_code == 200
        
        # Step 4: Set up remarketing for display campaign
        remarketing_setup = {
            "campaign_id": display_campaign_id,
            "audiences": [
                {
                    "name": "Website Visitors - 30 days",
                    "source": "website_visitors",
                    "retention_days": 30,
                    "rules": [{"url_contains": "/pricing"}, {"url_contains": "/features"}]
                },
                {
                    "name": "Trial Sign-ups - Non-converters",
                    "source": "custom_list",
                    "inclusion": "trial_signups",
                    "exclusion": "paid_customers"
                }
            ],
            "responsive_display_ads": [
                {
                    "headlines": ["Get Your Data Sync Right", "Connect All Your Apps"],
                    "descriptions": ["Try our powerful integration platform free for 14 days."],
                    "business_name": business_data["business"]["name"],
                    "images": ["https://example.com/display-ad-1.jpg"]
                }
            ]
        }
        
        response = e2e_helper.client.post(
            "/api/v1/google-ads/setup-remarketing",
            json=remarketing_setup,
            headers=headers
        )
        assert response.status_code == 200
        
        # Step 5: Configure Smart Bidding strategies
        bidding_strategies = [
            {
                "campaign_id": search_campaign_id,
                "bid_strategy": "target_cpa",
                "target_cpa": 75.0,
                "optimization_goal": "conversions"
            },
            {
                "campaign_id": display_campaign_id,
                "bid_strategy": "maximize_conversions", 
                "daily_budget": 66.67  # $3000 / 45 days
            }
        ]
        
        for strategy in bidding_strategies:
            response = e2e_helper.client.post(
                "/api/v1/google-ads/bidding-strategy",
                json=strategy,
                headers=headers
            )
            assert response.status_code == 200
        
        # Step 6: Launch both campaigns
        for campaign_id in [search_campaign_id, display_campaign_id]:
            response = e2e_helper.client.post(
                f"/api/v1/campaigns/{campaign_id}/launch",
                headers=headers
            )
            assert response.status_code == 200
        
        # Step 7: Simulate performance data and monitoring
        performance_data = [
            {
                "campaign_id": search_campaign_id,
                "campaign_type": "search",
                "metrics": {
                    "impressions": 12000,
                    "clicks": 480,
                    "conversions": 24,
                    "spend": 1800.0,
                    "avg_cpc": 3.75,
                    "ctr": 4.0,
                    "conversion_rate": 5.0,
                    "avg_position": 2.1
                },
                "keyword_performance": [
                    {"keyword": "cloud data sync software", "clicks": 120, "conversions": 8},
                    {"keyword": "business data integration", "clicks": 180, "conversions": 10},
                    {"keyword": "automated data synchronization", "clicks": 90, "conversions": 4}
                ]
            },
            {
                "campaign_id": display_campaign_id,
                "campaign_type": "display",
                "metrics": {
                    "impressions": 45000,
                    "clicks": 225,
                    "conversions": 9,
                    "spend": 900.0,
                    "avg_cpc": 4.0,
                    "ctr": 0.5,
                    "conversion_rate": 4.0
                },
                "audience_performance": [
                    {"audience": "website_visitors_30d", "clicks": 150, "conversions": 6},
                    {"audience": "trial_signups_non_converters", "clicks": 75, "conversions": 3}
                ]
            }
        ]
        
        for performance in performance_data:
            response = e2e_helper.client.post(
                "/api/v1/analytics/campaign-performance",
                json=performance,
                headers=headers
            )
            assert response.status_code in [200, 201]
        
        # Step 8: Apply AI-driven optimizations
        optimization_requests = [
            {
                "campaign_id": search_campaign_id,
                "optimization_type": "search_campaign",
                "focus_areas": ["keyword_bids", "ad_copy_testing", "negative_keywords"],
                "performance_period": "7_days"
            },
            {
                "campaign_id": display_campaign_id,
                "optimization_type": "display_campaign", 
                "focus_areas": ["audience_expansion", "creative_testing", "placement_optimization"],
                "performance_period": "7_days"
            }
        ]
        
        optimization_results = []
        for optimization in optimization_requests:
            response = e2e_helper.client.post(
                "/api/v1/campaigns/ai-optimize",
                json=optimization,
                headers=headers
            )
            assert response.status_code == 200
            
            result = response.json()
            optimization_results.append(result)
            
            # Verify optimization contains actionable recommendations
            assert "recommendations" in result or "optimizations" in result
        
        # Verify cross-campaign insights
        cross_campaign_analysis_request = {
            "campaign_ids": [search_campaign_id, display_campaign_id],
            "analysis_type": "funnel_attribution",
            "time_period": "last_30_days"
        }
        
        response = e2e_helper.client.post(
            "/api/v1/analytics/cross-campaign-analysis",
            json=cross_campaign_analysis_request,
            headers=headers
        )
        assert response.status_code == 200
        
        cross_campaign_data = response.json()
        assert "attribution_analysis" in cross_campaign_data or "funnel_data" in cross_campaign_data


class TestCampaignOptimizationWorkflows:
    """Test AI-powered campaign optimization workflows."""
    
    @pytest.mark.asyncio
    async def test_automated_ab_testing_optimization(
        self,
        e2e_helper: E2ETestHelper
    ):
        """Test automated A/B testing and optimization workflow.
        
        Scenario:
        1. Create campaign with multiple creative variations
        2. Set up automated A/B testing rules
        3. Launch campaign with initial budget allocation
        4. Monitor performance and statistical significance
        5. Automatically reallocate budget to winning variations
        6. Generate new variations based on winning elements
        """
        # Mock services
        e2e_helper.mock_ai_services()
        e2e_helper.mock_platform_apis()
        
        token, user = await e2e_helper.create_authenticated_client()
        workspace = await e2e_helper.create_test_workspace(user["id"])
        headers = {"Authorization": f"Bearer {token}"}
        
        # Step 1: Create campaign with multiple variations
        campaign_data = {
            "name": "A/B Testing Optimization Campaign",
            "platform": "facebook",
            "objective": "conversions",
            "budget": 1500.0,
            "duration_days": 21
        }
        
        response = e2e_helper.client.post(
            "/api/v1/campaigns",
            json=campaign_data,
            headers=headers
        )
        assert response.status_code == 201
        
        campaign = response.json()
        campaign_id = campaign["id"]
        
        # Step 2: Create multiple creative variations for testing
        creative_variations = [
            {
                "variation_name": "Benefit_Focus_Professional",
                "headline": "Increase Productivity by 40%",
                "description": "Our platform helps teams collaborate more effectively with advanced project management tools.",
                "cta": "Start Free Trial",
                "image_style": "professional",
                "color_scheme": "blue"
            },
            {
                "variation_name": "Problem_Solution_Casual", 
                "headline": "Tired of Chaotic Projects?",
                "description": "Transform your team's workflow with our intuitive project management solution.",
                "cta": "Get Organized Now",
                "image_style": "casual",
                "color_scheme": "green"
            },
            {
                "variation_name": "Social_Proof_Urgent",
                "headline": "Join 50,000+ Successful Teams",
                "description": "Don't miss out on the project management tool that's changing how teams work.",
                "cta": "Join Today",
                "image_style": "testimonial",
                "color_scheme": "orange"
            },
            {
                "variation_name": "Feature_Focus_Technical",
                "headline": "Advanced Analytics Dashboard",
                "description": "Track project progress with detailed analytics and automated reporting features.",
                "cta": "See Analytics",
                "image_style": "technical",
                "color_scheme": "purple"
            }
        ]
        
        created_variations = []
        for i, variation in enumerate(creative_variations):
            variation_data = {
                "campaign_id": campaign_id,
                "variation_id": f"var_{i+1}",
                **variation
            }
            
            response = e2e_helper.client.post(
                "/api/v1/campaigns/creative-variations",
                json=variation_data,
                headers=headers
            )
            assert response.status_code in [200, 201]
            
            created_variation = response.json()
            created_variations.append(created_variation)
        
        assert len(created_variations) == 4
        
        # Step 3: Set up A/B testing configuration
        ab_test_config = {
            "campaign_id": campaign_id,
            "test_configuration": {
                "test_type": "creative_elements",
                "statistical_significance_threshold": 0.95,
                "minimum_sample_size": 100,  # clicks per variation
                "test_duration_max": 14,  # days
                "budget_allocation": "equal_split",  # Start with equal budget
                "primary_metric": "conversion_rate",
                "secondary_metrics": ["ctr", "cpc", "cost_per_conversion"]
            },
            "winning_criteria": {
                "metric": "conversion_rate",
                "improvement_threshold": 0.15,  # 15% improvement required
                "confidence_level": 0.95
            },
            "automation_rules": {
                "auto_pause_poor_performers": True,
                "poor_performance_threshold": 0.5,  # 50% below average
                "auto_scale_winners": True,
                "scale_up_threshold": 1.2,  # 20% above average
                "budget_reallocation_frequency": "daily"
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/campaigns/ab-testing/configure",
            json=ab_test_config,
            headers=headers
        )
        assert response.status_code == 200
        
        # Step 4: Launch campaign with A/B testing
        response = e2e_helper.client.post(
            f"/api/v1/campaigns/{campaign_id}/launch",
            json={"enable_ab_testing": True},
            headers=headers
        )
        assert response.status_code == 200
        
        # Step 5: Simulate performance data over time
        test_days = 7  # Simulate first week of data
        daily_performance = []
        
        for day in range(test_days):
            day_performance = {
                "campaign_id": campaign_id,
                "date": (datetime.utcnow() - timedelta(days=test_days-day-1)).strftime("%Y-%m-%d"),
                "variation_performance": [
                    {
                        "variation_id": "var_1",
                        "impressions": 2000 + (day * 100),
                        "clicks": 80 + (day * 4),
                        "conversions": 4 + day,  # Steady performer
                        "spend": 240.0 + (day * 12)
                    },
                    {
                        "variation_id": "var_2", 
                        "impressions": 1800 + (day * 90),
                        "clicks": 72 + (day * 3),
                        "conversions": 2 + (day * 0.5),  # Poor performer
                        "spend": 216.0 + (day * 10)
                    },
                    {
                        "variation_id": "var_3",
                        "impressions": 2200 + (day * 120),
                        "clicks": 110 + (day * 6),
                        "conversions": 8 + (day * 1.5),  # Top performer
                        "spend": 330.0 + (day * 18)
                    },
                    {
                        "variation_id": "var_4",
                        "impressions": 1900 + (day * 80),
                        "clicks": 76 + (day * 3),
                        "conversions": 3 + (day * 0.8),  # Average performer
                        "spend": 228.0 + (day * 9)
                    }
                ]
            }
            daily_performance.append(day_performance)
            
            # Submit daily performance
            response = e2e_helper.client.post(
                "/api/v1/analytics/ab-testing/daily-performance",
                json=day_performance,
                headers=headers
            )
            assert response.status_code in [200, 201]
        
        # Step 6: Check A/B test analysis after sufficient data
        response = e2e_helper.client.get(
            f"/api/v1/campaigns/{campaign_id}/ab-testing/analysis",
            headers=headers
        )
        assert response.status_code == 200
        
        ab_analysis = response.json()
        assert "statistical_significance" in ab_analysis or "test_results" in ab_analysis
        
        # Step 7: Apply automated optimizations based on A/B test results
        optimization_request = {
            "campaign_id": campaign_id,
            "optimization_type": "ab_test_results",
            "actions": {
                "reallocate_budget": True,
                "pause_poor_performers": True,
                "scale_winners": True,
                "generate_new_variations": True
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/campaigns/ab-testing/optimize",
            json=optimization_request,
            headers=headers
        )
        assert response.status_code == 200
        
        optimization_results = response.json()
        
        # Verify optimization actions were taken
        if "actions_taken" in optimization_results:
            actions = optimization_results["actions_taken"]
            assert isinstance(actions, list)
        
        # Step 8: Generate new variations based on winning elements
        if ab_analysis.get("winner"):
            winner_id = ab_analysis["winner"]["variation_id"]
            
            new_variation_request = {
                "campaign_id": campaign_id,
                "base_variation_id": winner_id,
                "generation_type": "winning_elements_remix",
                "variations_count": 2,
                "test_elements": ["headline", "cta", "color_scheme"]
            }
            
            response = e2e_helper.client.post(
                "/api/v1/ai/generate-variations",
                json=new_variation_request,
                headers=headers
            )
            assert response.status_code == 200
            
            new_variations = response.json()
            assert "variations" in new_variations
            assert len(new_variations["variations"]) == 2
    
    @pytest.mark.asyncio
    async def test_seasonal_campaign_optimization(
        self,
        e2e_helper: E2ETestHelper
    ):
        """Test seasonal campaign optimization and budget scaling.
        
        Scenario:
        1. Create e-commerce campaigns for seasonal business
        2. Set up automated scaling rules for peak seasons
        3. Configure inventory-aware bidding
        4. Monitor performance during seasonal changes
        5. Apply dynamic budget allocation
        6. Handle out-of-stock scenarios
        """
        # Mock services
        e2e_helper.mock_ai_services()
        e2e_helper.mock_platform_apis()
        
        token, user = await e2e_helper.create_authenticated_client()
        workspace = await e2e_helper.create_test_workspace(user["id"])
        headers = {"Authorization": f"Bearer {token}"}
        
        # Get e-commerce scenario data
        business_data = test_data_manager.get_complete_business_scenario("ecommerce")
        
        # Step 1: Create seasonal campaign structure
        seasonal_campaigns = [
            {
                "name": "Holiday Season - Black Friday",
                "season": "q4_holiday",
                "products": ["winter_coats", "holiday_dresses", "gift_sets"],
                "peak_dates": ["2024-11-24", "2024-11-25", "2024-11-26"],
                "budget_multiplier": 3.0
            },
            {
                "name": "Spring Collection Launch",
                "season": "spring",
                "products": ["spring_dresses", "light_jackets", "accessories"],
                "peak_dates": ["2024-03-15", "2024-04-01", "2024-04-15"],
                "budget_multiplier": 1.5
            },
            {
                "name": "Summer Clearance",
                "season": "summer_clearance",
                "products": ["summer_tops", "shorts", "sandals"],
                "peak_dates": ["2024-07-15", "2024-08-01", "2024-08-15"],
                "budget_multiplier": 2.0
            }
        ]
        
        created_seasonal_campaigns = []
        for season_config in seasonal_campaigns:
            campaign_data = {
                "name": season_config["name"],
                "platform": "facebook",
                "objective": "conversions",
                "base_daily_budget": 200.0,
                "seasonal_config": season_config,
                "business_context": business_data["business"]
            }
            
            response = e2e_helper.client.post(
                "/api/v1/campaigns/seasonal",
                json=campaign_data,
                headers=headers
            )
            assert response.status_code in [200, 201]
            
            campaign = response.json()
            created_seasonal_campaigns.append(campaign)
        
        # Step 2: Set up inventory integration
        for campaign in created_seasonal_campaigns:
            inventory_config = {
                "campaign_id": campaign["id"],
                "inventory_source": "shopify",
                "product_feed_url": "https://example.com/products.xml",
                "inventory_rules": {
                    "pause_when_out_of_stock": True,
                    "low_stock_threshold": 10,
                    "reduce_bid_when_low_stock": True,
                    "bid_reduction_percentage": 30
                },
                "dynamic_pricing": {
                    "enabled": True,
                    "sale_price_multiplier": 0.8,
                    "clearance_multiplier": 0.6
                }
            }
            
            response = e2e_helper.client.post(
                "/api/v1/campaigns/inventory-integration",
                json=inventory_config,
                headers=headers
            )
            assert response.status_code == 200
        
        # Step 3: Configure seasonal scaling rules
        scaling_rules = {
            "campaigns": [c["id"] for c in created_seasonal_campaigns],
            "scaling_strategy": {
                "trigger_metrics": {
                    "roas_threshold": 3.0,
                    "conversion_rate_min": 2.0,
                    "inventory_availability_min": 0.8
                },
                "scaling_actions": {
                    "budget_increase_percentage": 50,
                    "bid_increase_percentage": 20,
                    "audience_expansion": True
                },
                "maximum_daily_budget": 2000.0,
                "scaling_frequency": "hourly"
            },
            "de_scaling_rules": {
                "roas_below_threshold": 2.0,
                "high_cpa_threshold": 100.0,
                "inventory_shortage": True
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/campaigns/seasonal-scaling",
            json=scaling_rules,
            headers=headers
        )
        assert response.status_code == 200
        
        # Step 4: Launch campaigns with seasonal optimization
        for campaign in created_seasonal_campaigns:
            response = e2e_helper.client.post(
                f"/api/v1/campaigns/{campaign['id']}/launch",
                json={"enable_seasonal_optimization": True},
                headers=headers
            )
            assert response.status_code == 200
        
        # Step 5: Simulate seasonal performance changes
        # Simulate Black Friday campaign performance
        holiday_campaign = created_seasonal_campaigns[0]
        
        # Pre-peak performance
        pre_peak_performance = {
            "campaign_id": holiday_campaign["id"],
            "date": "2024-11-20",
            "metrics": {
                "spend": 200.0,
                "conversions": 8,
                "revenue": 800.0,
                "roas": 4.0,
                "cpa": 25.0
            },
            "inventory_status": {
                "winter_coats": {"stock": 150, "status": "in_stock"},
                "holiday_dresses": {"stock": 85, "status": "in_stock"},
                "gift_sets": {"stock": 200, "status": "in_stock"}
            }
        }
        
        # Peak performance (Black Friday)
        peak_performance = {
            "campaign_id": holiday_campaign["id"],
            "date": "2024-11-24",
            "metrics": {
                "spend": 600.0,  # Scaled up 3x
                "conversions": 30,
                "revenue": 3600.0,
                "roas": 6.0,
                "cpa": 20.0
            },
            "inventory_status": {
                "winter_coats": {"stock": 45, "status": "low_stock"},
                "holiday_dresses": {"stock": 5, "status": "critical_stock"},
                "gift_sets": {"stock": 120, "status": "in_stock"}
            }
        }
        
        # Post-peak performance
        post_peak_performance = {
            "campaign_id": holiday_campaign["id"],
            "date": "2024-11-26",
            "metrics": {
                "spend": 150.0,  # Scaled down due to inventory
                "conversions": 5,
                "revenue": 600.0,
                "roas": 4.0,
                "cpa": 30.0
            },
            "inventory_status": {
                "winter_coats": {"stock": 20, "status": "critical_stock"},
                "holiday_dresses": {"stock": 0, "status": "out_of_stock"},
                "gift_sets": {"stock": 80, "status": "in_stock"}
            }
        }
        
        performance_scenarios = [pre_peak_performance, peak_performance, post_peak_performance]
        
        for performance in performance_scenarios:
            response = e2e_helper.client.post(
                "/api/v1/analytics/seasonal-performance",
                json=performance,
                headers=headers
            )
            assert response.status_code in [200, 201]
            
            # Check if automated scaling was triggered
            response = e2e_helper.client.get(
                f"/api/v1/campaigns/{holiday_campaign['id']}/scaling-events",
                params={"date": performance["date"]},
                headers=headers
            )
            assert response.status_code == 200
        
        # Step 6: Verify inventory-based optimizations
        inventory_optimization_request = {
            "campaign_id": holiday_campaign["id"],
            "optimization_type": "inventory_aware",
            "actions": {
                "pause_out_of_stock": True,
                "reduce_bids_low_stock": True,
                "shift_budget_to_available": True
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/campaigns/inventory-optimize",
            json=inventory_optimization_request,
            headers=headers
        )
        assert response.status_code == 200
        
        optimization_results = response.json()
        assert "inventory_adjustments" in optimization_results or "actions_taken" in optimization_results