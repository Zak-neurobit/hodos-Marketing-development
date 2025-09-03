"""Test script for metrics integration with HODOS Marketing agents."""

import asyncio
import logging
from core.metrics import metrics_manager
from core.base_agent_with_metrics import MarketingAgent, PlatformAgent, AnalyticsAgent

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_marketing_agent_metrics():
    """Test marketing agent with metrics integration."""
    logger.info("Testing marketing agent with metrics")
    
    # Create marketing agent
    agent = MarketingAgent(
        name="TestMarketingAgent",
        specialty="Test Marketing Campaigns",
        agent_category="marketing"
    )
    
    # Simulate some business metrics
    agent.record_lead("ppc", "google_ads", "high", 5)
    agent.record_conversion("purchase", "google_ads", "high", 2)
    agent.record_revenue("ppc", "google_ads", 1250.00)
    agent.record_roi("ppc", "google_ads", 150.0)
    
    # Test API call metrics
    agent.record_api_call_metric("google_ads", "/campaigns", 0.5, 200)
    
    logger.info("Marketing agent metrics recorded successfully")


async def test_platform_agent_metrics():
    """Test platform agent with metrics integration."""
    logger.info("Testing platform agent with metrics")
    
    # Create platform agent
    agent = PlatformAgent(
        name="TestFacebookAgent", 
        platform="facebook",
        agent_category="platform_specific"
    )
    
    # Record engagement metrics
    agent.record_engagement("like", "post", 50)
    agent.record_engagement("share", "video", 12)
    agent.record_engagement("comment", "post", 8)
    
    logger.info("Platform agent metrics recorded successfully")


async def test_analytics_agent_metrics():
    """Test analytics agent with metrics integration."""
    logger.info("Testing analytics agent with metrics")
    
    # Create analytics agent
    agent = AnalyticsAgent(
        name="TestAnalyticsAgent",
        analytics_type="performance",
        agent_category="analytics"
    )
    
    # Record data processing metrics
    agent.record_data_processing(1024 * 1024, 2.5)  # 1MB processed in 2.5 seconds
    
    logger.info("Analytics agent metrics recorded successfully")


async def test_metrics_summary():
    """Test metrics summary functionality."""
    logger.info("Getting metrics summary")
    
    summary = metrics_manager.get_agent_summary()
    logger.info(f"Metrics summary: {summary}")
    
    # Get raw metrics data
    metrics_data = metrics_manager.get_metrics_data()
    logger.info(f"Metrics data size: {len(metrics_data)} bytes")


async def main():
    """Run all metrics tests."""
    logger.info("Starting metrics integration tests")
    
    try:
        await test_marketing_agent_metrics()
        await test_platform_agent_metrics()  
        await test_analytics_agent_metrics()
        await test_metrics_summary()
        
        logger.info("All metrics tests completed successfully!")
        
    except Exception as e:
        logger.error(f"Metrics test failed: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())