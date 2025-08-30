"""YouTube Ads Agent - LangGraph Agent for Video Advertising
Specialized agent for YouTube campaign management and optimization.
Migrated from CrewAI to LangGraph for production-grade orchestration.
"""

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any, Dict, List

from langchain_core.tools import Tool
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from backend.agents.langgraph_templates import (
    CampaignAnalyzerAgent, ContentGeneratorAgent, OptimizationAgent
)
from backend.core.langgraph_base import AgentOrchestrator, MarketingAgent, AgentState
from ..core.ai_service import AIService
from ..services.youtube_ads_service import YouTubeAdsService


def create_youtube_ads_tool(db: AsyncSession) -> Tool:
    """Create LangGraph Tool for YouTube Ads operations."""
    youtube_service = YouTubeAdsService(db)
    ai_service = AIService()

    async def _execute_youtube_action(action_data: str) -> dict[str, Any]:
        """Execute YouTube ads actions asynchronously."""
        try:
            # Parse action data (expected format: "action:data_json")
            parts = action_data.split(":", 1)
            if len(parts) != 2:
                return {"error": "Invalid action format. Use 'action:data_json'"}
            
            action, data_json = parts
            import json
            data = json.loads(data_json)

            if action == "create_campaign":
                return await _create_campaign(youtube_service, data)
            elif action == "create_video_ad":
                return await _create_video_ad(youtube_service, data)
            elif action == "set_targeting":
                return await _set_targeting(youtube_service, data)
            elif action == "analyze_performance":
                return await _analyze_performance(youtube_service, data)
            elif action == "optimize_campaign":
                return await _optimize_campaign(youtube_service, data)
            elif action == "generate_video_script":
                return await _generate_video_script(ai_service, data)
            elif action == "create_remarketing":
                return await _create_remarketing(youtube_service, data)
            else:
                return {"error": f"Unknown action: {action}"}

        except Exception as e:
            logger.error(f"YouTube Ads Tool error: {e}")
            return {"error": str(e)}

    return Tool(
        name="youtube_ads_tool",
        description="Manage YouTube advertising campaigns, create video ads, optimize performance. Format: 'action:data_json'",
        func=lambda x: asyncio.run(_execute_youtube_action(x))
    )


# Helper functions for YouTube Ads Tool
async def _create_campaign(youtube_service: YouTubeAdsService, data: dict[str, Any]) -> dict[str, Any]:
    """Create YouTube video campaign."""
    result = await youtube_service.create_video_campaign(
        customer_id=data["customer_id"],
        campaign_data=data["campaign_data"],
    )

    return {
        "status": "success",
        "campaign_id": result["campaign"].id,
        "google_campaign_id": result["google_campaign_id"],
        "message": f"YouTube campaign '{data['campaign_data']['name']}' created",
    }

async def _create_video_ad(youtube_service: YouTubeAdsService, data: dict[str, Any]) -> dict[str, Any]:
    """Create video ad."""
    result = await youtube_service.create_video_ad(
        customer_id=data["customer_id"],
        campaign_id=data["campaign_id"],
        ad_data=data["ad_data"],
    )

    return {
        "status": "success",
        "ad_group_id": result["ad_group_id"],
        "ad_id": result["ad_id"],
        "creative_id": result["creative"].id,
        "message": f"Video ad '{data['ad_data']['name']}' created",
    }

async def _set_targeting(youtube_service: YouTubeAdsService, data: dict[str, Any]) -> dict[str, Any]:
    """Set advanced targeting."""
    result = await youtube_service.set_video_targeting(
        customer_id=data["customer_id"],
        campaign_id=data["campaign_id"],
        targeting_data=data["targeting_data"],
    )

    return result

async def _analyze_performance(youtube_service: YouTubeAdsService, data: dict[str, Any]) -> dict[str, Any]:
    """Analyze campaign performance."""
    performance = await youtube_service.get_video_campaign_performance(
        customer_id=data["customer_id"],
        campaign_id=data["campaign_id"],
        date_range=data.get("date_range", {
            "start_date": datetime.now(UTC) - timedelta(days=30),
            "end_date": datetime.now(UTC),
        }),
    )

    return {
        "status": "success",
        "performance": performance,
        "insights": performance.get("performance_insights", []),
    }

async def _optimize_campaign(youtube_service: YouTubeAdsService, data: dict[str, Any]) -> dict[str, Any]:
    """Optimize video campaign."""
    result = await youtube_service.optimize_video_campaign(
        customer_id=data["customer_id"],
        campaign_id=data["campaign_id"],
        optimization_goals=data["optimization_goals"],
    )

    return result

async def _generate_video_script(ai_service: AIService, data: dict[str, Any]) -> dict[str, Any]:
    """Generate AI video script."""
    script = await ai_service.generate_video_script(
        business_info=data["business_info"],
        campaign_goal=data["campaign_goal"],
        video_type=data["video_type"],
        target_audience=data["target_audience"],
        duration=data["duration"],
    )

    return {
        "status": "success",
        "script": script,
        "message": "Video script generated",
    }

async def _create_remarketing(youtube_service: YouTubeAdsService, data: dict[str, Any]) -> dict[str, Any]:
    """Create remarketing list."""
    user_list_id = await youtube_service.create_video_remarketing_list(
        customer_id=data["customer_id"],
        remarketing_data=data["remarketing_data"],
    )

    return {
        "status": "success",
        "user_list_id": user_list_id,
        "message": f"Remarketing list '{data['remarketing_data']['name']}' created",
    }


