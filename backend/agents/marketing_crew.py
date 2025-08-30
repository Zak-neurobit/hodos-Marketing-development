"""
Marketing Crew - LangGraph Implementation
Replaces CrewAI with production-grade orchestration
"""

from datetime import UTC, datetime
from typing import Any, Dict, List, Optional
from backend.agents.langgraph_templates import (
    create_campaign_analyzer,
    create_content_generator,
    create_optimizer,
    create_monitor
)
from backend.core.langgraph_base import AgentOrchestrator, AgentState
from langchain_openai import ChatOpenAI
from langchain_core.tools import Tool
from core.config import settings
import logging

logger = logging.getLogger(__name__)


class MarketingCrew:
    """AI Marketing Crew using LangGraph for monitoring and optimizing campaigns."""

    def __init__(self):
        self.llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=0.7,
        )
        
        # Initialize specialized agents
        self.campaign_analyst = self._create_campaign_analyst()
        self.content_optimizer = self._create_content_optimizer()
        self.performance_monitor = self._create_performance_monitor()
        self.strategy_advisor = self._create_strategy_advisor()
        
        # Create orchestrator for the crew
        self.crew = AgentOrchestrator(
            agents=[
                self.campaign_analyst,
                self.content_optimizer,
                self.performance_monitor,
                self.strategy_advisor
            ],
            parallel=False  # Sequential execution for dependent tasks
        )

    def _create_campaign_analyst(self):
        """Agent responsible for analyzing campaign performance."""
        return create_campaign_analyzer(
            platform="multi",
            model=self.llm,
            tools=[
                Tool(
                    name="analyze_metrics",
                    func=self._analyze_metrics,
                    description="Analyze campaign metrics"
                )
            ]
        )

    def _create_content_optimizer(self):
        """Agent responsible for optimizing content performance."""
        return create_content_generator(
            content_type="ad",
            model=self.llm,
            tools=[
                Tool(
                    name="optimize_content",
                    func=self._optimize_content,
                    description="Optimize ad content"
                )
            ]
        )

    def _create_performance_monitor(self):
        """Agent responsible for monitoring performance metrics."""
        return create_monitor(
            monitor_type="campaign",
            thresholds={
                "ctr": {"min": 0.02, "max": 0.10},
                "cost_per_conversion": {"max": 50},
                "roi": {"min": 1.5}
            },
            model=self.llm
        )

    def _create_strategy_advisor(self):
        """Agent responsible for strategic recommendations."""
        return create_optimizer(
            optimization_type="strategy",
            model=self.llm,
            tools=[
                Tool(
                    name="generate_strategy",
                    func=self._generate_strategy,
                    description="Generate strategic recommendations"
                )
            ]
        )

    async def analyze_campaign(self, campaign_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze a marketing campaign."""
        try:
            logger.info(f"Analyzing campaign: {campaign_data.get('campaign_id')}")
            
            context = {
                "campaign_data": campaign_data,
                "timestamp": datetime.now(UTC).isoformat(),
                "platforms": campaign_data.get("platforms", ["facebook", "google"])
            }
            
            result = await self.crew.run(
                task="Analyze campaign performance and provide optimization recommendations",
                context=context
            )
            
            return self._format_analysis_result(result)
            
        except Exception as e:
            logger.error(f"Campaign analysis failed: {e}")
            return {
                "error": str(e),
                "status": "failed",
                "timestamp": datetime.now(UTC).isoformat()
            }

    async def optimize_content(self, content_data: Dict[str, Any]) -> Dict[str, Any]:
        """Optimize marketing content."""
        try:
            logger.info("Optimizing content")
            
            context = {
                "content_data": content_data,
                "content_type": content_data.get("type", "ad"),
                "target_audience": content_data.get("audience", {})
            }
            
            result = await self.content_optimizer.run(
                input_message="Optimize this marketing content for maximum engagement",
                context=context
            )
            
            return self._format_optimization_result(result)
            
        except Exception as e:
            logger.error(f"Content optimization failed: {e}")
            return {"error": str(e), "status": "failed"}

    async def monitor_performance(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Monitor campaign performance metrics."""
        try:
            logger.info("Monitoring performance metrics")
            
            context = {
                "metrics": metrics,
                "threshold_checks": True,
                "alert_enabled": True
            }
            
            result = await self.performance_monitor.run(
                input_message="Monitor these campaign metrics and alert on issues",
                context=context
            )
            
            return self._format_monitoring_result(result)
            
        except Exception as e:
            logger.error(f"Performance monitoring failed: {e}")
            return {"error": str(e), "status": "failed"}

    async def generate_strategy(self, business_context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate strategic recommendations."""
        try:
            logger.info("Generating strategic recommendations")
            
            context = {
                "business_context": business_context,
                "goals": business_context.get("goals", []),
                "budget": business_context.get("budget", 10000),
                "timeline": business_context.get("timeline", "30_days")
            }
            
            result = await self.strategy_advisor.run(
                input_message="Generate strategic marketing recommendations",
                context=context
            )
            
            return self._format_strategy_result(result)
            
        except Exception as e:
            logger.error(f"Strategy generation failed: {e}")
            return {"error": str(e), "status": "failed"}

    async def run_full_analysis(self, campaign_id: str) -> Dict[str, Any]:
        """Run full campaign analysis with all agents."""
        try:
            logger.info(f"Running full analysis for campaign {campaign_id}")
            
            # Prepare comprehensive context
            context = {
                "campaign_id": campaign_id,
                "analysis_type": "comprehensive",
                "include_recommendations": True,
                "timestamp": datetime.now(UTC).isoformat()
            }
            
            # Run the full crew
            result = await self.crew.run(
                task=f"Perform comprehensive analysis of campaign {campaign_id}",
                context=context
            )
            
            return {
                "campaign_id": campaign_id,
                "analysis": self._extract_analysis(result),
                "recommendations": self._extract_recommendations(result),
                "optimizations": self._extract_optimizations(result),
                "status": "completed",
                "timestamp": datetime.now(UTC).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Full analysis failed: {e}")
            return {
                "campaign_id": campaign_id,
                "error": str(e),
                "status": "failed"
            }

    # Helper methods for tool functions
    def _analyze_metrics(self, metrics: Dict) -> Dict:
        """Analyze campaign metrics."""
        return {
            "ctr": metrics.get("clicks", 0) / max(metrics.get("impressions", 1), 1),
            "conversion_rate": metrics.get("conversions", 0) / max(metrics.get("clicks", 1), 1),
            "roi": (metrics.get("revenue", 0) - metrics.get("cost", 0)) / max(metrics.get("cost", 1), 1),
            "performance_score": self._calculate_performance_score(metrics)
        }

    def _optimize_content(self, content: Dict) -> Dict:
        """Optimize content based on performance data."""
        return {
            "optimized_headline": self._improve_headline(content.get("headline", "")),
            "optimized_description": self._improve_description(content.get("description", "")),
            "recommended_cta": self._suggest_cta(content),
            "targeting_improvements": self._improve_targeting(content.get("targeting", {}))
        }

    def _generate_strategy(self, context: Dict) -> Dict:
        """Generate strategic recommendations."""
        return {
            "recommended_budget_allocation": self._allocate_budget(context),
            "platform_strategy": self._platform_strategy(context),
            "content_strategy": self._content_strategy(context),
            "timeline": self._create_timeline(context)
        }

    # Formatting helper methods
    def _format_analysis_result(self, result: Dict) -> Dict:
        """Format analysis results."""
        return {
            "metrics": result.get("results", {}).get("analysis", {}),
            "insights": self._extract_insights(result),
            "status": "completed",
            "timestamp": datetime.now(UTC).isoformat()
        }

    def _format_optimization_result(self, result: Dict) -> Dict:
        """Format optimization results."""
        return {
            "optimizations": result.get("results", {}).get("content", {}),
            "expected_improvement": result.get("results", {}).get("expected_improvement", 0),
            "status": "completed"
        }

    def _format_monitoring_result(self, result: Dict) -> Dict:
        """Format monitoring results."""
        return {
            "alerts": result.get("results", {}).get("alerts", []),
            "status": result.get("results", {}).get("status", "unknown"),
            "recommendations": result.get("results", {}).get("recommendations", [])
        }

    def _format_strategy_result(self, result: Dict) -> Dict:
        """Format strategy results."""
        return {
            "strategy": result.get("results", {}).get("optimizations", {}),
            "expected_outcomes": self._project_outcomes(result),
            "implementation_plan": self._create_implementation_plan(result)
        }

    # Additional helper methods
    def _calculate_performance_score(self, metrics: Dict) -> float:
        """Calculate overall performance score."""
        ctr_score = min(metrics.get("ctr", 0) / 0.05, 1.0) * 30
        conv_score = min(metrics.get("conversion_rate", 0) / 0.10, 1.0) * 40
        roi_score = min(metrics.get("roi", 0) / 2.0, 1.0) * 30
        return ctr_score + conv_score + roi_score

    def _extract_insights(self, result: Dict) -> List[str]:
        """Extract key insights from results."""
        insights = []
        if result.get("results", {}).get("analysis", {}).get("roi", 0) > 2:
            insights.append("Campaign is performing well with strong ROI")
        if result.get("results", {}).get("analysis", {}).get("ctr", 0) < 0.02:
            insights.append("CTR is below benchmark - consider creative refresh")
        return insights

    def _extract_analysis(self, result: Dict) -> Dict:
        """Extract analysis from crew results."""
        return result.get("results", {}).get("analysis", {})

    def _extract_recommendations(self, result: Dict) -> List[str]:
        """Extract recommendations from crew results."""
        return result.get("results", {}).get("recommendations", [])

    def _extract_optimizations(self, result: Dict) -> Dict:
        """Extract optimizations from crew results."""
        return result.get("results", {}).get("optimizations", {})

    def _improve_headline(self, headline: str) -> str:
        """Improve ad headline."""
        return f"🚀 {headline} - Limited Time Offer!"

    def _improve_description(self, description: str) -> str:
        """Improve ad description."""
        return f"{description} Act now for exclusive benefits."

    def _suggest_cta(self, content: Dict) -> str:
        """Suggest call-to-action."""
        return "Get Started Today"

    def _improve_targeting(self, targeting: Dict) -> Dict:
        """Improve audience targeting."""
        return {
            **targeting,
            "refined": True,
            "lookalike_audiences": True
        }

    def _allocate_budget(self, context: Dict) -> Dict:
        """Allocate budget across platforms."""
        total = context.get("budget", 10000)
        return {
            "google": total * 0.4,
            "facebook": total * 0.35,
            "linkedin": total * 0.25
        }

    def _platform_strategy(self, context: Dict) -> Dict:
        """Define platform strategy."""
        return {
            "primary": "google",
            "secondary": ["facebook", "linkedin"],
            "experimental": ["tiktok"]
        }

    def _content_strategy(self, context: Dict) -> Dict:
        """Define content strategy."""
        return {
            "themes": ["innovation", "value", "trust"],
            "formats": ["video", "carousel", "static"],
            "frequency": "daily"
        }

    def _create_timeline(self, context: Dict) -> List[Dict]:
        """Create implementation timeline."""
        return [
            {"week": 1, "focus": "Setup and testing"},
            {"week": 2, "focus": "Scale successful campaigns"},
            {"week": 3, "focus": "Optimization"},
            {"week": 4, "focus": "Analysis and reporting"}
        ]

    def _project_outcomes(self, result: Dict) -> Dict:
        """Project expected outcomes."""
        return {
            "expected_roi": 2.5,
            "expected_conversions": 500,
            "confidence_level": "high"
        }

    def _create_implementation_plan(self, result: Dict) -> List[Dict]:
        """Create implementation plan."""
        return [
            {"step": 1, "action": "Launch test campaigns", "duration": "3 days"},
            {"step": 2, "action": "Analyze initial results", "duration": "2 days"},
            {"step": 3, "action": "Scale winning campaigns", "duration": "ongoing"}
        ]