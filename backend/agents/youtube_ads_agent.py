"""
YouTube Ads Agent - CrewAI Agent for Video Advertising
Specialized agent for YouTube campaign management and optimization
"""

from crewai import Agent, Task, Crew
from crewai.tools import BaseTool
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import asyncio
import json
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from ..services.youtube_ads_service import YouTubeAdsService
from ..models.campaign import Campaign, CampaignStatus
from ..core.ai_service import AIService


class YouTubeAdsTool(BaseTool):
    """Tool for YouTube Ads operations"""
    
    name: str = "youtube_ads_tool"
    description: str = "Manage YouTube advertising campaigns, create video ads, optimize performance"
    
    def __init__(self, db: AsyncSession):
        super().__init__()
        self.db = db
        self.youtube_service = YouTubeAdsService(db)
        self.ai_service = AIService()
    
    async def _arun(
        self,
        action: str,
        data: Dict[str, Any],
        **kwargs
    ) -> Dict[str, Any]:
        """Execute YouTube ads actions asynchronously"""
        
        try:
            if action == "create_campaign":
                return await self._create_campaign(data)
            elif action == "create_video_ad":
                return await self._create_video_ad(data)
            elif action == "set_targeting":
                return await self._set_targeting(data)
            elif action == "analyze_performance":
                return await self._analyze_performance(data)
            elif action == "optimize_campaign":
                return await self._optimize_campaign(data)
            elif action == "generate_video_script":
                return await self._generate_video_script(data)
            elif action == "create_remarketing":
                return await self._create_remarketing(data)
            else:
                return {"error": f"Unknown action: {action}"}
                
        except Exception as e:
            logger.error(f"YouTube Ads Tool error: {e}")
            return {"error": str(e)}
    
    def _run(self, action: str, data: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """Synchronous wrapper"""
        return asyncio.run(self._arun(action, data, **kwargs))
    
    async def _create_campaign(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create YouTube video campaign"""
        result = await self.youtube_service.create_video_campaign(
            customer_id=data["customer_id"],
            campaign_data=data["campaign_data"]
        )
        
        return {
            "status": "success",
            "campaign_id": result["campaign"].id,
            "google_campaign_id": result["google_campaign_id"],
            "message": f"YouTube campaign '{data['campaign_data']['name']}' created"
        }
    
    async def _create_video_ad(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create video ad"""
        result = await self.youtube_service.create_video_ad(
            customer_id=data["customer_id"],
            campaign_id=data["campaign_id"],
            ad_data=data["ad_data"]
        )
        
        return {
            "status": "success",
            "ad_group_id": result["ad_group_id"],
            "ad_id": result["ad_id"],
            "creative_id": result["creative"].id,
            "message": f"Video ad '{data['ad_data']['name']}' created"
        }
    
    async def _set_targeting(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Set advanced targeting"""
        result = await self.youtube_service.set_video_targeting(
            customer_id=data["customer_id"],
            campaign_id=data["campaign_id"],
            targeting_data=data["targeting_data"]
        )
        
        return result
    
    async def _analyze_performance(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze campaign performance"""
        performance = await self.youtube_service.get_video_campaign_performance(
            customer_id=data["customer_id"],
            campaign_id=data["campaign_id"],
            date_range=data.get("date_range", {
                "start_date": datetime.now() - timedelta(days=30),
                "end_date": datetime.now()
            })
        )
        
        return {
            "status": "success",
            "performance": performance,
            "insights": performance.get("performance_insights", [])
        }
    
    async def _optimize_campaign(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Optimize video campaign"""
        result = await self.youtube_service.optimize_video_campaign(
            customer_id=data["customer_id"],
            campaign_id=data["campaign_id"],
            optimization_goals=data["optimization_goals"]
        )
        
        return result
    
    async def _generate_video_script(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate AI video script"""
        script = await self.ai_service.generate_video_script(
            business_info=data["business_info"],
            campaign_goal=data["campaign_goal"],
            video_type=data["video_type"],
            target_audience=data["target_audience"],
            duration=data["duration"]
        )
        
        return {
            "status": "success",
            "script": script,
            "message": "Video script generated"
        }
    
    async def _create_remarketing(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create remarketing list"""
        user_list_id = await self.youtube_service.create_video_remarketing_list(
            customer_id=data["customer_id"],
            remarketing_data=data["remarketing_data"]
        )
        
        return {
            "status": "success",
            "user_list_id": user_list_id,
            "message": f"Remarketing list '{data['remarketing_data']['name']}' created"
        }


class YouTubeVideoScriptTool(BaseTool):
    """Tool for video script generation and analysis"""
    
    name: str = "youtube_script_tool"
    description: str = "Generate and optimize video ad scripts with AI"
    
    def __init__(self):
        super().__init__()
        self.ai_service = AIService()
    
    async def _arun(
        self,
        action: str,
        data: Dict[str, Any],
        **kwargs
    ) -> Dict[str, Any]:
        """Execute script generation actions"""
        
        try:
            if action == "generate_script":
                return await self._generate_script(data)
            elif action == "analyze_script":
                return await self._analyze_script(data)
            elif action == "optimize_hook":
                return await self._optimize_hook(data)
            else:
                return {"error": f"Unknown action: {action}"}
                
        except Exception as e:
            logger.error(f"Script Tool error: {e}")
            return {"error": str(e)}
    
    def _run(self, action: str, data: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """Synchronous wrapper"""
        return asyncio.run(self._arun(action, data, **kwargs))
    
    async def _generate_script(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate complete video script"""
        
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
        
        script_data = await self.ai_service.generate_video_script_detailed(
            business_info=data["business_info"],
            campaign_goal=data["campaign_goal"],
            video_type=video_type,
            target_audience=data["target_audience"],
            duration=duration,
            structure=structure
        )
        
        return {
            "status": "success",
            "script": script_data,
            "structure": structure
        }
    
    async def _analyze_script(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze script effectiveness"""
        
        analysis = await self.ai_service.analyze_video_script(
            script=data["script"],
            video_type=data["video_type"],
            target_metrics=data.get("target_metrics", ["engagement", "clarity", "persuasion"])
        )
        
        return {
            "status": "success",
            "analysis": analysis,
            "recommendations": analysis.get("improvements", [])
        }
    
    async def _optimize_hook(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Optimize video hook for maximum retention"""
        
        optimized_hooks = await self.ai_service.generate_video_hooks(
            current_hook=data.get("current_hook", ""),
            business_info=data["business_info"],
            target_audience=data["target_audience"],
            num_variations=data.get("num_variations", 5)
        )
        
        return {
            "status": "success",
            "hooks": optimized_hooks,
            "testing_recommendations": "Test all variations with small budgets"
        }


class YouTubeAdsAgent:
    """CrewAI Agent for YouTube advertising"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.youtube_tool = YouTubeAdsTool(db)
        self.script_tool = YouTubeVideoScriptTool()
        
        # Define the YouTube ads specialist agent
        self.agent = Agent(
            role="YouTube Advertising Specialist",
            goal="Create and optimize high-performing YouTube video ad campaigns that drive views, engagement, and conversions",
            backstory="""You are a YouTube advertising expert with 10+ years of experience
            creating viral video campaigns for major brands. You understand video psychology,
            audience retention tactics, and advanced YouTube targeting. You've managed
            millions in ad spend and know how to optimize for every objective from
            awareness to conversions. You leverage AI and data to create compelling
            video content that captures attention and drives action.""",
            verbose=True,
            allow_delegation=False,
            tools=[self.youtube_tool, self.script_tool],
            max_iter=3,
            memory=True
        )
    
    def create_campaign_strategy_task(
        self,
        business_info: Dict[str, Any],
        campaign_objective: str,
        budget: float,
        target_audience: Dict[str, Any]
    ) -> Task:
        """Create task for YouTube campaign strategy"""
        
        return Task(
            description=f"""
            Develop a comprehensive YouTube advertising strategy for:
            
            Business: {business_info.get('name')} ({business_info.get('industry')})
            Objective: {campaign_objective}
            Budget: ${budget}/day
            Target Audience: {target_audience.get('description')}
            
            Create a detailed strategy including:
            1. Video campaign type selection (skippable, non-skippable, bumper, etc.)
            2. Creative strategy and video concepts
            3. Audience targeting recommendations
            4. Bidding strategy optimization
            5. Video script outlines for each ad type
            6. Testing and scaling plan
            7. KPIs and success metrics
            8. Budget allocation across ad formats
            
            Consider YouTube best practices and current trends.
            """,
            agent=self.agent,
            expected_output="Complete YouTube advertising strategy with actionable campaign plan"
        )
    
    def create_video_production_task(
        self,
        campaign_type: str,
        business_context: Dict[str, Any],
        creative_brief: Dict[str, Any]
    ) -> Task:
        """Create task for video script and production planning"""
        
        return Task(
            description=f"""
            Create video ad content for YouTube campaign:
            
            Campaign Type: {campaign_type}
            Business: {business_context}
            Creative Brief: {creative_brief}
            
            Deliverables:
            1. Generate 3 different video scripts using the youtube_script_tool
            2. Optimize hooks for maximum 5-second retention
            3. Create shot lists and production notes
            4. Design compelling thumbnails concepts
            5. Write multiple CTA variations
            6. Plan A/B testing strategy
            7. Include captions and accessibility features
            
            Scripts should follow YouTube best practices for the specific ad format.
            """,
            agent=self.agent,
            expected_output="Complete video production package with scripts and creative assets"
        )
    
    def create_campaign_launch_task(
        self,
        customer_id: str,
        campaign_details: Dict[str, Any],
        video_assets: Dict[str, Any]
    ) -> Task:
        """Create task for launching YouTube campaign"""
        
        return Task(
            description=f"""
            Launch YouTube advertising campaign using youtube_ads_tool:
            
            Customer ID: {customer_id}
            Campaign Details: {campaign_details}
            Video Assets: {video_assets}
            
            Steps to complete:
            1. Create video campaign with optimal settings
            2. Upload video assets and create ads
            3. Set up advanced targeting (demographics, interests, placements)
            4. Configure remarketing audiences
            5. Set up conversion tracking
            6. Implement bid adjustments
            7. Create negative placement lists
            8. Test campaign configuration
            
            Ensure all best practices are followed for campaign structure.
            """,
            agent=self.agent,
            expected_output="Launched YouTube campaign with all components configured"
        )
    
    def create_optimization_task(
        self,
        customer_id: str,
        campaign_id: str,
        performance_goals: Dict[str, Any]
    ) -> Task:
        """Create task for campaign optimization"""
        
        return Task(
            description=f"""
            Optimize YouTube campaign performance:
            
            Customer ID: {customer_id}
            Campaign ID: {campaign_id}
            Performance Goals: {performance_goals}
            
            Optimization process:
            1. Analyze current campaign performance using youtube_ads_tool
            2. Identify underperforming elements (creative, targeting, bids)
            3. Generate optimization recommendations
            4. Test new video variations if needed
            5. Adjust targeting based on audience insights
            6. Optimize bidding for efficiency
            7. Scale winning elements
            8. Create performance report with insights
            
            Focus on achieving the specified performance goals.
            """,
            agent=self.agent,
            expected_output="Optimized campaign with performance improvements and insights report"
        )
    
    async def launch_video_campaign(
        self,
        business_profile: Dict[str, Any],
        campaign_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Launch complete YouTube video campaign"""
        
        try:
            logger.info(f"Launching YouTube campaign for {business_profile.get('name')}")
            
            # Create strategy task
            strategy_task = self.create_campaign_strategy_task(
                business_info=business_profile,
                campaign_objective=campaign_config["objective"],
                budget=campaign_config["daily_budget"],
                target_audience=campaign_config["target_audience"]
            )
            
            # Create video production task
            production_task = self.create_video_production_task(
                campaign_type=campaign_config.get("video_type", "skippable_instream"),
                business_context=business_profile,
                creative_brief=campaign_config.get("creative_brief", {})
            )
            
            # Create crew and execute
            crew = Crew(
                agents=[self.agent],
                tasks=[strategy_task, production_task],
                verbose=2,
                memory=True
            )
            
            result = crew.kickoff()
            
            # If auto-launch is enabled, create and launch campaign
            if campaign_config.get("auto_launch", False):
                launch_task = self.create_campaign_launch_task(
                    customer_id=campaign_config["customer_id"],
                    campaign_details=campaign_config,
                    video_assets=result.get("video_assets", {})
                )
                
                launch_crew = Crew(
                    agents=[self.agent],
                    tasks=[launch_task],
                    verbose=2
                )
                
                launch_result = launch_crew.kickoff()
                result["launch_status"] = launch_result
            
            return {
                "status": "success",
                "campaign_strategy": result,
                "message": "YouTube campaign launched successfully"
            }
            
        except Exception as e:
            logger.error(f"YouTube campaign launch error: {e}")
            return {
                "status": "error",
                "message": str(e)
            }
    
    async def optimize_running_campaign(
        self,
        customer_id: str,
        campaign_id: str,
        optimization_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Optimize an existing YouTube campaign"""
        
        try:
            # Create optimization task
            optimization_task = self.create_optimization_task(
                customer_id=customer_id,
                campaign_id=campaign_id,
                performance_goals=optimization_config["goals"]
            )
            
            # Execute optimization
            crew = Crew(
                agents=[self.agent],
                tasks=[optimization_task],
                verbose=2,
                memory=True
            )
            
            result = crew.kickoff()
            
            return {
                "status": "success",
                "optimization_results": result,
                "message": "Campaign optimized successfully"
            }
            
        except Exception as e:
            logger.error(f"Campaign optimization error: {e}")
            return {
                "status": "error",
                "message": str(e)
            }


class YouTubeCreativeAgent:
    """Specialized agent for video creative development"""
    
    def __init__(self):
        self.script_tool = YouTubeVideoScriptTool()
        
        self.agent = Agent(
            role="Video Creative Director",
            goal="Create compelling video content that captures attention and drives action on YouTube",
            backstory="""You are an award-winning video creative director who has created
            viral campaigns for Fortune 500 brands. You understand the psychology of video
            engagement, storytelling techniques, and how to optimize for YouTube's algorithm.
            You know how to craft hooks that stop scrollers and stories that convert viewers
            into customers. Your expertise spans all video formats from 6-second bumpers
            to long-form content.""",
            verbose=True,
            allow_delegation=False,
            tools=[self.script_tool],
            max_iter=3,
            memory=True
        )
    
    def create_viral_video_task(
        self,
        brand_info: Dict[str, Any],
        viral_objective: str,
        target_demographic: Dict[str, Any]
    ) -> Task:
        """Create task for viral video concept"""
        
        return Task(
            description=f"""
            Create a viral video concept for YouTube:
            
            Brand: {brand_info}
            Viral Objective: {viral_objective}
            Target Demographic: {target_demographic}
            
            Develop:
            1. Viral hook concepts (pattern interrupts, curiosity gaps)
            2. Storytelling framework optimized for retention
            3. Emotional triggers and psychological hooks
            4. Social sharing elements
            5. Multiple format adaptations (shorts, long-form, ads)
            6. Trend integration opportunities
            7. User-generated content angles
            8. Distribution strategy for organic reach
            
            Focus on creating thumb-stopping content that spreads naturally.
            """,
            agent=self.agent,
            expected_output="Viral video concept package with scripts and distribution strategy"
        )


class YouTubeAnalyticsAgent:
    """Specialized agent for YouTube analytics and insights"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.youtube_tool = YouTubeAdsTool(db)
        
        self.agent = Agent(
            role="YouTube Analytics Expert",
            goal="Analyze YouTube campaign data to uncover insights and optimization opportunities",
            backstory="""You are a YouTube analytics specialist with deep expertise in
            video metrics, audience behavior, and platform algorithms. You've analyzed
            thousands of campaigns and know how to spot patterns that others miss.
            You can predict video performance, identify optimization opportunities,
            and translate complex data into actionable insights. Your recommendations
            have consistently improved campaign ROI by 200% or more.""",
            verbose=True,
            allow_delegation=False,
            tools=[self.youtube_tool],
            max_iter=3,
            memory=True
        )
    
    def create_performance_audit_task(
        self,
        customer_id: str,
        campaign_ids: List[str],
        audit_period: Dict[str, datetime]
    ) -> Task:
        """Create task for comprehensive performance audit"""
        
        return Task(
            description=f"""
            Conduct comprehensive YouTube campaign audit:
            
            Customer ID: {customer_id}
            Campaigns: {campaign_ids}
            Period: {audit_period}
            
            Analysis requirements:
            1. View funnel analysis (impressions → views → completions)
            2. Audience retention patterns and drop-off points
            3. Demographic and interest performance breakdown
            4. Device and placement performance
            5. Creative performance comparison
            6. Cost efficiency trends and anomalies
            7. Competitive benchmarking
            8. Actionable optimization recommendations
            
            Identify the top 3 opportunities for improvement with expected impact.
            """,
            agent=self.agent,
            expected_output="Comprehensive audit report with prioritized recommendations"
        )


class YouTubeMarketingOrchestrator:
    """High-level orchestrator for YouTube marketing campaigns"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.youtube_agent = YouTubeAdsAgent(db)
        self.creative_agent = YouTubeCreativeAgent()
        self.analytics_agent = YouTubeAnalyticsAgent(db)
    
    async def launch_full_youtube_strategy(
        self,
        business_profile: Dict[str, Any],
        marketing_goals: Dict[str, Any],
        budget: float
    ) -> Dict[str, Any]:
        """Launch comprehensive YouTube marketing strategy with all agents"""
        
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
                    "auto_launch": True
                }
            )
            
            # Phase 2: Viral Content Strategy (if needed)
            if marketing_goals.get("include_viral_strategy", False):
                viral_task = self.creative_agent.create_viral_video_task(
                    brand_info=business_profile,
                    viral_objective=marketing_goals.get("viral_objective", "brand awareness"),
                    target_demographic=marketing_goals["target_audience"]
                )
                
                viral_crew = Crew(
                    agents=[self.creative_agent.agent],
                    tasks=[viral_task],
                    verbose=2
                )
                
                viral_result = viral_crew.kickoff()
                strategy_result["viral_strategy"] = viral_result
            
            # Phase 3: Setup Analytics and Monitoring
            if strategy_result.get("launch_status", {}).get("campaign_id"):
                # Wait a bit for initial data
                await asyncio.sleep(5)
                
                # Run initial audit
                audit_task = self.analytics_agent.create_performance_audit_task(
                    customer_id=marketing_goals["customer_id"],
                    campaign_ids=[strategy_result["launch_status"]["campaign_id"]],
                    audit_period={
                        "start_date": datetime.now() - timedelta(days=1),
                        "end_date": datetime.now()
                    }
                )
                
                audit_crew = Crew(
                    agents=[self.analytics_agent.agent],
                    tasks=[audit_task],
                    verbose=2
                )
                
                audit_result = audit_crew.kickoff()
                strategy_result["initial_audit"] = audit_result
            
            return {
                "status": "success",
                "strategy_results": strategy_result,
                "message": "Full YouTube marketing strategy launched successfully"
            }
            
        except Exception as e:
            logger.error(f"YouTube strategy orchestration error: {e}")
            return {
                "status": "error",
                "message": str(e)
            }