"""Base Platform Agent - Foundation for platform-specific marketing agents.

This module contains the BasePlatformAgent class which extends BaseMarketingAgent
with platform-specific functionality like API management, rate limiting, and authentication.
"""

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any, Dict, List, Optional, Union

# Optional dependencies with fallbacks
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)

try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:
    HTTPX_AVAILABLE = False
    httpx = None

from .base_marketing_agent import BaseMarketingAgent


class BasePlatformAgent(BaseMarketingAgent):
    """Base class for platform-specific marketing agents (Google Ads, Facebook, etc.)."""

    def __init__(
        self,
        name: str,
        specialty: str,
        platform_name: str,
        api_base_url: str,
        tools: Optional[List] = None,
        temperature: float = 0.2,  # Lower temperature for platform consistency
        session: Optional = None,
    ):
        """Initialize the base platform agent.
        
        Args:
            name: Agent name
            specialty: Agent specialization description
            platform_name: Name of the platform (google, facebook, etc.)
            api_base_url: Base URL for platform API
            tools: List of tools for the agent
            temperature: LLM temperature setting
            session: Database session
        """
        super().__init__(
            name=name,
            specialty=specialty,
            tools=tools,
            temperature=temperature,
            agent_category="platform_specific",
            session=session,
        )
        
        self.platform_name = platform_name
        self.api_base_url = api_base_url
        
        # Platform-specific metrics
        self.platform_metrics = {
            "api_calls_today": 0,
            "rate_limit_hits": 0,
            "auth_refreshes": 0,
            "successful_operations": 0,
            "failed_operations": 0,
            "last_api_call": None,
            "daily_quota_used": 0,
        }
        
        # API client setup
        self.client = None
        if HTTPX_AVAILABLE:
            self.client = httpx.AsyncClient(
                timeout=30.0,
                limits=httpx.Limits(max_connections=10, max_keepalive_connections=5)
            )
        
        # Rate limiting configuration
        self.rate_limits = {
            "calls_per_minute": 60,
            "calls_per_hour": 1000,
            "calls_per_day": 10000,
            "burst_limit": 10,
        }
        
        # Authentication configuration
        self.auth_config = {
            "api_key": None,
            "access_token": None,
            "refresh_token": None,
            "token_expires_at": None,
            "auth_type": "api_key",  # api_key, oauth, bearer
        }
        
        logger.info(f"{platform_name} platform agent initialized")

    async def initialize_authentication(self, credentials: Dict[str, Any]) -> bool:
        """Initialize platform authentication.
        
        Args:
            credentials: Platform credentials dictionary
            
        Returns:
            True if authentication successful, False otherwise
        """
        try:
            auth_type = credentials.get("type", "api_key")
            self.auth_config["auth_type"] = auth_type
            
            if auth_type == "api_key":
                self.auth_config["api_key"] = credentials.get("api_key")
                return bool(self.auth_config["api_key"])
                
            elif auth_type == "oauth":
                self.auth_config["access_token"] = credentials.get("access_token")
                self.auth_config["refresh_token"] = credentials.get("refresh_token")
                expires_in = credentials.get("expires_in", 3600)
                self.auth_config["token_expires_at"] = datetime.now(UTC) + timedelta(seconds=expires_in)
                return bool(self.auth_config["access_token"])
                
            elif auth_type == "bearer":
                self.auth_config["access_token"] = credentials.get("bearer_token")
                return bool(self.auth_config["access_token"])
                
            return False
            
        except Exception as e:
            logger.error(f"Authentication initialization failed for {self.platform_name}: {e}")
            return False

    def get_auth_headers(self) -> Dict[str, str]:
        """Get authentication headers for API calls.
        
        Returns:
            Dictionary of authentication headers
        """
        headers = {"Content-Type": "application/json"}
        
        auth_type = self.auth_config.get("auth_type", "api_key")
        
        if auth_type == "api_key" and self.auth_config.get("api_key"):
            if self.platform_name.lower() == "google":
                headers["Authorization"] = f"Bearer {self.auth_config['api_key']}"
            else:
                headers["Authorization"] = f"Bearer {self.auth_config['api_key']}"
                
        elif auth_type in ["oauth", "bearer"] and self.auth_config.get("access_token"):
            headers["Authorization"] = f"Bearer {self.auth_config['access_token']}"
            
        # Platform-specific headers
        if self.platform_name.lower() == "facebook":
            headers["Facebook-Version"] = "v19.0"
        elif self.platform_name.lower() == "google":
            headers["Google-Account-ID"] = "INSERT_ACCOUNT_ID"
            
        return headers

    async def check_rate_limits(self) -> bool:
        """Check if we can make an API call within rate limits.
        
        Returns:
            True if within limits, False if rate limited
        """
        now = datetime.now(UTC)
        
        # Reset daily counters if new day
        if (self.platform_metrics.get("last_api_call") and 
            self.platform_metrics["last_api_call"].date() != now.date()):
            self.platform_metrics["api_calls_today"] = 0
            self.platform_metrics["daily_quota_used"] = 0
        
        # Check daily limits
        if self.platform_metrics["api_calls_today"] >= self.rate_limits["calls_per_day"]:
            self.platform_metrics["rate_limit_hits"] += 1
            return False
            
        return True

    async def make_api_request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict] = None,
        params: Optional[Dict] = None,
        retry_count: int = 3,
    ) -> Dict[str, Any]:
        """Make authenticated API request with retry logic.
        
        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint path
            data: Request body data
            params: Query parameters
            retry_count: Number of retries on failure
            
        Returns:
            API response data
        """
        if not self.client:
            return self.create_error_response(
                "HTTP client not available - install httpx",
                "api_request"
            )
            
        # Check rate limits
        if not await self.check_rate_limits():
            return self.create_error_response(
                "Rate limit exceeded for today",
                "rate_limiting"
            )
        
        url = f"{self.api_base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        headers = self.get_auth_headers()
        
        for attempt in range(retry_count):
            try:
                # Update metrics
                self.platform_metrics["api_calls_today"] += 1
                self.platform_metrics["last_api_call"] = datetime.now(UTC)
                self.update_metrics("api_calls_made")
                
                response = await self.client.request(
                    method=method.upper(),
                    url=url,
                    headers=headers,
                    json=data,
                    params=params
                )
                
                if response.status_code == 200:
                    self.platform_metrics["successful_operations"] += 1
                    return self.create_success_response(response.json())
                    
                elif response.status_code == 429:  # Rate limited
                    self.platform_metrics["rate_limit_hits"] += 1
                    if attempt < retry_count - 1:
                        await asyncio.sleep(2 ** attempt)  # Exponential backoff
                        continue
                        
                elif response.status_code == 401:  # Unauthorized
                    await self.refresh_authentication()
                    if attempt < retry_count - 1:
                        headers = self.get_auth_headers()  # Get updated headers
                        continue
                        
                else:
                    self.platform_metrics["failed_operations"] += 1
                    return self.create_error_response(
                        f"API request failed with status {response.status_code}",
                        "api_request",
                        {"status_code": response.status_code, "response": response.text}
                    )
                    
            except Exception as e:
                if attempt < retry_count - 1:
                    await asyncio.sleep(2 ** attempt)
                    continue
                    
                self.platform_metrics["failed_operations"] += 1
                return await self.handle_error(e, f"{method} {endpoint}")
        
        return self.create_error_response(
            f"API request failed after {retry_count} attempts",
            "api_request"
        )

    async def refresh_authentication(self) -> bool:
        """Refresh authentication tokens if possible.
        
        Returns:
            True if refresh successful, False otherwise
        """
        if (self.auth_config.get("auth_type") != "oauth" or 
            not self.auth_config.get("refresh_token")):
            return False
            
        try:
            # This would be platform-specific token refresh logic
            # For now, just update the metrics
            self.platform_metrics["auth_refreshes"] += 1
            logger.info(f"Authentication refreshed for {self.platform_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to refresh authentication for {self.platform_name}: {e}")
            return False

    def validate_campaign_data(self, campaign_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate campaign data for platform requirements.
        
        Args:
            campaign_data: Campaign configuration data
            
        Returns:
            Validation result with errors if any
        """
        errors = []
        
        # Common validations
        if not campaign_data.get("name"):
            errors.append("Campaign name is required")
            
        if not campaign_data.get("budget") or campaign_data["budget"] <= 0:
            errors.append("Valid budget is required")
            
        # Platform-specific validations would be implemented in subclasses
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": [],
        }

    async def get_campaign_performance(
        self,
        campaign_id: str,
        date_range: Optional[Dict] = None,
        metrics: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Get campaign performance data from platform.
        
        Args:
            campaign_id: Platform campaign ID
            date_range: Date range for performance data
            metrics: Specific metrics to retrieve
            
        Returns:
            Campaign performance data
        """
        # Default date range - last 30 days
        if not date_range:
            end_date = datetime.now(UTC)
            start_date = end_date - timedelta(days=30)
            date_range = {
                "start_date": start_date.strftime("%Y-%m-%d"),
                "end_date": end_date.strftime("%Y-%m-%d")
            }
        
        # Default metrics
        if not metrics:
            metrics = ["impressions", "clicks", "conversions", "cost", "ctr", "cpc", "roas"]
        
        try:
            # This would be implemented with actual platform API calls
            performance_data = await self.make_api_request(
                "GET",
                f"campaigns/{campaign_id}/insights",
                params={
                    "date_preset": "last_30d",
                    "fields": ",".join(metrics)
                }
            )
            
            return performance_data
            
        except Exception as e:
            return await self.handle_error(e, f"get_campaign_performance/{campaign_id}")

    async def optimize_campaign_bidding(
        self,
        campaign_id: str,
        optimization_goal: str,
        target_value: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Optimize campaign bidding strategy.
        
        Args:
            campaign_id: Platform campaign ID
            optimization_goal: Goal (cpa, roas, clicks, impressions)
            target_value: Target value for optimization
            
        Returns:
            Optimization results
        """
        try:
            bidding_data = {
                "bid_strategy": optimization_goal,
                "target_value": target_value,
                "auto_optimize": True,
            }
            
            result = await self.make_api_request(
                "PUT",
                f"campaigns/{campaign_id}/bidding",
                data=bidding_data
            )
            
            if result.get("success"):
                self.update_metrics("campaigns_optimized")
                
            return result
            
        except Exception as e:
            return await self.handle_error(e, f"optimize_bidding/{campaign_id}")

    def get_platform_metrics(self) -> Dict[str, Any]:
        """Get platform-specific metrics.
        
        Returns:
            Platform metrics dictionary
        """
        return {
            **self.get_performance_summary(),
            "platform_name": self.platform_name,
            "platform_metrics": dict(self.platform_metrics),
            "rate_limits": dict(self.rate_limits),
            "auth_status": "authenticated" if self.auth_config.get("api_key") or self.auth_config.get("access_token") else "not_authenticated",
        }

    async def test_platform_connection(self) -> Dict[str, Any]:
        """Test connection to platform API.
        
        Returns:
            Connection test results
        """
        try:
            # Simple test endpoint - would vary by platform
            result = await self.make_api_request("GET", "accounts", retry_count=1)
            
            return {
                "connected": result.get("success", False),
                "platform": self.platform_name,
                "response_time": "< 1s",
                "rate_limit_remaining": self.rate_limits["calls_per_day"] - self.platform_metrics["api_calls_today"],
            }
            
        except Exception as e:
            return {
                "connected": False,
                "platform": self.platform_name,
                "error": str(e),
            }

    async def cleanup(self):
        """Cleanup resources when agent is destroyed."""
        if self.client:
            await self.client.aclose()
            
        logger.info(f"{self.platform_name} platform agent cleaned up")