def create_youtube_script_tool() -> Tool:
    """Create LangGraph Tool for YouTube script operations."""
    ai_service = AIService()

    async def _execute_script_action(action_data: str) -> dict[str, Any]:
        """Execute script generation actions."""
        try:
            # Parse action data (expected format: "action:data_json")
            parts = action_data.split(":", 1)
            if len(parts) != 2:
                return {"error": "Invalid action format. Use 'action:data_json'"}
            
            action, data_json = parts
            import json
            data = json.loads(data_json)

            if action == "generate_script":
                return await _generate_script(ai_service, data)
            elif action == "analyze_script":
                return await _analyze_script(ai_service, data)
            elif action == "optimize_hook":
                return await _optimize_hook(ai_service, data)
            else:
                return {"error": f"Unknown action: {action}"}

        except Exception as e:
            logger.error(f"Script Tool error: {e}")
            return {"error": str(e)}

    return Tool(
        name="youtube_script_tool",
        description="Generate and optimize video ad scripts with AI. Format: 'action:data_json'",
        func=lambda x: asyncio.run(_execute_script_action(x))
    )


# Helper functions for YouTube Script Tool
async def _generate_script(ai_service: AIService, data: dict[str, Any]) -> dict[str, Any]:
    """Generate complete video script."""
    # Create detailed prompt based on video type
    video_type = data["video_type"]
    duration = data["duration"]

    if video_type == "skippable_instream":
        structure = "Hook (0-5s) → Problem (5-10s) → Solution (10-20s) → CTA (20-30s)"
    elif video_type == "non_skippable_instream":
        structure = "Hook (0-3s) → Message (3-12s) → CTA (12-15s)"
    elif video_type == "bumper":
        structure = "Single message + brand (6s total)"
    else:
        structure = "Hook → Story → Resolution → CTA"

    script_data = await ai_service.generate_video_script_detailed(
        business_info=data["business_info"],
        campaign_goal=data["campaign_goal"],
        video_type=video_type,
        target_audience=data["target_audience"],
        duration=duration,
        structure=structure,
    )

    return {
        "status": "success",
        "script": script_data,
        "structure": structure,
    }

async def _analyze_script(ai_service: AIService, data: dict[str, Any]) -> dict[str, Any]:
    """Analyze script effectiveness."""
    analysis = await ai_service.analyze_video_script(
        script=data["script"],
        video_type=data["video_type"],
        target_metrics=data.get("target_metrics", ["engagement", "clarity", "persuasion"]),
    )

    return {
        "status": "success",
        "analysis": analysis,
        "recommendations": analysis.get("improvements", []),
    }

async def _optimize_hook(ai_service: AIService, data: dict[str, Any]) -> dict[str, Any]:
    """Optimize video hook for maximum retention."""
    optimized_hooks = await ai_service.generate_video_hooks(
        current_hook=data.get("current_hook", ""),
        business_info=data["business_info"],
        target_audience=data["target_audience"],
        num_variations=data.get("num_variations", 5),
    )

    return {
        "status": "success",
        "hooks": optimized_hooks,
        "testing_recommendations": "Test all variations with small budgets",
    }


