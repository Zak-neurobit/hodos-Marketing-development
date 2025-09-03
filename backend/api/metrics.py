"""Prometheus Metrics API Endpoint for HODOS Marketing Platform.

Provides /metrics endpoint for Prometheus scraping with comprehensive
metrics from all 48+ AI agents including execution time, business metrics,
and system health data.
"""

import logging
from typing import Dict, Any, List
from fastapi import APIRouter, Response, HTTPException, Depends
from fastapi.responses import PlainTextResponse
from prometheus_client import CONTENT_TYPE_LATEST

from ..core.metrics import metrics_manager, REGISTRY
from ..core.database import get_db
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/metrics", tags=["metrics"])


@router.get("/", response_class=PlainTextResponse)
async def get_metrics():
    """Prometheus metrics endpoint.
    
    Returns all collected metrics in Prometheus format for scraping.
    This endpoint should be called by Prometheus to collect metrics.
    
    Returns:
        Plain text metrics in Prometheus exposition format
    """
    try:
        # Get metrics data from the metrics manager
        metrics_data = metrics_manager.get_metrics_data()
        
        # Return metrics with proper content type
        return Response(
            content=metrics_data.decode('utf-8'),
            media_type=CONTENT_TYPE_LATEST
        )
        
    except Exception as e:
        logger.error(f"Error generating metrics: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate metrics")


@router.get("/health")
async def metrics_health():
    """Health check endpoint for metrics system.
    
    Returns:
        Health status of metrics collection system
    """
    try:
        # Check if metrics system is working
        agent_summary = metrics_manager.get_agent_summary()
        
        # Basic health checks
        health_status = {
            "status": "healthy",
            "metrics_system": "operational",
            "registered_agents": agent_summary["registered_agents"],
            "active_agents": agent_summary["active_agents"],
            "agent_categories": len(agent_summary["categories"]),
            "registry_available": REGISTRY is not None,
        }
        
        # Check if we have any registered agents
        if agent_summary["registered_agents"] == 0:
            health_status["status"] = "warning"
            health_status["message"] = "No agents registered with metrics system"
        
        return health_status
        
    except Exception as e:
        logger.error(f"Metrics health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "metrics_system": "failed"
        }


@router.get("/summary")
async def get_metrics_summary():
    """Get high-level metrics summary.
    
    Returns:
        Summary of key metrics and agent status
    """
    try:
        agent_summary = metrics_manager.get_agent_summary()
        
        # Add additional summary information
        summary = {
            "agent_metrics": agent_summary,
            "system_info": {
                "platform": "HODOS Marketing",
                "version": "1.0.0",
                "metrics_enabled": True,
                "prometheus_endpoint": "/metrics/",
            },
            "available_metrics": {
                "agent_execution_time": "Histogram of agent execution times",
                "agent_executions_total": "Counter of total agent executions",
                "active_agents": "Gauge of currently active agents",
                "agent_memory_usage": "Gauge of agent memory usage",
                "external_api_calls": "Counter of external API calls",
                "api_response_time": "Histogram of API response times",
                "leads_generated": "Counter of leads generated",
                "conversions": "Counter of conversions",
                "revenue_generated": "Counter of revenue generated",
                "roi_percentage": "Histogram of ROI percentages",
                "system_cpu_usage": "Gauge of system CPU usage",
                "system_memory_usage": "Gauge of system memory usage",
                "agent_errors": "Counter of agent errors"
            }
        }
        
        return summary
        
    except Exception as e:
        logger.error(f"Error generating metrics summary: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate metrics summary")


@router.get("/agents")
async def get_agent_metrics():
    """Get detailed metrics for all registered agents.
    
    Returns:
        Detailed metrics breakdown by agent
    """
    try:
        agent_summary = metrics_manager.get_agent_summary()
        
        # Get additional agent details
        agent_metrics = {
            "total_registered": agent_summary["registered_agents"],
            "currently_active": agent_summary["active_agents"],
            "active_agents": agent_summary["active_agent_list"],
            "categories": agent_summary["categories"],
            "agents_by_category": {},
        }
        
        # Group agents by category (this would be enhanced with actual agent data)
        for category in agent_summary["categories"]:
            agent_metrics["agents_by_category"][category] = {
                "count": 0,  # Would be calculated from actual agent registrations
                "active": 0,  # Would be calculated from active agents
            }
        
        return agent_metrics
        
    except Exception as e:
        logger.error(f"Error getting agent metrics: {e}")
        raise HTTPException(status_code=500, detail="Failed to get agent metrics")


