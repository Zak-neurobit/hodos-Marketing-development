"""Analytics and Monitoring Agents Registry.

Registration for performance analytics, attribution analysis, conversion tracking,
and monitoring agents.
"""

from .types import AgentCategory, AgentCapability, AgentDict


def register_analytics_agents() -> AgentDict:
    """Register all analytics and monitoring agents."""
    agents: AgentDict = {}

    # PERFORMANCE ANALYTICS AGENTS
    agents["performance_analyst"] = {
        "name": "Performance Analyst",
        "module": "performance_analyst_agent",
        "class": "PerformanceAnalystAgent",
        "category": AgentCategory.ANALYTICS,
        "capabilities": [AgentCapability.PERFORMANCE_ANALYTICS],
        "description": "Performance analysis and reporting",
        "priority": 2
    }

    agents["marketing_analyst"] = {
        "name": "Marketing Analyst",
        "module": "marketing_analyst_agent",
        "class": "MarketingAnalystAgent",
        "category": AgentCategory.ANALYTICS,
        "capabilities": [AgentCapability.PERFORMANCE_ANALYTICS],
        "description": "Comprehensive marketing analysis",
        "priority": 2
    }

    # ATTRIBUTION AND CONVERSION TRACKING
    agents["attribution_analyst"] = {
        "name": "Attribution Analyst",
        "module": "attribution_analyst_agent",
        "class": "AttributionAnalystAgent",
        "category": AgentCategory.ANALYTICS,
        "capabilities": [AgentCapability.PERFORMANCE_ANALYTICS],
        "description": "Multi-touch attribution analysis",
        "priority": 2
    }

    agents["conversion_tracker"] = {
        "name": "Conversion Tracker",
        "module": "conversion_tracker_agent",
        "class": "ConversionTrackerAgent",
        "category": AgentCategory.ANALYTICS,
        "capabilities": [AgentCapability.PERFORMANCE_ANALYTICS],
        "description": "Conversion tracking and optimization",
        "priority": 2
    }

    # ROI AND OPTIMIZATION ANALYTICS
    agents["roi_maximizer"] = {
        "name": "ROI Maximizer",
        "module": "roi_maximizer_agent",
        "class": "ROIMaximizerAgent",
        "category": AgentCategory.OPTIMIZATION,
        "capabilities": [
            AgentCapability.BUDGET_OPTIMIZATION,
            AgentCapability.PERFORMANCE_ANALYTICS
        ],
        "description": "ROI optimization specialist",
        "priority": 2
    }

    # MONITORING AND SURVEILLANCE AGENTS
    agents["monitoring_interface"] = {
        "name": "Monitoring Interface",
        "module": "monitoring_interface",
        "class": "MonitoringInterface",
        "category": AgentCategory.ANALYTICS,
        "capabilities": [AgentCapability.PERFORMANCE_ANALYTICS],
        "description": "Real-time campaign monitoring",
        "priority": 2
    }

    agents["autonomous_monitoring"] = {
        "name": "Autonomous Monitoring",
        "module": "autonomous_monitoring_interface",
        "class": "AutonomousMonitoringInterface",
        "category": AgentCategory.ANALYTICS,
        "capabilities": [AgentCapability.PERFORMANCE_ANALYTICS],
        "description": "AI-powered autonomous monitoring",
        "priority": 1
    }

    agents["lsa_monitoring"] = {
        "name": "LSA Monitoring Agent",
        "module": "lsa_monitoring_agent",
        "class": "LSAMonitoringAgent",
        "category": AgentCategory.ANALYTICS,
        "capabilities": [AgentCapability.LAW_FIRM_MARKETING],
        "description": "Google Local Service Ads monitoring",
        "priority": 2
    }

    return agents