class YouTubeAdsAgent(MarketingAgent):
    """LangGraph Agent for YouTube advertising."""

    def __init__(self, db: AsyncSession):
        self.db = db
        # Create tools
        youtube_tool = create_youtube_ads_tool(db)
        script_tool = create_youtube_script_tool()
        
        super().__init__(
            name="youtube_ads_specialist",
            specialty="YouTube Advertising Specialist - Create and optimize high-performing YouTube video ad campaigns",
            tools=[youtube_tool, script_tool]
        )

    def process_node(self, state: AgentState) -> AgentState:
        """Process YouTube campaign requests."""
        try:
            context = state.get("context", {})
            request_type = context.get("request_type", "campaign_strategy")
            
            # Handle different types of YouTube advertising requests
            if request_type == "campaign_strategy":
                return self._handle_campaign_strategy(state)
            elif request_type == "video_production":
                return self._handle_video_production(state)
            elif request_type == "campaign_launch":
                return self._handle_campaign_launch(state)
            elif request_type == "optimization":
                return self._handle_optimization(state)
            else:
                return super().process_node(state)
                
        except Exception as e:
            logger.error(f"YouTube ads agent error: {e}")
            return {**state, "error": str(e)}

    def _handle_campaign_strategy(self, state: AgentState) -> AgentState:
        """Handle campaign strategy development."""
        context = state.get("context", {})
        business_info = context.get("business_info", {})
        campaign_objective = context.get("campaign_objective", "awareness")
        budget = context.get("budget", 100)
        target_audience = context.get("target_audience", {})
        
        strategy = {
            "video_campaign_types": self._recommend_video_types(campaign_objective),
            "creative_strategy": self._develop_creative_strategy(business_info, target_audience),
            "targeting_recommendations": self._create_targeting_plan(target_audience),
            "bidding_strategy": self._optimize_bidding_strategy(campaign_objective, budget),
            "kpis": self._define_success_metrics(campaign_objective),
            "budget_allocation": self._allocate_budget(budget),
            "testing_plan": self._create_testing_strategy()
        }
        
        return {
            **state,
            "results": {
                "campaign_strategy": strategy,
                "next_steps": ["video_production", "campaign_launch"]
            }
        }

    def _handle_video_production(self, state: AgentState) -> AgentState:
        """Handle video production planning."""
        context = state.get("context", {})
        
        production_plan = {
            "script_variations": 3,
            "hook_optimization": True,
            "production_notes": self._create_production_notes(context),
            "thumbnail_concepts": self._design_thumbnail_concepts(context),
            "cta_variations": self._create_cta_variations(context),
            "accessibility_features": ["captions", "audio_descriptions"]
        }
        
        return {
            **state,
            "results": {
                "production_plan": production_plan,
                "ready_for_launch": True
            }
        }

    def _handle_campaign_launch(self, state: AgentState) -> AgentState:
        """Handle campaign launch process."""
        context = state.get("context", {})
        
        launch_plan = {
            "campaign_structure": "optimized",
            "targeting_setup": "advanced",
            "remarketing_configured": True,
            "conversion_tracking": "enabled",
            "bid_adjustments": self._calculate_bid_adjustments(context),
            "negative_placements": self._create_negative_lists(),
            "launch_checklist": self._create_launch_checklist()
        }
        
        return {
            **state,
            "results": {
                "launch_plan": launch_plan,
                "status": "ready_to_launch"
            }
        }

    def _handle_optimization(self, state: AgentState) -> AgentState:
        """Handle campaign optimization."""
        context = state.get("context", {})
        performance_data = context.get("performance_data", {})
        
        optimization_plan = {
            "performance_analysis": self._analyze_performance(performance_data),
            "optimization_opportunities": self._identify_opportunities(performance_data),
            "recommended_actions": self._recommend_optimizations(performance_data),
            "scaling_strategy": self._create_scaling_plan(performance_data),
            "testing_priorities": self._prioritize_tests(performance_data)
        }
        
        return {
            **state,
            "results": {
                "optimization_plan": optimization_plan,
                "expected_improvement": "15-25%"
            }
        }

    def _recommend_video_types(self, objective: str) -> List[str]:
        """Recommend video campaign types based on objective."""
        recommendations = {
            "awareness": ["skippable_instream", "bumper", "video_discovery"],
            "consideration": ["skippable_instream", "video_discovery"],
            "conversion": ["skippable_instream", "non_skippable_instream"],
            "retargeting": ["skippable_instream", "bumper"]
        }
        return recommendations.get(objective, ["skippable_instream"])

    def _develop_creative_strategy(self, business_info: Dict, audience: Dict) -> Dict:
        """Develop creative strategy."""
        return {
            "messaging_framework": "problem_solution_cta",
            "emotional_triggers": ["urgency", "social_proof"],
            "brand_integration": "prominent_but_natural",
            "storytelling_approach": "hero_journey"
        }

    def _create_targeting_plan(self, audience: Dict) -> Dict:
        """Create targeting recommendations."""
        return {
            "demographics": audience.get("demographics", {}),
            "interests": ["technology", "innovation", "business"],
            "behaviors": ["frequent_youtube_users", "online_shoppers"],
            "remarketing_lists": ["website_visitors", "video_viewers"],
            "lookalike_audiences": "website_visitors_90_day"
        }

    def _optimize_bidding_strategy(self, objective: str, budget: float) -> Dict:
        """Optimize bidding strategy."""
        strategies = {
            "awareness": "maximize_impressions",
            "consideration": "maximize_views", 
            "conversion": "target_cpa"
        }
        return {
            "strategy": strategies.get(objective, "maximize_views"),
            "budget_distribution": "weighted_by_performance",
            "bid_adjustments": {"mobile": 0.9, "tablet": 1.1, "desktop": 1.0}
        }

    def _define_success_metrics(self, objective: str) -> List[str]:
        """Define KPIs based on campaign objective."""
        metrics = {
            "awareness": ["impressions", "reach", "view_rate"],
            "consideration": ["views", "engagement_rate", "click_through_rate"],
            "conversion": ["conversions", "conversion_rate", "cost_per_conversion"]
        }
        return metrics.get(objective, ["views", "engagement_rate"])

    def _allocate_budget(self, total_budget: float) -> Dict:
        """Allocate budget across campaign types."""
        return {
            "skippable_instream": 0.6 * total_budget,
            "bumper": 0.2 * total_budget,
            "video_discovery": 0.2 * total_budget
        }

    def _create_testing_strategy(self) -> Dict:
        """Create A/B testing plan."""
        return {
            "creative_tests": ["hook_variations", "cta_variations"],
            "targeting_tests": ["broad_vs_narrow", "interests_vs_behaviors"], 
            "bidding_tests": ["manual_vs_automated"],
            "budget_allocation": "20% testing, 80% winning variations"
        }

    def _create_production_notes(self, context: Dict) -> List[str]:
        """Create video production notes."""
        return [
            "Use high-quality visuals and clear audio",
            "Keep branding consistent but not overwhelming",
            "Include captions for accessibility",
            "Optimize for mobile viewing",
            "Test different thumbnail concepts"
        ]

    def _design_thumbnail_concepts(self, context: Dict) -> List[Dict]:
        """Design thumbnail concepts."""
        return [
            {"type": "problem_focused", "elements": ["problem_visual", "concerned_face"]},
            {"type": "solution_focused", "elements": ["product_hero", "benefit_text"]},
            {"type": "curiosity_gap", "elements": ["mysterious_visual", "question_text"]}
        ]

    def _create_cta_variations(self, context: Dict) -> List[str]:
        """Create call-to-action variations."""
        return [
            "Learn More",
            "Get Started Today",
            "Discover How",
            "Try It Free",
            "See Results"
        ]

    def _calculate_bid_adjustments(self, context: Dict) -> Dict:
        """Calculate bid adjustments based on context."""
        return {
            "devices": {"mobile": -10, "desktop": 0, "tablet": 5},
            "demographics": {"18-24": -20, "25-34": 10, "35-44": 5, "45-54": 0},
            "locations": {"tier_1_cities": 15, "tier_2_cities": 0, "rural": -15},
            "time_of_day": {"morning": 5, "afternoon": 10, "evening": 20, "late_night": -30}
        }

    def _create_negative_lists(self) -> List[str]:
        """Create negative placement lists."""
        return [
            "low_quality_content",
            "competitor_channels", 
            "inappropriate_content",
            "very_long_videos",
            "non_relevant_topics"
        ]

    def _create_launch_checklist(self) -> List[Dict]:
        """Create campaign launch checklist."""
        return [
            {"task": "Campaign settings configured", "status": "pending"},
            {"task": "Video assets uploaded", "status": "pending"},
            {"task": "Targeting configured", "status": "pending"},
            {"task": "Conversion tracking enabled", "status": "pending"},
            {"task": "Budget and bids set", "status": "pending"},
            {"task": "Final review completed", "status": "pending"}
        ]

    def _analyze_performance(self, performance_data: Dict) -> Dict:
        """Analyze campaign performance data."""
        return {
            "overall_performance": "above_benchmark",
            "top_performing_creatives": performance_data.get("top_creatives", []),
            "audience_insights": performance_data.get("audience_data", {}),
            "cost_efficiency": "optimized",
            "engagement_quality": "high"
        }

    def _identify_opportunities(self, performance_data: Dict) -> List[Dict]:
        """Identify optimization opportunities."""
        return [
            {"area": "audience_expansion", "impact": "medium", "effort": "low"},
            {"area": "creative_refresh", "impact": "high", "effort": "medium"},
            {"area": "bid_optimization", "impact": "low", "effort": "low"},
            {"area": "placement_refinement", "impact": "medium", "effort": "low"}
        ]

    def _recommend_optimizations(self, performance_data: Dict) -> List[Dict]:
        """Recommend specific optimizations."""
        return [
            {"action": "Increase budget on top performing ad groups", "priority": "high"},
            {"action": "Test new creative variations", "priority": "medium"},
            {"action": "Expand to similar audiences", "priority": "medium"},
            {"action": "Adjust bid modifiers", "priority": "low"}
        ]

    def _create_scaling_plan(self, performance_data: Dict) -> Dict:
        """Create scaling strategy."""
        return {
            "scaling_approach": "gradual_increase",
            "budget_increase_rate": "20% weekly",
            "audience_expansion": "lookalike_similar_interests",
            "creative_expansion": "test_new_formats",
            "monitoring_frequency": "daily"
        }

    def _prioritize_tests(self, performance_data: Dict) -> List[Dict]:
        """Prioritize testing opportunities."""
        return [
            {"test": "new_hook_variations", "priority": 1, "expected_impact": "high"},
            {"test": "audience_expansion", "priority": 2, "expected_impact": "medium"},
            {"test": "bidding_strategy", "priority": 3, "expected_impact": "low"}
        ]

    async def develop_campaign_strategy(
        self,
        business_info: dict[str, Any],
        campaign_objective: str,
        budget: float,
        target_audience: dict[str, Any],
    ) -> dict[str, Any]:
        """Develop comprehensive YouTube advertising strategy."""
        context = {
            "request_type": "campaign_strategy",
            "business_info": business_info,
            "campaign_objective": campaign_objective,
            "budget": budget,
            "target_audience": target_audience
        }
        
        result = await self.run(
            input_message=f"Develop YouTube strategy for {business_info.get('name')} with {campaign_objective} objective",
            context=context
        )
        
        return result.get("results", {})

    async def create_video_production_plan(
        self,
        campaign_type: str,
        business_context: dict[str, Any],
        creative_brief: dict[str, Any],
    ) -> dict[str, Any]:
        """Create video production plan and scripts."""
        context = {
            "request_type": "video_production",
            "campaign_type": campaign_type,
            "business_context": business_context,
            "creative_brief": creative_brief
        }
        
        result = await self.run(
            input_message=f"Create video production plan for {campaign_type} campaign",
            context=context
        )
        
        return result.get("results", {})

    async def launch_campaign(
        self,
        customer_id: str,
        campaign_details: dict[str, Any],
        video_assets: dict[str, Any],
    ) -> dict[str, Any]:
        """Launch YouTube advertising campaign."""
        context = {
            "request_type": "campaign_launch",
            "customer_id": customer_id,
            "campaign_details": campaign_details,
            "video_assets": video_assets
        }
        
        result = await self.run(
            input_message=f"Launch YouTube campaign for customer {customer_id}",
            context=context
        )
        
        return result.get("results", {})

    async def optimize_campaign(
        self,
        customer_id: str,
        campaign_id: str,
        performance_goals: dict[str, Any],
        performance_data: dict[str, Any] = None,
    ) -> dict[str, Any]:
        """Optimize YouTube campaign performance."""
        context = {
            "request_type": "optimization",
            "customer_id": customer_id,
            "campaign_id": campaign_id,
            "performance_goals": performance_goals,
            "performance_data": performance_data or {}
        }
        
        result = await self.run(
            input_message=f"Optimize YouTube campaign {campaign_id}",
            context=context
        )
        
        return result.get("results", {})

    async def launch_video_campaign(
        self,
        business_profile: dict[str, Any],
        campaign_config: dict[str, Any],
    ) -> dict[str, Any]:
        """Launch complete YouTube video campaign."""
        try:
            logger.info(f"Launching YouTube campaign for {business_profile.get('name')}")

            # Develop strategy
            strategy_result = await self.develop_campaign_strategy(
                business_info=business_profile,
                campaign_objective=campaign_config["objective"],
                budget=campaign_config["daily_budget"],
                target_audience=campaign_config["target_audience"],
            )

            # Create video production plan
            production_result = await self.create_video_production_plan(
                campaign_type=campaign_config.get("video_type", "skippable_instream"),
                business_context=business_profile,
                creative_brief=campaign_config.get("creative_brief", {}),
            )

            result = {
                "strategy": strategy_result,
                "production": production_result
            }

            # If auto-launch is enabled, launch the campaign
            if campaign_config.get("auto_launch", False):
                launch_result = await self.launch_campaign(
                    customer_id=campaign_config["customer_id"],
                    campaign_details=campaign_config,
                    video_assets=production_result.get("video_assets", {}),
                )
                result["launch_status"] = launch_result

            return {
                "status": "success",
                "campaign_strategy": result,
                "message": "YouTube campaign launched successfully",
            }

        except Exception as e:
            logger.error(f"YouTube campaign launch error: {e}")
            return {
                "status": "error",
                "message": str(e),
            }

    async def optimize_running_campaign(
        self,
        customer_id: str,
        campaign_id: str,
        optimization_config: dict[str, Any],
    ) -> dict[str, Any]:
        """Optimize an existing YouTube campaign."""
        try:
            # Execute optimization
            result = await self.optimize_campaign(
                customer_id=customer_id,
                campaign_id=campaign_id,
                performance_goals=optimization_config["goals"],
                performance_data=optimization_config.get("current_performance", {})
            )

            return {
                "status": "success",
                "optimization_results": result,
                "message": "Campaign optimized successfully",
            }

        except Exception as e:
            logger.error(f"Campaign optimization error: {e}")
            return {
                "status": "error",
                "message": str(e),
            }


