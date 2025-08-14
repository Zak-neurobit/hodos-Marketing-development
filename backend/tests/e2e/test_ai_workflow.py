"""End-to-End AI Workflow Tests for HODOS Marketing.

Tests AI-powered content generation, optimization, and automation workflows.
"""

import asyncio
import json
import time
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from .e2e_helpers import E2ETestHelper
from .test_data_manager import test_data_manager


class TestAIContentGeneration:
    """Test AI-powered content generation workflows."""
    
    @pytest.mark.asyncio
    async def test_complete_ai_content_pipeline(
        self,
        e2e_helper: E2ETestHelper
    ):
        """Test complete AI content generation pipeline from brief to deployment.
        
        Scenario:
        1. Create content brief with business context
        2. Generate multiple content variations using AI
        3. A/B test content performance
        4. Optimize content based on performance
        5. Generate additional variations of winning content
        6. Deploy optimized content across platforms
        """
        # Mock AI services
        e2e_helper.mock_ai_services()
        e2e_helper.mock_platform_apis()
        
        token, user = await e2e_helper.create_authenticated_client()
        workspace = await e2e_helper.create_test_workspace(user["id"])
        headers = {"Authorization": f"Bearer {token}"}
        
        # Get business scenario
        business_data = test_data_manager.get_complete_business_scenario("saas")
        business = business_data["business"]
        
        # Step 1: Create comprehensive content brief
        content_brief = {
            "business_context": business,
            "campaign_objective": "lead_generation",
            "target_audience": {
                "primary": {
                    "demographics": "Business owners and IT decision makers, 30-50 years old",
                    "psychographics": "Efficiency-focused, technology-adopters, time-constrained",
                    "pain_points": ["Manual data entry", "System disconnection", "Data inconsistencies"],
                    "motivations": ["Productivity improvement", "Cost reduction", "Scalability"]
                },
                "secondary": {
                    "demographics": "Operations managers and team leads, 25-40 years old", 
                    "psychographics": "Process-oriented, solution-seekers, results-driven"
                }
            },
            "content_requirements": {
                "formats": ["ad_copy", "landing_page_copy", "email_sequence", "social_posts"],
                "tone": "professional_friendly",
                "key_messages": [
                    "Eliminate manual data entry",
                    "Connect all your business apps seamlessly", 
                    "Save 40% of your team's time",
                    "Enterprise-grade security and reliability"
                ],
                "call_to_actions": ["Start Free Trial", "Book Demo", "Learn More"],
                "content_pillars": ["efficiency", "reliability", "ease_of_use", "security"]
            },
            "platform_specifications": {
                "facebook": {
                    "character_limits": {"headline": 40, "description": 125},
                    "image_requirements": {"aspect_ratio": "1:1", "text_overlay": "minimal"}
                },
                "google": {
                    "character_limits": {"headline": 30, "description": 90},
                    "ad_extensions": ["sitelinks", "callouts", "structured_snippets"]
                },
                "linkedin": {
                    "character_limits": {"headline": 150, "description": 600},
                    "professional_tone": True,
                    "industry_specific": True
                }
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/ai/content/brief",
            json=content_brief,
            headers=headers
        )
        assert response.status_code == 200
        
        brief_result = response.json()
        content_brief_id = brief_result["brief_id"]
        
        # Step 2: Generate multiple content variations using different AI approaches
        generation_strategies = [
            {
                "strategy": "benefit_focused",
                "parameters": {
                    "focus": "primary_benefits",
                    "emotional_appeal": "aspiration",
                    "proof_points": ["time_savings", "user_testimonials"],
                    "variations_count": 3
                }
            },
            {
                "strategy": "problem_solution",
                "parameters": {
                    "focus": "pain_point_resolution", 
                    "emotional_appeal": "frustration_relief",
                    "proof_points": ["case_studies", "statistics"],
                    "variations_count": 3
                }
            },
            {
                "strategy": "social_proof",
                "parameters": {
                    "focus": "credibility_trust",
                    "emotional_appeal": "security",
                    "proof_points": ["customer_count", "industry_recognition"],
                    "variations_count": 3
                }
            }
        ]
        
        generated_content_sets = []
        for strategy in generation_strategies:
            generation_request = {
                "brief_id": content_brief_id,
                "generation_strategy": strategy,
                "output_formats": ["facebook_ad", "google_ad", "linkedin_ad", "landing_page"]
            }
            
            response = e2e_helper.client.post(
                "/api/v1/ai/content/generate",
                json=generation_request,
                headers=headers
            )
            assert response.status_code == 200
            
            content_set = response.json()
            generated_content_sets.append(content_set)
            
            # Verify content meets platform requirements
            assert "content_variations" in content_set
            for variation in content_set["content_variations"]:
                assert "facebook_ad" in variation
                assert "google_ad" in variation
                assert "linkedin_ad" in variation
                
                # Check character limits
                facebook_ad = variation["facebook_ad"]
                assert len(facebook_ad["headline"]) <= 40
                assert len(facebook_ad["description"]) <= 125
        
        assert len(generated_content_sets) == 3
        
        # Step 3: Create campaigns for A/B testing content variations
        test_campaigns = []
        for i, content_set in enumerate(generated_content_sets):
            for j, variation in enumerate(content_set["content_variations"]):
                campaign_data = {
                    "name": f"AI Content Test - Strategy {i+1} Variation {j+1}",
                    "platform": "facebook",
                    "content": variation["facebook_ad"],
                    "brief_id": content_brief_id,
                    "generation_strategy": generation_strategies[i]["strategy"],
                    "variation_id": f"s{i+1}_v{j+1}",
                    "budget": 100.0,  # Small test budget
                    "duration_days": 7
                }
                
                response = e2e_helper.client.post(
                    "/api/v1/campaigns/ai-content-test",
                    json=campaign_data,
                    headers=headers
                )
                assert response.status_code in [200, 201]
                
                campaign = response.json()
                test_campaigns.append(campaign)
        
        # Step 4: Launch A/B test campaigns
        for campaign in test_campaigns:
            response = e2e_helper.client.post(
                f"/api/v1/campaigns/{campaign['id']}/launch",
                headers=headers
            )
            assert response.status_code == 200
        
        # Step 5: Simulate performance data for different content strategies
        strategy_performance = {
            "benefit_focused": {"ctr": 3.5, "conversion_rate": 4.2, "cpc": 2.80},
            "problem_solution": {"ctr": 4.1, "conversion_rate": 5.8, "cpc": 2.65},
            "social_proof": {"ctr": 2.9, "conversion_rate": 3.6, "cpc": 3.10}
        }
        
        for campaign in test_campaigns:
            strategy = campaign.get("generation_strategy")
            if strategy in strategy_performance:
                perf = strategy_performance[strategy]
                
                performance_data = {
                    "campaign_id": campaign["id"],
                    "metrics": {
                        "impressions": 5000,
                        "clicks": int(5000 * (perf["ctr"] / 100)),
                        "conversions": int(5000 * (perf["ctr"] / 100) * (perf["conversion_rate"] / 100)),
                        "spend": int(5000 * (perf["ctr"] / 100) * perf["cpc"]),
                        "ctr": perf["ctr"],
                        "conversion_rate": perf["conversion_rate"],
                        "cpc": perf["cpc"]
                    },
                    "content_performance": {
                        "engagement_rate": perf["ctr"] * 1.2,
                        "quality_score": min(10, perf["conversion_rate"] * 1.5),
                        "relevance_score": min(10, perf["ctr"] * 2.0)
                    }
                }
                
                response = e2e_helper.client.post(
                    "/api/v1/analytics/ai-content-performance",
                    json=performance_data,
                    headers=headers
                )
                assert response.status_code in [200, 201]
        
        # Step 6: Analyze content performance and identify winning strategies
        analysis_request = {
            "brief_id": content_brief_id,
            "campaign_ids": [c["id"] for c in test_campaigns],
            "analysis_type": "comprehensive_content_analysis",
            "metrics": ["ctr", "conversion_rate", "cost_efficiency", "engagement_quality"],
            "statistical_significance": 0.95
        }
        
        response = e2e_helper.client.post(
            "/api/v1/ai/content/performance-analysis",
            json=analysis_request,
            headers=headers
        )
        assert response.status_code == 200
        
        analysis_results = response.json()
        assert "winning_strategy" in analysis_results
        assert "performance_insights" in analysis_results
        
        winning_strategy = analysis_results["winning_strategy"]
        
        # Step 7: Generate new variations based on winning content elements
        winning_content_optimization = {
            "brief_id": content_brief_id,
            "winning_strategy": winning_strategy,
            "optimization_focus": ["headline_optimization", "cta_optimization", "emotional_triggers"],
            "new_variations_count": 5,
            "improvement_target": 0.15  # 15% improvement target
        }
        
        response = e2e_helper.client.post(
            "/api/v1/ai/content/optimize-winners",
            json=winning_content_optimization,
            headers=headers
        )
        assert response.status_code == 200
        
        optimized_content = response.json()
        assert "optimized_variations" in optimized_content
        assert len(optimized_content["optimized_variations"]) == 5
        
        # Step 8: Deploy optimized content across multiple platforms
        for i, variation in enumerate(optimized_content["optimized_variations"]):
            deployment_request = {
                "content_variation": variation,
                "deployment_platforms": ["facebook", "google", "linkedin"],
                "campaign_name": f"Optimized AI Content - Variation {i+1}",
                "budget_allocation": {"facebook": 40, "google": 40, "linkedin": 20},
                "total_budget": 1000.0
            }
            
            response = e2e_helper.client.post(
                "/api/v1/campaigns/multi-platform-deploy",
                json=deployment_request,
                headers=headers
            )
            assert response.status_code in [200, 201]
            
            deployment_result = response.json()
            assert "deployed_campaigns" in deployment_result
            assert len(deployment_result["deployed_campaigns"]) == 3  # Three platforms
    
    @pytest.mark.asyncio
    async def test_ai_creative_asset_generation(
        self,
        e2e_helper: E2ETestHelper
    ):
        """Test AI-powered visual and video creative generation.
        
        Scenario:
        1. Generate images based on campaign brief
        2. Create video concepts and storyboards
        3. Generate animated graphics and GIFs
        4. Test creative variations for performance
        5. Optimize visual elements based on engagement
        6. Create platform-specific creative adaptations
        """
        # Mock AI services
        e2e_helper.mock_ai_services()
        e2e_helper.mock_platform_apis()
        
        token, user = await e2e_helper.create_authenticated_client()
        workspace = await e2e_helper.create_test_workspace(user["id"])
        headers = {"Authorization": f"Bearer {token}"}
        
        # Step 1: Create visual creative brief
        visual_brief = {
            "business_context": {
                "industry": "SaaS",
                "brand_personality": ["professional", "innovative", "trustworthy", "approachable"],
                "color_palette": ["#007bff", "#28a745", "#ffc107", "#6c757d"],
                "brand_elements": ["logo", "gradient_backgrounds", "clean_typography"]
            },
            "creative_requirements": {
                "asset_types": ["static_images", "animated_gifs", "video_ads", "carousel_images"],
                "dimensions": {
                    "facebook_feed": "1080x1080",
                    "facebook_story": "1080x1920", 
                    "google_display": "728x90",
                    "linkedin_sponsored": "1200x627"
                },
                "content_themes": ["productivity", "data_connection", "time_savings", "growth"],
                "visual_styles": ["modern_flat", "gradient_overlay", "photography_overlay", "illustration"]
            },
            "campaign_context": {
                "objective": "lead_generation",
                "target_audience": "Business professionals seeking productivity tools",
                "key_message": "Seamless data synchronization saves hours every week"
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/ai/creatives/brief",
            json=visual_brief,
            headers=headers
        )
        assert response.status_code == 200
        
        creative_brief_result = response.json()
        creative_brief_id = creative_brief_result["brief_id"]
        
        # Step 2: Generate various types of creative assets
        asset_generation_requests = [
            {
                "asset_type": "static_images",
                "style": "modern_flat",
                "concept": "Connected apps and data flow visualization",
                "variations": 4,
                "dimensions": ["1080x1080", "1200x627"]
            },
            {
                "asset_type": "animated_gifs", 
                "style": "gradient_overlay",
                "concept": "Data synchronization in progress animation",
                "variations": 3,
                "animation_duration": 3  # seconds
            },
            {
                "asset_type": "video_ads",
                "style": "photography_overlay",
                "concept": "Professional using multiple apps, then switching to unified solution",
                "variations": 2,
                "duration": 15  # seconds
            }
        ]
        
        generated_assets = []
        for request in asset_generation_requests:
            generation_data = {
                "brief_id": creative_brief_id,
                **request
            }
            
            response = e2e_helper.client.post(
                "/api/v1/ai/creatives/generate",
                json=generation_data,
                headers=headers
            )
            assert response.status_code == 200
            
            assets = response.json()
            generated_assets.append(assets)
            
            # Verify assets were generated
            assert "generated_assets" in assets
            assert len(assets["generated_assets"]) == request["variations"]
            
            for asset in assets["generated_assets"]:
                assert "asset_url" in asset or "asset_id" in asset
                assert asset["style"] == request["style"]
                assert asset["asset_type"] == request["asset_type"]
        
        # Step 3: Create carousel and multi-asset campaigns
        carousel_request = {
            "brief_id": creative_brief_id,
            "carousel_type": "product_showcase",
            "cards": [
                {
                    "headline": "Connect Your CRM",
                    "description": "Sync customer data automatically",
                    "visual_concept": "CRM interface connection"
                },
                {
                    "headline": "Link Your Analytics",
                    "description": "Keep metrics up to date",
                    "visual_concept": "Analytics dashboard sync"
                },
                {
                    "headline": "Integrate Email Tools",
                    "description": "Unified communication tracking",
                    "visual_concept": "Email platform integration"
                }
            ],
            "overall_theme": "App ecosystem connectivity"
        }
        
        response = e2e_helper.client.post(
            "/api/v1/ai/creatives/generate-carousel",
            json=carousel_request,
            headers=headers
        )
        assert response.status_code == 200
        
        carousel_assets = response.json()
        assert "carousel_cards" in carousel_assets
        assert len(carousel_assets["carousel_cards"]) == 3
        
        # Step 4: Test creative performance with A/B testing
        creative_test_campaigns = []
        
        for i, asset_group in enumerate(generated_assets):
            for j, asset in enumerate(asset_group["generated_assets"]):
                campaign_data = {
                    "name": f"Creative Test - {asset['asset_type']} {i+1}-{j+1}",
                    "platform": "facebook",
                    "creative_asset": asset,
                    "ad_copy": {
                        "headline": "Transform Your Data Management",
                        "description": "Stop losing time on manual data entry. Automate your workflow today."
                    },
                    "budget": 150.0,
                    "duration_days": 5
                }
                
                response = e2e_helper.client.post(
                    "/api/v1/campaigns/creative-test",
                    json=campaign_data,
                    headers=headers
                )
                assert response.status_code in [200, 201]
                
                campaign = response.json()
                creative_test_campaigns.append(campaign)
        
        # Launch creative test campaigns
        for campaign in creative_test_campaigns:
            response = e2e_helper.client.post(
                f"/api/v1/campaigns/{campaign['id']}/launch",
                headers=headers
            )
            assert response.status_code == 200
        
        # Step 5: Simulate creative performance data
        creative_performance_scenarios = {
            "static_images": {"engagement_rate": 3.2, "ctr": 2.8, "video_play_rate": 0},
            "animated_gifs": {"engagement_rate": 4.7, "ctr": 3.9, "video_play_rate": 0},
            "video_ads": {"engagement_rate": 6.1, "ctr": 4.5, "video_play_rate": 75}
        }
        
        for campaign in creative_test_campaigns:
            asset_type = campaign.get("creative_asset", {}).get("asset_type")
            if asset_type in creative_performance_scenarios:
                perf = creative_performance_scenarios[asset_type]
                
                creative_performance = {
                    "campaign_id": campaign["id"],
                    "creative_metrics": {
                        "impressions": 8000,
                        "engagements": int(8000 * (perf["engagement_rate"] / 100)),
                        "clicks": int(8000 * (perf["ctr"] / 100)),
                        "engagement_rate": perf["engagement_rate"],
                        "ctr": perf["ctr"],
                        "video_play_rate": perf["video_play_rate"]
                    },
                    "visual_analysis": {
                        "attention_hotspots": ["center", "top_third"],
                        "color_performance": {"primary_color": 8.5, "secondary_color": 7.2},
                        "text_readability": 9.1,
                        "brand_recall": 8.7
                    }
                }
                
                response = e2e_helper.client.post(
                    "/api/v1/analytics/creative-performance",
                    json=creative_performance,
                    headers=headers
                )
                assert response.status_code in [200, 201]
        
        # Step 6: Analyze creative performance and optimize winning elements
        creative_analysis_request = {
            "brief_id": creative_brief_id,
            "campaign_ids": [c["id"] for c in creative_test_campaigns],
            "analysis_dimensions": [
                "visual_elements",
                "color_performance", 
                "composition_effectiveness",
                "animation_impact",
                "brand_element_visibility"
            ]
        }
        
        response = e2e_helper.client.post(
            "/api/v1/ai/creatives/analyze-performance",
            json=creative_analysis_request,
            headers=headers
        )
        assert response.status_code == 200
        
        creative_analysis = response.json()
        assert "winning_elements" in creative_analysis
        assert "optimization_recommendations" in creative_analysis
        
        # Step 7: Generate optimized creatives based on performance insights
        optimization_request = {
            "brief_id": creative_brief_id,
            "winning_elements": creative_analysis["winning_elements"],
            "optimization_focus": ["color_optimization", "composition_improvement", "animation_enhancement"],
            "new_variations_count": 3,
            "platforms": ["facebook", "google", "linkedin"]
        }
        
        response = e2e_helper.client.post(
            "/api/v1/ai/creatives/generate-optimized",
            json=optimization_request,
            headers=headers
        )
        assert response.status_code == 200
        
        optimized_creatives = response.json()
        assert "optimized_creatives" in optimized_creatives
        assert len(optimized_creatives["optimized_creatives"]) >= 3
        
        # Verify platform-specific adaptations were created
        for creative in optimized_creatives["optimized_creatives"]:
            assert "platform_versions" in creative
            assert "facebook" in creative["platform_versions"]
            assert "google" in creative["platform_versions"]  
            assert "linkedin" in creative["platform_versions"]


class TestAIOptimizationWorkflows:
    """Test AI-powered campaign optimization workflows."""
    
    @pytest.mark.asyncio
    async def test_predictive_budget_optimization(
        self,
        e2e_helper: E2ETestHelper
    ):
        """Test AI-powered predictive budget optimization.
        
        Scenario:
        1. Set up campaigns with different budget allocations
        2. Collect performance data over time
        3. Train predictive models on historical data
        4. Generate budget optimization recommendations
        5. Apply AI-driven budget reallocations
        6. Monitor performance improvements
        """
        # Mock services
        e2e_helper.mock_ai_services()
        e2e_helper.mock_platform_apis()
        
        token, user = await e2e_helper.create_authenticated_client()
        workspace = await e2e_helper.create_test_workspace(user["id"])
        headers = {"Authorization": f"Bearer {token}"}
        
        # Step 1: Create multiple campaigns with different characteristics
        campaign_configs = [
            {
                "name": "High-Intent Keywords",
                "platform": "google",
                "type": "search",
                "initial_budget": 200.0,
                "target_audience": "high_intent_searchers",
                "expected_performance": "high_conversion_low_volume"
            },
            {
                "name": "Broad Awareness", 
                "platform": "facebook",
                "type": "awareness",
                "initial_budget": 150.0,
                "target_audience": "broad_interests",
                "expected_performance": "low_conversion_high_volume"
            },
            {
                "name": "Retargeting Campaign",
                "platform": "facebook",
                "type": "retargeting", 
                "initial_budget": 100.0,
                "target_audience": "website_visitors",
                "expected_performance": "medium_conversion_medium_volume"
            },
            {
                "name": "LinkedIn B2B",
                "platform": "linkedin",
                "type": "lead_generation",
                "initial_budget": 300.0,
                "target_audience": "b2b_decision_makers",
                "expected_performance": "high_conversion_low_volume"
            }
        ]
        
        created_campaigns = []
        for config in campaign_configs:
            campaign_data = {
                "name": config["name"],
                "platform": config["platform"],
                "campaign_type": config["type"],
                "daily_budget": config["initial_budget"],
                "target_audience": config["target_audience"],
                "optimization_goal": "conversions"
            }
            
            response = e2e_helper.client.post(
                "/api/v1/campaigns",
                json=campaign_data,
                headers=headers
            )
            assert response.status_code == 201
            
            campaign = response.json()
            campaign["config"] = config
            created_campaigns.append(campaign)
        
        # Launch all campaigns
        for campaign in created_campaigns:
            response = e2e_helper.client.post(
                f"/api/v1/campaigns/{campaign['id']}/launch",
                headers=headers
            )
            assert response.status_code == 200
        
        # Step 2: Simulate historical performance data (30 days)
        performance_patterns = {
            "high_conversion_low_volume": {
                "base_impressions": 2000, "base_clicks": 80, "base_conversions": 12,
                "daily_variance": 0.2, "weekly_trend": 0.05
            },
            "low_conversion_high_volume": {
                "base_impressions": 15000, "base_clicks": 300, "base_conversions": 8,
                "daily_variance": 0.3, "weekly_trend": -0.02
            },
            "medium_conversion_medium_volume": {
                "base_impressions": 8000, "base_clicks": 200, "base_conversions": 15,
                "daily_variance": 0.15, "weekly_trend": 0.03
            }
        }
        
        historical_data = []
        for day in range(30):
            date = (datetime.utcnow() - timedelta(days=30-day)).strftime("%Y-%m-%d")
            
            for campaign in created_campaigns:
                pattern_key = campaign["config"]["expected_performance"]
                pattern = performance_patterns[pattern_key]
                
                # Apply daily variance and weekly trends
                variance_factor = 1 + (random.random() - 0.5) * pattern["daily_variance"] * 2
                trend_factor = 1 + (day / 7) * pattern["weekly_trend"]
                
                daily_impressions = int(pattern["base_impressions"] * variance_factor * trend_factor)
                daily_clicks = int(pattern["base_clicks"] * variance_factor * trend_factor)
                daily_conversions = int(pattern["base_conversions"] * variance_factor * trend_factor)
                daily_spend = campaign["config"]["initial_budget"] * variance_factor
                
                performance_data = {
                    "campaign_id": campaign["id"],
                    "date": date,
                    "metrics": {
                        "impressions": daily_impressions,
                        "clicks": daily_clicks,
                        "conversions": daily_conversions,
                        "spend": round(daily_spend, 2),
                        "ctr": round((daily_clicks / daily_impressions) * 100, 2),
                        "conversion_rate": round((daily_conversions / daily_clicks) * 100, 2),
                        "cpc": round(daily_spend / daily_clicks, 2) if daily_clicks > 0 else 0,
                        "cpa": round(daily_spend / daily_conversions, 2) if daily_conversions > 0 else 0
                    }
                }
                
                historical_data.append(performance_data)
        
        # Submit historical data in batches
        batch_size = 10
        for i in range(0, len(historical_data), batch_size):
            batch = historical_data[i:i+batch_size]
            
            response = e2e_helper.client.post(
                "/api/v1/analytics/bulk-performance-data",
                json={"performance_data": batch},
                headers=headers
            )
            assert response.status_code in [200, 201]
        
        # Step 3: Train predictive models on historical data
        model_training_request = {
            "workspace_id": workspace["id"],
            "campaign_ids": [c["id"] for c in created_campaigns],
            "training_config": {
                "prediction_horizon_days": 7,
                "features": [
                    "historical_performance",
                    "seasonal_patterns",
                    "day_of_week_effects",
                    "campaign_characteristics",
                    "audience_behavior"
                ],
                "target_metrics": ["conversions", "conversion_rate", "cpa"],
                "model_type": "ensemble"
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/ai/models/train-predictive",
            json=model_training_request,
            headers=headers
        )
        assert response.status_code in [200, 202]  # 202 for async training
        
        training_result = response.json()
        model_id = training_result.get("model_id")
        
        if training_result.get("status") == "training":
            # Wait for model training to complete (simulate async process)
            max_wait = 30  # seconds
            wait_time = 0
            
            while wait_time < max_wait:
                response = e2e_helper.client.get(
                    f"/api/v1/ai/models/{model_id}/status",
                    headers=headers
                )
                
                if response.status_code == 200:
                    status = response.json()
                    if status.get("status") == "trained":
                        break
                
                await asyncio.sleep(2)
                wait_time += 2
        
        # Step 4: Generate budget optimization recommendations
        optimization_request = {
            "model_id": model_id,
            "campaign_ids": [c["id"] for c in created_campaigns],
            "optimization_objectives": {
                "primary": "maximize_conversions",
                "secondary": "minimize_cpa",
                "constraints": {
                    "total_budget_change": 0.2,  # ±20% of current total
                    "individual_campaign_change": 0.5,  # ±50% per campaign
                    "minimum_budget_per_campaign": 50.0
                }
            },
            "prediction_period": "next_7_days"
        }
        
        response = e2e_helper.client.post(
            "/api/v1/ai/budget-optimization/recommendations",
            json=optimization_request,
            headers=headers
        )
        assert response.status_code == 200
        
        recommendations = response.json()
        assert "budget_allocations" in recommendations
        assert "predicted_improvements" in recommendations
        
        # Verify recommendations are within constraints
        current_total = sum(c["config"]["initial_budget"] for c in created_campaigns)
        recommended_total = sum(alloc["recommended_budget"] for alloc in recommendations["budget_allocations"])
        
        budget_change_ratio = abs(recommended_total - current_total) / current_total
        assert budget_change_ratio <= 0.2  # Within 20% constraint
        
        # Step 5: Apply AI-driven budget reallocations
        for allocation in recommendations["budget_allocations"]:
            campaign_id = allocation["campaign_id"]
            new_budget = allocation["recommended_budget"]
            
            budget_update = {
                "campaign_id": campaign_id,
                "new_daily_budget": new_budget,
                "reason": "ai_optimization",
                "expected_improvement": allocation.get("predicted_improvement", {})
            }
            
            response = e2e_helper.client.put(
                f"/api/v1/campaigns/{campaign_id}/budget",
                json=budget_update,
                headers=headers
            )
            assert response.status_code == 200
        
        # Step 6: Monitor performance improvements after optimization
        post_optimization_monitoring = {
            "campaign_ids": [c["id"] for c in created_campaigns],
            "monitoring_period_days": 7,
            "comparison_baseline": "pre_optimization_7_days",
            "success_metrics": ["conversion_increase", "cpa_decrease", "roi_improvement"],
            "alert_thresholds": {
                "performance_degradation": -0.1,  # 10% decrease triggers alert
                "significant_improvement": 0.15   # 15% increase considered significant
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/campaigns/post-optimization-monitoring",
            json=post_optimization_monitoring,
            headers=headers
        )
        assert response.status_code == 200
        
        monitoring_setup = response.json()
        assert monitoring_setup.get("status") == "active" or "monitoring_id" in monitoring_setup
        
        # Simulate some post-optimization performance data
        import random
        
        for day in range(7):  # 7 days post-optimization
            date = (datetime.utcnow() + timedelta(days=day+1)).strftime("%Y-%m-%d")
            
            for campaign in created_campaigns:
                # Find the recommended budget for this campaign
                recommended_budget = None
                for alloc in recommendations["budget_allocations"]:
                    if alloc["campaign_id"] == campaign["id"]:
                        recommended_budget = alloc["recommended_budget"]
                        break
                
                if recommended_budget:
                    # Simulate improved performance based on budget optimization
                    budget_ratio = recommended_budget / campaign["config"]["initial_budget"]
                    improvement_factor = 1.0 + (budget_ratio - 1.0) * 0.3  # 30% of budget change translates to performance
                    
                    pattern_key = campaign["config"]["expected_performance"]
                    pattern = performance_patterns[pattern_key]
                    
                    # Apply improvement factor
                    daily_conversions = int(pattern["base_conversions"] * improvement_factor)
                    daily_clicks = int(pattern["base_clicks"] * improvement_factor * 0.8)  # Slightly less proportional
                    daily_impressions = int(pattern["base_impressions"] * improvement_factor * 0.6)
                    
                    post_opt_performance = {
                        "campaign_id": campaign["id"],
                        "date": date,
                        "metrics": {
                            "impressions": daily_impressions,
                            "clicks": daily_clicks,
                            "conversions": daily_conversions,
                            "spend": recommended_budget,
                            "cpa": round(recommended_budget / daily_conversions, 2) if daily_conversions > 0 else 0
                        },
                        "optimization_period": "post_ai_optimization"
                    }
                    
                    response = e2e_helper.client.post(
                        "/api/v1/analytics/campaign-performance",
                        json=post_opt_performance,
                        headers=headers
                    )
                    assert response.status_code in [200, 201]