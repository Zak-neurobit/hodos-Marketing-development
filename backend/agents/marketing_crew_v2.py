"""
Enhanced Marketing Crew with real service integrations
"""

from crewai import Agent, Task, Crew, Process
from crewai_tools import SerperDevTool, WebsiteSearchTool
from langchain_openai import ChatOpenAI
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from decimal import Decimal
import asyncio
import json

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from core.config_secure import settings
from models.campaign import Campaign, CampaignStatus
from models.ai_insights import AIInsight, InsightType, ActionStatus
from models.optimization import OptimizationLog, OptimizationType, OptimizationStatus
from services.facebook_ads_service import facebook_ads_service
from services.google_ads_service import google_ads_service
from services.openai_service import openai_service
from services.stripe_service import stripe_service


class MarketingCrewV2:
    """Enhanced AI Marketing Crew with real platform integrations"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=0.7
        )
        self.search_tool = SerperDevTool(api_key=settings.SERPER_API_KEY) if hasattr(settings, 'SERPER_API_KEY') else None
        self.web_tool = WebsiteSearchTool()
        
        # Initialize specialized agents
        self.performance_analyst = self._create_performance_analyst()
        self.creative_optimizer = self._create_creative_optimizer()
        self.budget_optimizer = self._create_budget_optimizer()
        self.competitor_analyst = self._create_competitor_analyst()
        self.anomaly_detector = self._create_anomaly_detector()
        self.strategy_planner = self._create_strategy_planner()
    
    def _create_performance_analyst(self) -> Agent:
        """Expert in analyzing campaign performance metrics"""
        return Agent(
            role="Senior Performance Analyst",
            goal="Analyze campaign metrics to identify trends, patterns, and optimization opportunities",
            backstory="""You are a data-driven performance analyst with 10+ years of experience 
            in digital marketing. You specialize in finding hidden patterns in campaign data and 
            translating complex metrics into actionable insights. You've managed campaigns with 
            budgets ranging from $1K to $10M monthly across all major platforms.""",
            verbose=True,
            allow_delegation=False,
            llm=self.llm,
            tools=[self.search_tool] if self.search_tool else []
        )
    
    def _create_creative_optimizer(self) -> Agent:
        """Expert in optimizing ad creatives and copy"""
        return Agent(
            role="Creative Optimization Specialist",
            goal="Optimize ad creatives, copy, and messaging for maximum engagement and conversions",
            backstory="""You are a creative strategist who combines data insights with creative 
            intuition. You've written ad copy that generated millions in revenue and understand 
            the psychology behind what makes people click and convert. You stay updated on the 
            latest creative trends and platform best practices.""",
            verbose=True,
            allow_delegation=False,
            llm=self.llm,
            tools=[self.web_tool]
        )
    
    def _create_budget_optimizer(self) -> Agent:
        """Expert in budget allocation and bid optimization"""
        return Agent(
            role="Budget & Bid Optimization Expert",
            goal="Optimize budget allocation and bidding strategies for maximum ROI",
            backstory="""You are a mathematical genius who specializes in budget optimization. 
            You use advanced algorithms and game theory to maximize returns on ad spend. You've 
            saved companies millions by identifying inefficient budget allocation and implementing 
            sophisticated bidding strategies.""",
            verbose=True,
            allow_delegation=False,
            llm=self.llm
        )
    
    def _create_competitor_analyst(self) -> Agent:
        """Expert in competitive analysis"""
        return Agent(
            role="Competitive Intelligence Analyst",
            goal="Analyze competitor strategies and identify market opportunities",
            backstory="""You are a strategic analyst who specializes in competitive intelligence. 
            You have an uncanny ability to reverse-engineer competitor strategies and identify 
            market gaps. Your insights have helped companies outmaneuver competitors and capture 
            market share.""",
            verbose=True,
            allow_delegation=False,
            llm=self.llm,
            tools=[self.search_tool, self.web_tool] if self.search_tool else [self.web_tool]
        )
    
    def _create_anomaly_detector(self) -> Agent:
        """Expert in detecting performance anomalies"""
        return Agent(
            role="Anomaly Detection Specialist",
            goal="Monitor campaigns for anomalies, sudden changes, and potential issues",
            backstory="""You are a vigilant guardian with expertise in statistical analysis and 
            pattern recognition. You've prevented countless campaign disasters by detecting issues 
            early. You use advanced statistical methods to distinguish between normal fluctuations 
            and genuine problems.""",
            verbose=True,
            allow_delegation=False,
            llm=self.llm
        )
    
    def _create_strategy_planner(self) -> Agent:
        """Expert in long-term marketing strategy"""
        return Agent(
            role="Chief Marketing Strategist",
            goal="Develop comprehensive marketing strategies based on data and market insights",
            backstory="""You are a visionary strategist who has helped scale companies from 
            startup to IPO. You combine data analysis, market research, and business acumen 
            to create winning strategies. You think in quarters and years, not just days.""",
            verbose=True,
            allow_delegation=True,
            llm=self.llm,
            tools=[self.search_tool] if self.search_tool else []
        )
    
    async def analyze_campaign_performance(
        self,
        campaign_id: str,
        date_range_days: int = 7
    ) -> Dict[str, Any]:
        """Comprehensive campaign analysis with real data"""
        
        # Fetch campaign from database
        result = await self.db.execute(
            select(Campaign).where(Campaign.id == campaign_id)
        )
        campaign = result.scalar_one_or_none()
        
        if not campaign:
            raise ValueError(f"Campaign {campaign_id} not found")
        
        # Get performance metrics from platform
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=date_range_days)
        
        metrics = None
        if campaign.platform == "facebook" and campaign.platform_campaign_id:
            # Get Facebook metrics
            integration = await self._get_platform_integration(campaign.workspace_id, "facebook")
            if integration:
                metrics = await facebook_ads_service.get_campaign_insights(
                    integration,
                    campaign.platform_campaign_id,
                    start_date,
                    end_date
                )
        elif campaign.platform == "google" and campaign.platform_campaign_id:
            # Get Google Ads metrics
            integration = await self._get_platform_integration(campaign.workspace_id, "google")
            if integration:
                metrics = await google_ads_service.get_campaign_metrics(
                    integration,
                    campaign.ad_account.platform_account_id,
                    campaign.platform_campaign_id,
                    start_date,
                    end_date
                )
        
        # Prepare data for agents
        campaign_data = {
            "id": str(campaign.id),
            "name": campaign.name,
            "platform": campaign.platform,
            "status": campaign.status.value,
            "daily_budget": float(campaign.daily_budget) if campaign.daily_budget else 0,
            "lifetime_budget": float(campaign.lifetime_budget) if campaign.lifetime_budget else 0,
            "impressions": metrics.impressions if metrics else campaign.impressions,
            "clicks": metrics.clicks if metrics else campaign.clicks,
            "conversions": metrics.conversions if metrics else campaign.conversions,
            "spend": float(metrics.spend) if metrics else float(campaign.spend),
            "ctr": float(metrics.ctr) if metrics and metrics.ctr else 0,
            "cpc": float(metrics.cpc) if metrics and metrics.cpc else 0,
            "conversion_rate": float(metrics.conversion_rate) if metrics and metrics.conversion_rate else 0,
            "date_range": f"{start_date.date()} to {end_date.date()}"
        }
        
        # Task 1: Performance Analysis
        performance_task = Task(
            description=f"""Analyze the campaign performance data:
            {json.dumps(campaign_data, indent=2)}
            
            Provide:
            1. Overall performance assessment (Good/Average/Poor)
            2. Key strengths and weaknesses
            3. Comparison to industry benchmarks
            4. Trend analysis over the date range
            5. ROI/ROAS calculation and assessment
            """,
            agent=self.performance_analyst,
            expected_output="Detailed performance analysis with metrics interpretation"
        )
        
        # Task 2: Creative Optimization
        creative_task = Task(
            description=f"""Based on the campaign performance:
            CTR: {campaign_data['ctr']}%
            Conversion Rate: {campaign_data['conversion_rate']}%
            
            Provide:
            1. Creative performance assessment
            2. Ad copy improvement suggestions (3-5 specific examples)
            3. Visual/video recommendations
            4. A/B testing ideas
            5. Platform-specific creative best practices
            """,
            agent=self.creative_optimizer,
            expected_output="Creative optimization recommendations with examples"
        )
        
        # Task 3: Budget Optimization
        budget_task = Task(
            description=f"""Analyze budget efficiency:
            Daily Budget: ${campaign_data['daily_budget']}
            Spend: ${campaign_data['spend']}
            CPC: ${campaign_data['cpc']}
            Conversions: {campaign_data['conversions']}
            
            Provide:
            1. Budget pacing analysis
            2. Bid strategy recommendations
            3. Budget reallocation suggestions
            4. Dayparting opportunities
            5. Geographic/demographic budget optimization
            """,
            agent=self.budget_optimizer,
            expected_output="Budget optimization strategy with specific numbers"
        )
        
        # Task 4: Anomaly Detection
        anomaly_task = Task(
            description=f"""Check for anomalies or issues:
            Review the metrics for any unusual patterns, sudden changes, or red flags.
            Consider external factors like seasonality, competitions, or platform changes.
            
            Flag any:
            1. Suspicious metric combinations
            2. Potential tracking issues
            3. Budget overspend risks
            4. Performance degradation patterns
            5. Competitive threats
            """,
            agent=self.anomaly_detector,
            expected_output="Anomaly report with risk assessment"
        )
        
        # Task 5: Strategic Planning
        strategy_task = Task(
            description="""Based on all analyses, create a strategic plan:
            1. 30-day optimization roadmap
            2. Testing priorities and hypotheses
            3. Scaling opportunities
            4. Risk mitigation strategies
            5. Long-term growth recommendations
            """,
            agent=self.strategy_planner,
            expected_output="Strategic roadmap with timeline and priorities"
        )
        
        # Execute crew
        crew = Crew(
            agents=[
                self.performance_analyst,
                self.creative_optimizer,
                self.budget_optimizer,
                self.anomaly_detector,
                self.strategy_planner
            ],
            tasks=[
                performance_task,
                creative_task,
                budget_task,
                anomaly_task,
                strategy_task
            ],
            process=Process.sequential,
            verbose=True
        )
        
        # Get crew results
        crew_output = crew.kickoff()
        
        # Store insights in database
        insight = AIInsight(
            workspace_id=campaign.workspace_id,
            campaign_id=campaign.id,
            insight_type=InsightType.PERFORMANCE,
            title="Comprehensive Campaign Analysis",
            description=f"AI-powered analysis for {date_range_days}-day period",
            severity="medium",
            impact_score=Decimal("75.0"),
            data={
                "crew_output": crew_output,
                "campaign_data": campaign_data,
                "analysis_date": datetime.utcnow().isoformat()
            },
            recommendations=[
                "See detailed recommendations in crew output"
            ],
            action_status=ActionStatus.PENDING
        )
        self.db.add(insight)
        
        # Create optimization log
        optimization_log = OptimizationLog(
            campaign_id=campaign.id,
            optimization_type=OptimizationType.AI_SUGGESTED,
            status=OptimizationStatus.SUGGESTED,
            description="AI Crew comprehensive analysis completed",
            metrics_before={
                "impressions": campaign_data["impressions"],
                "clicks": campaign_data["clicks"],
                "conversions": campaign_data["conversions"],
                "spend": campaign_data["spend"]
            },
            suggested_changes=crew_output,
            created_by="ai_crew"
        )
        self.db.add(optimization_log)
        
        await self.db.commit()
        
        # Track AI usage for billing
        await stripe_service.record_usage(
            self.db,
            campaign.workspace.subscription_id,
            "ai_analysis",
            Decimal("1"),
            metadata={
                "analysis_type": "comprehensive_campaign",
                "campaign_id": str(campaign.id)
            }
        )
        
        return {
            "campaign_id": str(campaign.id),
            "insight_id": str(insight.id),
            "optimization_log_id": str(optimization_log.id),
            "analysis": crew_output,
            "metrics": campaign_data,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def monitor_all_campaigns(
        self,
        workspace_id: str,
        threshold_settings: Optional[Dict[str, float]] = None
    ) -> List[Dict[str, Any]]:
        """Monitor all active campaigns for a workspace"""
        
        # Default thresholds
        if not threshold_settings:
            threshold_settings = {
                "ctr_drop": 20.0,  # Alert if CTR drops by 20%
                "cpc_increase": 25.0,  # Alert if CPC increases by 25%
                "spend_pace": 15.0,  # Alert if spending pace is off by 15%
                "conversion_drop": 30.0  # Alert if conversions drop by 30%
            }
        
        # Get active campaigns
        result = await self.db.execute(
            select(Campaign).where(
                Campaign.workspace_id == workspace_id,
                Campaign.status == CampaignStatus.ACTIVE
            )
        )
        campaigns = result.scalars().all()
        
        monitoring_results = []
        
        for campaign in campaigns:
            # Create monitoring task
            task = Task(
                description=f"""Monitor campaign '{campaign.name}' for critical issues:
                
                Thresholds:
                - CTR drop > {threshold_settings['ctr_drop']}%
                - CPC increase > {threshold_settings['cpc_increase']}%
                - Budget pacing off by > {threshold_settings['spend_pace']}%
                - Conversion drop > {threshold_settings['conversion_drop']}%
                
                Current Status: {campaign.status.value}
                Daily Budget: ${campaign.daily_budget}
                
                Check for:
                1. Performance degradation
                2. Budget issues
                3. Competitive changes
                4. Platform policy risks
                5. Opportunity alerts
                
                Only alert on significant issues requiring immediate attention.
                """,
                agent=self.anomaly_detector,
                expected_output="Alert status with specific issues and recommended actions"
            )
            
            crew = Crew(
                agents=[self.anomaly_detector],
                tasks=[task],
                process=Process.sequential
            )
            
            result = crew.kickoff()
            
            # Parse results and create alerts if needed
            if "alert" in result.lower() or "issue" in result.lower():
                # Create high-priority insight
                insight = AIInsight(
                    workspace_id=workspace_id,
                    campaign_id=campaign.id,
                    insight_type=InsightType.ANOMALY,
                    title=f"Alert: {campaign.name}",
                    description=result[:500],  # First 500 chars
                    severity="high",
                    impact_score=Decimal("90.0"),
                    data={
                        "full_analysis": result,
                        "thresholds": threshold_settings
                    },
                    recommendations=["See full analysis for detailed recommendations"],
                    action_status=ActionStatus.PENDING
                )
                self.db.add(insight)
            
            monitoring_results.append({
                "campaign_id": str(campaign.id),
                "campaign_name": campaign.name,
                "status": "alert" if "alert" in result.lower() else "ok",
                "analysis": result
            })
        
        await self.db.commit()
        
        return monitoring_results
    
    async def generate_optimization_plan(
        self,
        campaign_id: str,
        goals: List[str],
        constraints: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Generate detailed optimization plan based on goals"""
        
        # Fetch campaign
        result = await self.db.execute(
            select(Campaign).where(Campaign.id == campaign_id)
        )
        campaign = result.scalar_one_or_none()
        
        if not campaign:
            raise ValueError(f"Campaign {campaign_id} not found")
        
        # Create optimization crew
        optimization_task = Task(
            description=f"""Create optimization plan for campaign '{campaign.name}':
            
            Goals:
            {json.dumps(goals, indent=2)}
            
            Constraints:
            {json.dumps(constraints or {}, indent=2)}
            
            Provide a detailed, actionable optimization plan including:
            1. Prioritized action items
            2. Expected impact of each action
            3. Implementation timeline
            4. Resource requirements
            5. Success metrics
            6. Risk assessment
            """,
            agent=self.strategy_planner,
            expected_output="Detailed optimization plan with timeline"
        )
        
        crew = Crew(
            agents=[self.strategy_planner],
            tasks=[optimization_task],
            process=Process.sequential
        )
        
        plan = crew.kickoff()
        
        # Store optimization plan
        optimization_log = OptimizationLog(
            campaign_id=campaign.id,
            optimization_type=OptimizationType.AI_SUGGESTED,
            status=OptimizationStatus.SUGGESTED,
            description=f"AI-generated optimization plan for goals: {', '.join(goals)}",
            suggested_changes=plan,
            created_by="ai_crew"
        )
        self.db.add(optimization_log)
        await self.db.commit()
        
        return {
            "campaign_id": str(campaign.id),
            "optimization_log_id": str(optimization_log.id),
            "plan": plan,
            "goals": goals,
            "constraints": constraints,
            "created_at": datetime.utcnow().isoformat()
        }
    
    async def competitive_analysis(
        self,
        workspace_id: str,
        industry: str,
        competitors: List[str]
    ) -> Dict[str, Any]:
        """Analyze competitive landscape"""
        
        task = Task(
            description=f"""Analyze competitive landscape:
            
            Industry: {industry}
            Competitors: {', '.join(competitors)}
            
            Research and provide:
            1. Competitor advertising strategies
            2. Estimated ad spend and presence
            3. Creative trends and messaging
            4. Platform focus and targeting
            5. Weaknesses and opportunities
            6. Recommended counter-strategies
            
            Use search tools to gather current information.
            """,
            agent=self.competitor_analyst,
            expected_output="Comprehensive competitive analysis with actionable insights"
        )
        
        crew = Crew(
            agents=[self.competitor_analyst],
            tasks=[task],
            process=Process.sequential
        )
        
        analysis = crew.kickoff()
        
        # Store as insight
        insight = AIInsight(
            workspace_id=workspace_id,
            insight_type=InsightType.COMPETITIVE,
            title=f"Competitive Analysis: {industry}",
            description=f"Analysis of {len(competitors)} competitors",
            severity="medium",
            impact_score=Decimal("70.0"),
            data={
                "analysis": analysis,
                "industry": industry,
                "competitors": competitors
            },
            recommendations=["See full analysis for strategic recommendations"],
            action_status=ActionStatus.PENDING
        )
        self.db.add(insight)
        await self.db.commit()
        
        return {
            "insight_id": str(insight.id),
            "analysis": analysis,
            "industry": industry,
            "competitors": competitors,
            "created_at": datetime.utcnow().isoformat()
        }
    
    async def _get_platform_integration(self, workspace_id: str, platform: str):
        """Get platform integration for workspace"""
        from models.platform_integration import PlatformIntegration, IntegrationStatus
        
        result = await self.db.execute(
            select(PlatformIntegration).where(
                PlatformIntegration.workspace_id == workspace_id,
                PlatformIntegration.platform == platform,
                PlatformIntegration.status == IntegrationStatus.ACTIVE
            )
        )
        return result.scalar_one_or_none()


# Global crew instance (initialize with DB session when needed)
marketing_crew_v2 = None

def get_marketing_crew(db: AsyncSession) -> MarketingCrewV2:
    """Get marketing crew instance with database session"""
    return MarketingCrewV2(db)