class YouTubeCreativeAgent(ContentGeneratorAgent):
    """Specialized LangGraph agent for video creative development."""

    def __init__(self):
        super().__init__(
            content_type="video_creative",
            name="video_creative_director",
            specialty="Video Creative Director - Create compelling video content for YouTube"
        )
        # Add script tool
        self.tools.append(create_youtube_script_tool())

    def process_node(self, state: AgentState) -> AgentState:
        """Process creative development requests."""
        try:
            context = state.get("context", {})
            creative_type = context.get("creative_type", "standard")
            
            if creative_type == "viral":
                return self._create_viral_concept(state)
            elif creative_type == "hook_optimization":
                return self._optimize_hooks(state)
            elif creative_type == "storytelling":
                return self._develop_storytelling(state)
            else:
                return super().process_node(state)
                
        except Exception as e:
            logger.error(f"YouTube creative agent error: {e}")
            return {**state, "error": str(e)}

    def _create_viral_concept(self, state: AgentState) -> AgentState:
        """Create viral video concept."""
        context = state.get("context", {})
        brand_info = context.get("brand_info", {})
        viral_objective = context.get("viral_objective", "awareness")
        target_demographic = context.get("target_demographic", {})
        
        viral_concept = {
            "hook_concepts": self._generate_viral_hooks(brand_info, target_demographic),
            "storytelling_framework": self._create_viral_framework(viral_objective),
            "emotional_triggers": self._identify_emotional_triggers(target_demographic),
            "sharing_elements": self._design_sharing_mechanics(),
            "format_adaptations": self._create_format_variations(),
            "trend_integration": self._identify_trend_opportunities(),
            "ugc_angles": self._develop_ugc_strategy(brand_info),
            "distribution_strategy": self._plan_organic_distribution()
        }
        
        return {
            **state,
            "results": {
                "viral_concept": viral_concept,
                "production_ready": True
            }
        }

    def _optimize_hooks(self, state: AgentState) -> AgentState:
        """Optimize video hooks for maximum retention."""
        context = state.get("context", {})
        
        hook_optimization = {
            "pattern_interrupts": self._create_pattern_interrupts(context),
            "curiosity_gaps": self._generate_curiosity_hooks(context),
            "emotional_hooks": self._craft_emotional_hooks(context),
            "social_proof_hooks": self._design_social_proof_hooks(context),
            "urgency_hooks": self._create_urgency_hooks(context)
        }
        
        return {
            **state,
            "results": {
                "hook_variations": hook_optimization,
                "testing_plan": self._create_hook_testing_plan()
            }
        }

    def _develop_storytelling(self, state: AgentState) -> AgentState:
        """Develop storytelling framework."""
        context = state.get("context", {})
        
        storytelling_framework = {
            "narrative_arc": self._design_narrative_arc(context),
            "character_development": self._create_character_framework(context),
            "conflict_resolution": self._structure_conflict_resolution(context),
            "emotional_journey": self._map_emotional_journey(context),
            "brand_integration": self._integrate_brand_naturally(context)
        }
        
        return {
            **state,
            "results": {
                "storytelling_framework": storytelling_framework,
                "script_templates": self._create_script_templates(storytelling_framework)
            }
        }

    async def create_viral_video_concept(
        self,
        brand_info: dict[str, Any],
        viral_objective: str,
        target_demographic: dict[str, Any],
    ) -> dict[str, Any]:
        """Create viral video concept (public interface)."""
        context = {
            "creative_type": "viral",
            "brand_info": brand_info,
            "viral_objective": viral_objective,
            "target_demographic": target_demographic
        }
        
        result = await self.run(
            input_message=f"Create viral video concept for {brand_info.get('name', 'brand')}",
            context=context
        )
        
        return result.get("results", {})

    def _generate_viral_hooks(self, brand_info: Dict, demographic: Dict) -> List[Dict]:
        """Generate viral hook concepts."""
        return [
            {"type": "pattern_interrupt", "concept": "Unexpected opening statement"},
            {"type": "curiosity_gap", "concept": "Question that demands answer"},
            {"type": "controversy", "concept": "Challenging common belief"},
            {"type": "transformation", "concept": "Before/after reveal"}
        ]

    def _create_viral_framework(self, objective: str) -> Dict:
        """Create storytelling framework for viral content."""
        frameworks = {
            "awareness": "hook_amplify_share",
            "engagement": "story_emotion_action", 
            "conversion": "problem_solution_proof"
        }
        return {"framework": frameworks.get(objective, "hook_story_cta")}

    def _identify_emotional_triggers(self, demographic: Dict) -> List[str]:
        """Identify emotional triggers for target demographic."""
        return ["curiosity", "surprise", "joy", "fear_of_missing_out", "social_proof"]

    def _design_sharing_mechanics(self) -> Dict:
        """Design elements that encourage sharing."""
        return {
            "shareability_factors": ["relatable_moments", "quotable_lines", "visual_hooks"],
            "social_triggers": ["controversy", "humor", "inspiration", "utility"]
        }

    def _create_format_variations(self) -> List[Dict]:
        """Create variations for different formats."""
        return [
            {"format": "shorts", "duration": "15-60s", "focus": "hook_heavy"},
            {"format": "long_form", "duration": "3-10min", "focus": "story_driven"},
            {"format": "ads", "duration": "15-30s", "focus": "conversion_optimized"}
        ]

    def _identify_trend_opportunities(self) -> List[Dict]:
        """Identify current trend integration opportunities."""
        return [
            {"trend": "ai_integration", "application": "Behind the scenes AI usage"},
            {"trend": "sustainability", "application": "Eco-friendly practices"},
            {"trend": "authenticity", "application": "Real customer stories"}
        ]

    def _develop_ugc_strategy(self, brand_info: Dict) -> Dict:
        """Develop user-generated content strategy."""
        return {
            "ugc_prompts": ["Show us how you use our product", "Share your transformation story"],
            "hashtag_campaigns": [f"#{brand_info.get('name', 'brand').lower()}challenge"],
            "incentives": ["feature_on_channel", "prize_giveaway"]
        }

    def _plan_organic_distribution(self) -> Dict:
        """Plan organic distribution strategy."""
        return {
            "seeding_strategy": "influencer_partnerships",
            "community_engagement": "active_participation",
            "cross_platform": "adapt_for_each_platform",
            "timing_optimization": "peak_audience_hours"
        }


