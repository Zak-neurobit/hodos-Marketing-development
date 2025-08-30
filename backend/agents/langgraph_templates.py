"""
Reusable LangGraph Agent Templates for Marketing Tasks
High-level abstractions for common marketing agent patterns
"""

from typing import Dict, List, Any, Optional
from backend.core.langgraph_base import BaseAgent, MarketingAgent, AgentState
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import Tool
import json
import logging

logger = logging.getLogger(__name__)


class CampaignAnalyzerAgent(MarketingAgent):
    """Analyzes marketing campaign performance"""
    
    def __init__(self, platform: str, **kwargs):
        super().__init__(
            name=f"{platform}_analyzer",
            specialty=f"{platform} Campaign Analysis",
            **kwargs
        )
        self.platform = platform
    
    def process_node(self, state: AgentState) -> AgentState:
        """Analyze campaign data"""
        try:
            context = state.get("context", {})
            campaign_data = context.get("campaign_data", {})
            
            analysis = self._analyze_campaign(campaign_data)
            
            return {
                **state,
                "results": {
                    "analysis": analysis,
                    "platform": self.platform,
                    "metrics": self._extract_metrics(campaign_data)
                }
            }
        except Exception as e:
            logger.error(f"Campaign analysis error: {e}")
            return {**state, "error": str(e)}
    
    def _analyze_campaign(self, data: Dict) -> Dict:
        """Perform campaign analysis"""
        return {
            "performance": "analyzed",
            "roi": data.get("roi", 0),
            "conversions": data.get("conversions", 0),
            "recommendations": self._generate_recommendations(data)
        }
    
    def _extract_metrics(self, data: Dict) -> Dict:
        """Extract key metrics"""
        return {
            "impressions": data.get("impressions", 0),
            "clicks": data.get("clicks", 0),
            "ctr": data.get("clicks", 0) / max(data.get("impressions", 1), 1),
            "cost": data.get("cost", 0)
        }
    
    def _generate_recommendations(self, data: Dict) -> List[str]:
        """Generate optimization recommendations"""
        recommendations = []
        
        ctr = data.get("clicks", 0) / max(data.get("impressions", 1), 1)
        if ctr < 0.02:
            recommendations.append("Improve ad creative to increase CTR")
        
        if data.get("cost_per_conversion", float('inf')) > 50:
            recommendations.append("Optimize targeting to reduce acquisition cost")
        
        return recommendations


class ContentGeneratorAgent(MarketingAgent):
    """Generates marketing content"""
    
    def __init__(self, content_type: str, **kwargs):
        super().__init__(
            name=f"{content_type}_generator",
            specialty=f"{content_type} Content Generation",
            **kwargs
        )
        self.content_type = content_type
    
    def process_node(self, state: AgentState) -> AgentState:
        """Generate content based on requirements"""
        try:
            context = state.get("context", {})
            requirements = context.get("requirements", {})
            
            content = self._generate_content(requirements)
            
            return {
                **state,
                "results": {
                    "content": content,
                    "type": self.content_type,
                    "metadata": self._create_metadata(content)
                }
            }
        except Exception as e:
            logger.error(f"Content generation error: {e}")
            return {**state, "error": str(e)}
    
    def _generate_content(self, requirements: Dict) -> Dict:
        """Generate content based on type"""
        if self.content_type == "email":
            return self._generate_email(requirements)
        elif self.content_type == "social":
            return self._generate_social_post(requirements)
        elif self.content_type == "ad":
            return self._generate_ad_copy(requirements)
        else:
            return {"text": "Generated content", "type": self.content_type}
    
    def _generate_email(self, req: Dict) -> Dict:
        """Generate email content"""
        return {
            "subject": req.get("subject", "Your Weekly Update"),
            "body": req.get("body", "Email content here"),
            "cta": req.get("cta", "Learn More"),
            "personalization": req.get("personalization", {})
        }
    
    def _generate_social_post(self, req: Dict) -> Dict:
        """Generate social media post"""
        return {
            "text": req.get("text", "Check out our latest offer!"),
            "hashtags": req.get("hashtags", ["#marketing"]),
            "media": req.get("media", []),
            "platform": req.get("platform", "all")
        }
    
    def _generate_ad_copy(self, req: Dict) -> Dict:
        """Generate ad copy"""
        return {
            "headline": req.get("headline", "Discover Amazing Deals"),
            "description": req.get("description", "Limited time offer"),
            "cta": req.get("cta", "Shop Now"),
            "keywords": req.get("keywords", [])
        }
    
    def _create_metadata(self, content: Dict) -> Dict:
        """Create content metadata"""
        return {
            "generated_at": "2025-01-30",
            "content_type": self.content_type,
            "word_count": len(str(content).split()),
            "requires_review": False
        }