@router.post("/register-agent")
async def register_agent_for_metrics(agent_data: Dict[str, Any]):
    """Register an agent with the metrics system.
    
    Args:
        agent_data: Agent registration data
        
    Returns:
        Registration confirmation
    """
    try:
        agent_name = agent_data.get("name")
        agent_category = agent_data.get("category", "unknown")
        
        if not agent_name:
            raise HTTPException(status_code=400, detail="Agent name is required")
        
        # Register agent with metrics manager
        metrics_manager.register_agent(agent_name, agent_category)
        
        logger.info(f"Registered agent {agent_name} with category {agent_category}")
        
        return {
            "status": "success",
            "message": f"Agent {agent_name} registered successfully",
            "agent_name": agent_name,
            "agent_category": agent_category
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error registering agent: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to register agent: {str(e)}")


@router.get("/business-metrics")
async def get_business_metrics():
    """Get business-specific metrics summary.
    
    Returns:
        Summary of business metrics like leads, conversions, revenue
    """
    try:
        # This would typically query the metrics registry for current values
        # For now, return a structure showing what's available
        
        business_metrics = {
            "leads": {
                "total": "Total leads generated across all campaigns",
                "by_platform": "Leads broken down by platform",
                "by_campaign_type": "Leads broken down by campaign type",
                "by_quality": "Leads broken down by quality score"
            },
            "conversions": {
                "total": "Total conversions across all campaigns",
                "by_platform": "Conversions broken down by platform",
                "by_type": "Conversions broken down by type",
                "by_value_tier": "Conversions broken down by value tier"
            },
            "revenue": {
                "total": "Total revenue generated",
                "by_platform": "Revenue broken down by platform",
                "by_campaign_type": "Revenue broken down by campaign type"
            },
            "roi": {
                "distribution": "ROI percentage distribution",
                "by_platform": "ROI broken down by platform",
                "by_campaign_type": "ROI broken down by campaign type"
            },
            "costs": {
                "advertising_spend": "Total advertising spend",
                "by_platform": "Spend broken down by platform",
                "by_campaign_type": "Spend broken down by campaign type"
            }
        }
        
        return {
            "business_metrics_available": business_metrics,
            "note": "Use /metrics endpoint for actual Prometheus metrics data"
        }
        
    except Exception as e:
        logger.error(f"Error getting business metrics: {e}")
        raise HTTPException(status_code=500, detail="Failed to get business metrics")


@router.get("/platform-metrics")
async def get_platform_metrics():
    """Get platform-specific metrics summary.
    
    Returns:
        Summary of platform-specific metrics
    """
    try:
        platform_metrics = {
            "social_media": {
                "engagement_total": "Total social media engagement actions",
                "supported_platforms": ["facebook", "instagram", "twitter", "linkedin", "tiktok", "youtube", "pinterest"],
                "engagement_types": ["like", "share", "comment", "click", "view", "follow"],
                "content_types": ["post", "video", "story", "reel", "carousel"]
            },
            "email_marketing": {
                "actions_total": "Total email marketing actions",
                "action_types": ["sent", "delivered", "opened", "clicked", "bounced", "unsubscribed"],
                "campaign_types": ["newsletter", "promotional", "welcome", "abandoned_cart", "re_engagement"]
            },
            "seo": {
                "rankings": "SEO ranking positions for keywords",
                "search_engines": ["google", "bing", "yahoo"],
                "tracking": "keyword_position_changes"
            },
            "advertising": {
                "platforms": ["google_ads", "facebook_ads", "linkedin_ads", "twitter_ads", "tiktok_ads"],
                "metrics": ["impressions", "clicks", "conversions", "spend", "ctr", "cpc", "cpa"]
            }
        }
        
        return {
            "platform_metrics_available": platform_metrics,
            "note": "Use /metrics endpoint for actual Prometheus metrics data"
        }
        
    except Exception as e:
        logger.error(f"Error getting platform metrics: {e}")
        raise HTTPException(status_code=500, detail="Failed to get platform metrics")


@router.get("/system-metrics")
async def get_system_metrics():
    """Get system health and resource metrics.
    
    Returns:
        Current system metrics
    """
    try:
        # Update system metrics
        metrics_manager.update_system_metrics()
        
        system_info = {
            "cpu_usage": "Current system CPU usage percentage",
            "memory_usage": {
                "total": "Total system memory",
                "used": "Used system memory",
                "available": "Available system memory"
            },
            "database_connections": "Active database connection pool status",
            "agent_performance": {
                "active_agents": "Currently active agents",
                "total_executions": "Total agent executions",
                "error_rate": "Agent execution error rate",
                "average_execution_time": "Average agent execution time"
            },
            "api_performance": {
                "external_calls": "Total external API calls",
                "average_response_time": "Average API response time",
                "rate_limit_hits": "API rate limit violations"
            }
        }
        
        return {
            "system_metrics_available": system_info,
            "status": "metrics_updated",
            "note": "Use /metrics endpoint for actual Prometheus metrics data"
        }
        
    except Exception as e:
        logger.error(f"Error getting system metrics: {e}")
        raise HTTPException(status_code=500, detail="Failed to get system metrics")


# Additional utility endpoints for debugging and monitoring

@router.get("/debug/registry")
async def debug_registry_info():
    """Debug endpoint to inspect metrics registry.
    
    Returns:
        Information about the metrics registry for debugging
    """
    try:
        # Get registry information for debugging
        registry_info = {
            "registry_type": str(type(REGISTRY)),
            "collector_count": len(list(REGISTRY._collector_to_names.keys())) if hasattr(REGISTRY, '_collector_to_names') else "unknown",
            "metrics_manager_initialized": metrics_manager is not None,
            "agent_summary": metrics_manager.get_agent_summary()
        }
        
        return {
            "debug_info": registry_info,
            "warning": "This is a debug endpoint and should not be used in production"
        }
        
    except Exception as e:
        logger.error(f"Error getting registry debug info: {e}")
        raise HTTPException(status_code=500, detail="Failed to get registry info")


# Configuration for the router
def configure_metrics_api():
    """Configure the metrics API with any necessary setup."""
    logger.info("Configuring metrics API endpoints")
    
    # Any additional setup can go here
    # For example, scheduling background tasks, etc.
    
    return router