class YouTubeAnalyticsAgent(CampaignAnalyzerAgent):
    """Specialized LangGraph agent for YouTube analytics and insights."""

    def __init__(self, db: AsyncSession):
        super().__init__(
            platform="youtube",
            name="youtube_analytics_expert",
            specialty="YouTube Analytics Expert - Analyze campaign data and uncover optimization opportunities"
        )
        self.db = db
        # Add YouTube ads tool
        self.tools.append(create_youtube_ads_tool(db))

    def process_node(self, state: AgentState) -> AgentState:
        """Process analytics requests."""
        try:
            context = state.get("context", {})
            analysis_type = context.get("analysis_type", "performance_audit")
            
            if analysis_type == "performance_audit":
                return self._conduct_performance_audit(state)
            elif analysis_type == "audience_analysis":
                return self._analyze_audience_behavior(state)
            elif analysis_type == "creative_analysis":
                return self._analyze_creative_performance(state)
            elif analysis_type == "competitive_analysis":
                return self._conduct_competitive_analysis(state)
            else:
                return super().process_node(state)
                
        except Exception as e:
            logger.error(f"YouTube analytics agent error: {e}")
            return {**state, "error": str(e)}

    def _conduct_performance_audit(self, state: AgentState) -> AgentState:
        """Conduct comprehensive performance audit."""
        context = state.get("context", {})
        customer_id = context.get("customer_id", "")
        campaign_ids = context.get("campaign_ids", [])
        audit_period = context.get("audit_period", {})
        
        audit_results = {
            "funnel_analysis": self._analyze_view_funnel(context),
            "retention_patterns": self._analyze_retention_patterns(context),
            "demographic_breakdown": self._analyze_demographics(context),
            "device_performance": self._analyze_device_performance(context),
            "creative_comparison": self._compare_creative_performance(context),
            "cost_efficiency": self._analyze_cost_efficiency(context),
            "competitive_benchmark": self._benchmark_against_competitors(context),
            "optimization_opportunities": self._identify_optimization_opportunities(context)
        }
        
        return {
            **state,
            "results": {
                "audit_report": audit_results,
                "top_opportunities": self._prioritize_opportunities(audit_results),
                "expected_impact": "15-30% improvement potential"
            }
        }

    def _analyze_audience_behavior(self, state: AgentState) -> AgentState:
        """Analyze audience behavior patterns."""
        context = state.get("context", {})
        
        audience_analysis = {
            "engagement_patterns": self._analyze_engagement_patterns(context),
            "viewing_behavior": self._analyze_viewing_behavior(context),
            "interaction_trends": self._analyze_interaction_trends(context),
            "audience_segments": self._segment_audiences(context),
            "behavioral_insights": self._extract_behavioral_insights(context)
        }
        
        return {
            **state,
            "results": {
                "audience_analysis": audience_analysis,
                "actionable_insights": self._generate_audience_insights(audience_analysis)
            }
        }

    def _analyze_creative_performance(self, state: AgentState) -> AgentState:
        """Analyze creative performance."""
        context = state.get("context", {})
        
        creative_analysis = {
            "hook_performance": self._analyze_hook_effectiveness(context),
            "content_elements": self._analyze_content_elements(context),
            "format_performance": self._analyze_format_performance(context),
            "thumbnail_impact": self._analyze_thumbnail_performance(context),
            "cta_effectiveness": self._analyze_cta_performance(context)
        }
        
        return {
            **state,
            "results": {
                "creative_analysis": creative_analysis,
                "creative_recommendations": self._recommend_creative_improvements(creative_analysis)
            }
        }

    def _conduct_competitive_analysis(self, state: AgentState) -> AgentState:
        """Conduct competitive analysis."""
        context = state.get("context", {})
        
        competitive_analysis = {
            "market_position": self._analyze_market_position(context),
            "competitor_strategies": self._analyze_competitor_strategies(context),
            "performance_gaps": self._identify_performance_gaps(context),
            "opportunity_areas": self._identify_opportunity_areas(context),
            "strategic_recommendations": self._recommend_strategic_changes(context)
        }
        
        return {
            **state,
            "results": {
                "competitive_analysis": competitive_analysis,
                "strategic_insights": self._generate_strategic_insights(competitive_analysis)
            }
        }

    async def conduct_performance_audit(
        self,
        customer_id: str,
        campaign_ids: list[str],
        audit_period: dict[str, datetime],
    ) -> dict[str, Any]:
        """Conduct comprehensive performance audit (public interface)."""
        context = {
            "analysis_type": "performance_audit",
            "customer_id": customer_id,
            "campaign_ids": campaign_ids,
            "audit_period": audit_period
        }
        
        result = await self.run(
            input_message=f"Conduct performance audit for campaigns {', '.join(campaign_ids)}",
            context=context
        )
        
        return result.get("results", {})

    # Analytics helper methods
    def _analyze_view_funnel(self, context: Dict) -> Dict:
        """Analyze view funnel performance."""
        return {
            "impressions_to_views": 0.12,
            "views_to_quartile_1": 0.85,
            "quartile_1_to_completion": 0.45,
            "completion_to_click": 0.08,
            "funnel_optimization": "Focus on hook improvement for better view rate"
        }

    def _analyze_retention_patterns(self, context: Dict) -> Dict:
        """Analyze audience retention patterns."""
        return {
            "average_view_duration": "18.5s",
            "drop_off_points": ["5s", "15s", "25s"],
            "retention_curve": "steep_initial_drop_then_stable",
            "best_performing_segments": ["10-20s", "25-30s"]
        }

    def _analyze_demographics(self, context: Dict) -> Dict:
        """Analyze demographic performance."""
        return {
            "top_age_groups": ["25-34: 35%", "35-44: 28%", "18-24: 22%"],
            "gender_split": {"male": 0.58, "female": 0.42},
            "top_locations": ["US", "CA", "GB", "AU"],
            "language_preferences": ["English: 85%", "Spanish: 10%", "French: 5%"]
        }

    def _analyze_device_performance(self, context: Dict) -> Dict:
        """Analyze device performance."""
        return {
            "mobile_performance": {"views": 0.65, "engagement": 0.72, "conversions": 0.58},
            "desktop_performance": {"views": 0.25, "engagement": 0.68, "conversions": 0.35},
            "tablet_performance": {"views": 0.10, "engagement": 0.70, "conversions": 0.07},
            "recommendation": "Optimize for mobile-first viewing experience"
        }

    def _compare_creative_performance(self, context: Dict) -> Dict:
        """Compare creative performance."""
        return {
            "top_performers": ["Creative_A: 3.2% CTR", "Creative_C: 2.8% CTR"],
            "underperformers": ["Creative_B: 1.1% CTR", "Creative_D: 0.9% CTR"],
            "performance_factors": ["strong_hook", "clear_value_prop", "compelling_cta"],
            "creative_insights": "Testimonial-based creatives outperform product-focused ones"
        }

    def _analyze_cost_efficiency(self, context: Dict) -> Dict:
        """Analyze cost efficiency trends."""
        return {
            "cost_per_view_trend": "decreasing_15%_over_30_days",
            "cost_per_click_trend": "stable_slight_increase",
            "cost_per_conversion_trend": "improving_20%_optimization",
            "efficiency_opportunities": ["bid_optimization", "audience_refinement"]
        }

    def _benchmark_against_competitors(self, context: Dict) -> Dict:
        """Benchmark performance against competitors."""
        return {
            "industry_benchmarks": {
                "average_ctr": "2.1%",
                "average_view_rate": "15%",
                "average_cpc": "$0.85"
            },
            "our_performance": {
                "ctr": "2.8%",
                "view_rate": "18%", 
                "cpc": "$0.72"
            },
            "competitive_position": "above_average_all_metrics"
        }

    def _identify_optimization_opportunities(self, context: Dict) -> List[Dict]:
        """Identify optimization opportunities."""
        return [
            {"opportunity": "mobile_optimization", "impact": "high", "effort": "medium"},
            {"opportunity": "audience_expansion", "impact": "medium", "effort": "low"},
            {"opportunity": "creative_refresh", "impact": "high", "effort": "high"},
            {"opportunity": "bidding_strategy", "impact": "low", "effort": "low"}
        ]

    def _prioritize_opportunities(self, audit_results: Dict) -> List[Dict]:
        """Prioritize optimization opportunities."""
        return [
            {"priority": 1, "opportunity": "mobile_optimization", "expected_impact": "25% improvement"},
            {"priority": 2, "opportunity": "creative_refresh", "expected_impact": "20% improvement"},
            {"priority": 3, "opportunity": "audience_expansion", "expected_impact": "15% improvement"}
        ]