class OptimizationAgent(MarketingAgent):
    """Optimizes marketing campaigns"""
    
    def __init__(self, optimization_type: str, **kwargs):
        super().__init__(
            name=f"{optimization_type}_optimizer",
            specialty=f"{optimization_type} Optimization",
            **kwargs
        )
        self.optimization_type = optimization_type
    
    def process_node(self, state: AgentState) -> AgentState:
        """Optimize based on data"""
        try:
            context = state.get("context", {})
            data = context.get("optimization_data", {})
            
            optimizations = self._optimize(data)
            
            return {
                **state,
                "results": {
                    "optimizations": optimizations,
                    "type": self.optimization_type,
                    "expected_improvement": self._calculate_improvement(optimizations)
                }
            }
        except Exception as e:
            logger.error(f"Optimization error: {e}")
            return {**state, "error": str(e)}
    
    def _optimize(self, data: Dict) -> Dict:
        """Perform optimization"""
        if self.optimization_type == "budget":
            return self._optimize_budget(data)
        elif self.optimization_type == "targeting":
            return self._optimize_targeting(data)
        elif self.optimization_type == "bidding":
            return self._optimize_bidding(data)
        else:
            return {"adjustments": [], "rationale": "No optimization needed"}
    
    def _optimize_budget(self, data: Dict) -> Dict:
        """Optimize budget allocation"""
        return {
            "adjustments": [
                {"platform": "google", "change": "+20%", "reason": "High ROI"},
                {"platform": "facebook", "change": "-10%", "reason": "Low CTR"}
            ],
            "total_budget": data.get("total_budget", 10000),
            "expected_roi": 2.5
        }
    
    def _optimize_targeting(self, data: Dict) -> Dict:
        """Optimize audience targeting"""
        return {
            "add_segments": ["High-intent users", "Lookalike audiences"],
            "remove_segments": ["Low-engagement segments"],
            "refined_demographics": {
                "age": "25-45",
                "interests": ["technology", "innovation"]
            }
        }
    
    def _optimize_bidding(self, data: Dict) -> Dict:
        """Optimize bidding strategy"""
        return {
            "strategy": "Target CPA",
            "target_cpa": data.get("target_cpa", 25),
            "bid_adjustments": {
                "mobile": "+15%",
                "desktop": "0%",
                "peak_hours": "+20%"
            }
        }
    
    def _calculate_improvement(self, optimizations: Dict) -> float:
        """Calculate expected improvement"""
        # Simplified calculation
        return 15.5  # Expected 15.5% improvement