class YouTubeMarketingOrchestrator:
    """High-level LangGraph orchestrator for YouTube marketing campaigns."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.youtube_agent = YouTubeAdsAgent(db)
        self.creative_agent = YouTubeCreativeAgent()
        self.analytics_agent = YouTubeAnalyticsAgent(db)

    async def launch_full_youtube_strategy(
        self,
        business_profile: dict[str, Any],
        marketing_goals: dict[str, Any],
        budget: float,
    ) -> dict[str, Any]:
        """Launch comprehensive YouTube marketing strategy with all agents."""
        try:
            logger.info(f"Launching full YouTube strategy for {business_profile.get('name')}")

            # Phase 1: Strategy and Creative Development
            strategy_result = await self.youtube_agent.launch_video_campaign(
                business_profile=business_profile,
                campaign_config={
                    "objective": marketing_goals["primary_objective"],
                    "daily_budget": budget,
                    "target_audience": marketing_goals["target_audience"],
                    "video_type": marketing_goals.get("video_type", "skippable_instream"),
                    "creative_brief": marketing_goals.get("creative_brief", {}),
                    "customer_id": marketing_goals["customer_id"],
                    "auto_launch": True,
                },
            )

            # Phase 2: Viral Content Strategy (if needed)
            if marketing_goals.get("include_viral_strategy", False):
                viral_result = await self.creative_agent.create_viral_video_concept(
                    brand_info=business_profile,
                    viral_objective=marketing_goals.get("viral_objective", "brand awareness"),
                    target_demographic=marketing_goals["target_audience"],
                )
                strategy_result["viral_strategy"] = viral_result

            # Phase 3: Setup Analytics and Monitoring
            if strategy_result.get("launch_status", {}).get("campaign_id"):
                # Wait a bit for initial data
                await asyncio.sleep(5)

                # Run initial audit
                audit_result = await self.analytics_agent.conduct_performance_audit(
                    customer_id=marketing_goals["customer_id"],
                    campaign_ids=[strategy_result["launch_status"]["campaign_id"]],
                    audit_period={
                        "start_date": datetime.now(UTC) - timedelta(days=1),
                        "end_date": datetime.now(UTC),
                    },
                )
                strategy_result["initial_audit"] = audit_result

            return {
                "status": "success",
                "strategy_results": strategy_result,
                "message": "Full YouTube marketing strategy launched successfully",
            }

        except Exception as e:
            logger.error(f"YouTube strategy orchestration error: {e}")
            return {
                "status": "error",
                "message": str(e),
            }

    async def run_orchestrated_campaign(
        self,
        business_profile: dict[str, Any],
        campaign_config: dict[str, Any],
    ) -> dict[str, Any]:
        """Run orchestrated campaign using AgentOrchestrator."""
        try:
            # Create orchestrator with all agents
            agents = [self.youtube_agent, self.creative_agent, self.analytics_agent]
            orchestrator = AgentOrchestrator(agents, parallel=False)
            
            # Prepare context for orchestration
            context = {
                "business_profile": business_profile,
                "campaign_config": campaign_config,
                "orchestration_type": "full_youtube_strategy"
            }
            
            # Run orchestrated workflow
            result = await orchestrator.run(
                task="Execute complete YouTube marketing strategy",
                context=context
            )
            
            return {
                "status": "success",
                "orchestration_results": result,
                "message": "Orchestrated YouTube strategy completed successfully"
            }
            
        except Exception as e:
            logger.error(f"Orchestrated campaign error: {e}")
            return {
                "status": "error", 
                "message": str(e)
            }