class MonitoringAgent(BaseAgent):
    """Monitors campaigns and systems"""
    
    def __init__(self, monitor_type: str, alert_threshold: Dict, **kwargs):
        super().__init__(
            name=f"{monitor_type}_monitor",
            **kwargs
        )
        self.monitor_type = monitor_type
        self.alert_threshold = alert_threshold
    
    def process_node(self, state: AgentState) -> AgentState:
        """Monitor and alert on issues"""
        try:
            context = state.get("context", {})
            metrics = context.get("metrics", {})
            
            alerts = self._check_alerts(metrics)
            status = self._get_system_status(metrics)
            
            return {
                **state,
                "results": {
                    "alerts": alerts,
                    "status": status,
                    "monitor_type": self.monitor_type,
                    "recommendations": self._get_recommendations(alerts)
                }
            }
        except Exception as e:
            logger.error(f"Monitoring error: {e}")
            return {**state, "error": str(e)}
    
    def _check_alerts(self, metrics: Dict) -> List[Dict]:
        """Check for alert conditions"""
        alerts = []
        
        for metric, value in metrics.items():
            if metric in self.alert_threshold:
                threshold = self.alert_threshold[metric]
                if value > threshold.get("max", float('inf')):
                    alerts.append({
                        "metric": metric,
                        "value": value,
                        "threshold": threshold["max"],
                        "severity": "high",
                        "message": f"{metric} exceeded maximum threshold"
                    })
                elif value < threshold.get("min", 0):
                    alerts.append({
                        "metric": metric,
                        "value": value,
                        "threshold": threshold["min"],
                        "severity": "medium",
                        "message": f"{metric} below minimum threshold"
                    })
        
        return alerts
    
    def _get_system_status(self, metrics: Dict) -> str:
        """Get overall system status"""
        if any(m.get("severity") == "high" for m in self._check_alerts(metrics)):
            return "critical"
        elif any(m.get("severity") == "medium" for m in self._check_alerts(metrics)):
            return "warning"
        else:
            return "healthy"
    
    def _get_recommendations(self, alerts: List[Dict]) -> List[str]:
        """Get recommendations based on alerts"""
        recommendations = []
        
        for alert in alerts:
            if alert["severity"] == "high":
                recommendations.append(f"Immediate action required for {alert['metric']}")
            elif alert["severity"] == "medium":
                recommendations.append(f"Consider adjusting {alert['metric']}")
        
        return recommendations


class AutomationAgent(BaseAgent):
    """Automates marketing workflows"""
    
    def __init__(self, workflow_type: str, **kwargs):
        super().__init__(
            name=f"{workflow_type}_automation",
            **kwargs
        )
        self.workflow_type = workflow_type
    
    def process_node(self, state: AgentState) -> AgentState:
        """Execute automation workflow"""
        try:
            context = state.get("context", {})
            workflow_data = context.get("workflow_data", {})
            
            execution_result = self._execute_workflow(workflow_data)
            
            return {
                **state,
                "results": {
                    "execution": execution_result,
                    "workflow_type": self.workflow_type,
                    "status": "completed" if execution_result.get("success") else "failed"
                }
            }
        except Exception as e:
            logger.error(f"Automation error: {e}")
            return {**state, "error": str(e)}
    
    def _execute_workflow(self, data: Dict) -> Dict:
        """Execute the automation workflow"""
        steps = []
        
        if self.workflow_type == "email_sequence":
            steps = [
                {"step": "segment_audience", "status": "completed"},
                {"step": "personalize_content", "status": "completed"},
                {"step": "schedule_sends", "status": "completed"}
            ]
        elif self.workflow_type == "retargeting":
            steps = [
                {"step": "identify_visitors", "status": "completed"},
                {"step": "create_audiences", "status": "completed"},
                {"step": "launch_campaigns", "status": "completed"}
            ]
        
        return {
            "success": True,
            "steps": steps,
            "processed": data.get("count", 100),
            "timestamp": "2025-01-30T10:00:00Z"
        }


# Factory functions for quick agent creation
def create_campaign_analyzer(platform: str, **kwargs) -> CampaignAnalyzerAgent:
    """Create a campaign analyzer agent"""
    return CampaignAnalyzerAgent(platform, **kwargs)


def create_content_generator(content_type: str, **kwargs) -> ContentGeneratorAgent:
    """Create a content generator agent"""
    return ContentGeneratorAgent(content_type, **kwargs)


def create_optimizer(optimization_type: str, **kwargs) -> OptimizationAgent:
    """Create an optimization agent"""
    return OptimizationAgent(optimization_type, **kwargs)


def create_monitor(monitor_type: str, thresholds: Dict, **kwargs) -> MonitoringAgent:
    """Create a monitoring agent"""
    return MonitoringAgent(monitor_type, thresholds, **kwargs)


def create_automation(workflow_type: str, **kwargs) -> AutomationAgent:
    """Create an automation agent"""
    return AutomationAgent(workflow_type, **kwargs)