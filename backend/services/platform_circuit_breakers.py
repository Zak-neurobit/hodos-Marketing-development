"""Platform-Specific Circuit Breakers.

Circuit breaker implementations tailored for specific advertising platforms
and external services with platform-specific error handling, rate limiting,
and quota management.
"""

import asyncio
from typing import Any, Dict, Optional, List, Union
from datetime import datetime, UTC, timedelta
from dataclasses import dataclass
import json
import time
from enum import Enum

from services.external_apis import CircuitBreakerHTTPClient, APIResponse
from core.circuit_breaker import CircuitBreakerConfig, CircuitBreakerOpenException
from core.circuit_config import (
    get_google_ads_config,
    get_facebook_ads_config,
    get_ghl_config,
    get_email_config,
    get_sms_config,
)
from core.config import settings
from core.monitoring import logger, log_alert


class PlatformError(Exception):
    """Base platform error."""
    pass


class QuotaExceededError(PlatformError):
    """Quota exceeded error."""
    pass


class RateLimitError(PlatformError):
    """Rate limit error."""
    pass


class AuthenticationError(PlatformError):
    """Authentication error."""
    pass


@dataclass
class PlatformQuota:
    """Platform quota information."""
    requests_per_day: Optional[int] = None
    requests_per_hour: Optional[int] = None
    requests_per_minute: Optional[int] = None
    current_usage: int = 0
    reset_time: Optional[datetime] = None
    quota_user: Optional[str] = None


class GoogleAdsCircuitBreaker(CircuitBreakerHTTPClient):
    """Circuit breaker specifically designed for Google Ads API."""
    
    def __init__(self):
        super().__init__("google_ads_api", "https://googleads.googleapis.com")
        
        self.quota = PlatformQuota(
            requests_per_day=50000,  # Standard quota
            requests_per_hour=2000,
            current_usage=0,
        )
        
        # Google Ads specific error codes that should trigger circuit breaker
        self.circuit_breaker_errors = {
            "QUOTA_ERROR",
            "RATE_EXCEEDED", 
            "INTERNAL_ERROR",
            "REQUEST_ERROR",
            "AUTHENTICATION_ERROR",
        }
        
        # Error codes that should NOT trigger circuit breaker
        self.non_circuit_errors = {
            "AUTHORIZATION_ERROR",  # Wrong permissions
            "FIELD_ERROR",          # Invalid field
            "MUTATE_ERROR",         # Business logic error
            "QUERY_ERROR",          # Invalid query
        }
        
        # Set up health check
        self.set_health_check("/v14/customers:searchAccessibleCustomers", 200)
        
        logger.info("Initialized Google Ads circuit breaker")
    
    async def make_ads_request(
        self,
        endpoint: str,
        method: str = "POST",
        data: Optional[Dict] = None,
        customer_id: Optional[str] = None,
        **kwargs
    ) -> APIResponse:
        """Make Google Ads API request with specialized error handling."""
        
        # Check quota before making request
        if self._is_quota_exceeded():
            logger.warning("Google Ads quota exceeded, blocking request")
            return APIResponse(
                success=False,
                error="Google Ads quota exceeded",
                circuit_breaker_used=True,
            )
        
        headers = {
            "Content-Type": "application/json",
            "developer-token": settings.GOOGLE_ADS_DEVELOPER_TOKEN,
        }
        
        if customer_id:
            headers["login-customer-id"] = customer_id
        
        response = await self.request(
            method=method,
            url=endpoint,
            headers=headers,
            json_data=data,
            **kwargs
        )
        
        # Update quota usage
        self.quota.current_usage += 1
        
        # Parse Google Ads specific errors
        if not response.success and response.data:
            try:
                error_data = json.loads(response.data) if isinstance(response.data, str) else response.data
                await self._handle_google_ads_error(error_data, response)
            except (json.JSONDecodeError, KeyError):
                logger.warning("Could not parse Google Ads error response")
        
        return response
    
    async def _handle_google_ads_error(self, error_data: Dict, response: APIResponse):
        """Handle Google Ads specific errors."""
        if "error" in error_data:
            error = error_data["error"]
            error_code = error.get("code")
            error_message = error.get("message", "")
            
            # Handle quota errors
            if "quota" in error_message.lower() or error_code == 429:
                await self._handle_quota_error(error_data)
                raise QuotaExceededError(f"Google Ads quota exceeded: {error_message}")
            
            # Handle rate limit errors
            if "rate limit" in error_message.lower() or "too many requests" in error_message.lower():
                await self._handle_rate_limit_error(error_data)
                raise RateLimitError(f"Google Ads rate limit exceeded: {error_message}")
            
            # Handle authentication errors
            if error_code in [401, 403]:
                raise AuthenticationError(f"Google Ads authentication error: {error_message}")
            
            # Check if error should trigger circuit breaker
            if any(cb_error in error_message for cb_error in self.circuit_breaker_errors):
                logger.warning(
                    f"Google Ads error triggering circuit breaker: {error_message}",
                    extra={"error_code": error_code, "error_data": error_data}
                )
                # Let the circuit breaker handle this as a failure
                raise Exception(f"Google Ads API error: {error_message}")
    
    async def _handle_quota_error(self, error_data: Dict):
        """Handle quota exceeded error."""
        self.quota.reset_time = datetime.now(UTC) + timedelta(hours=1)  # Reset in 1 hour
        
        log_alert(
            alert_type="google_ads_quota_exceeded",
            message="Google Ads API quota exceeded",
            severity="warning",
            metadata={
                "quota_usage": self.quota.current_usage,
                "reset_time": self.quota.reset_time.isoformat(),
                "error_data": error_data,
            }
        )
    
    async def _handle_rate_limit_error(self, error_data: Dict):
        """Handle rate limit error."""
        # Force circuit breaker open for rate limits
        await self.circuit_breaker.force_open()
        
        log_alert(
            alert_type="google_ads_rate_limit",
            message="Google Ads API rate limit exceeded, circuit breaker forced open",
            severity="warning",
            metadata={"error_data": error_data}
        )
    
    def _is_quota_exceeded(self) -> bool:
        """Check if quota is exceeded."""
        if self.quota.reset_time and datetime.now(UTC) > self.quota.reset_time:
            self.quota.current_usage = 0
            self.quota.reset_time = None
        
        return (
            self.quota.requests_per_hour and 
            self.quota.current_usage >= self.quota.requests_per_hour
        )
    
    async def search_campaigns(self, customer_id: str, query: str) -> APIResponse:
        """Search campaigns with circuit breaker protection."""
        return await self.make_ads_request(
            f"/v14/customers/{customer_id}/googleAds:search",
            method="POST",
            data={"query": query},
            customer_id=customer_id,
        )
    
    async def get_campaign_performance(self, customer_id: str, campaign_id: str) -> APIResponse:
        """Get campaign performance with circuit breaker protection."""
        query = f"""
        SELECT 
            campaign.id,
            campaign.name,
            campaign.status,
            metrics.impressions,
            metrics.clicks,
            metrics.cost_micros,
            metrics.conversions
        FROM campaign 
        WHERE campaign.id = {campaign_id}
        """
        
        return await self.search_campaigns(customer_id, query)


class FacebookAdsCircuitBreaker(CircuitBreakerHTTPClient):
    """Circuit breaker specifically designed for Facebook Marketing API."""
    
    def __init__(self):
        super().__init__("facebook_marketing_api", "https://graph.facebook.com")
        
        self.quota = PlatformQuota(
            requests_per_hour=200,  # App-level rate limit
            current_usage=0,
        )
        
        # Facebook specific error codes
        self.circuit_breaker_errors = {
            1,     # API Unknown
            2,     # API Service 
            17,    # API User Too Many Calls
            32,    # API Page Permission
            341,   # Application limit reached
            368,   # Temporarily blocked for policies violations
            613,   # Calls to this api have exceeded the rate limit
        }
        
        # Set up health check
        self.set_health_check("/v18.0/me?fields=id", 200)
        
        logger.info("Initialized Facebook Ads circuit breaker")
    
    async def make_facebook_request(
        self,
        endpoint: str,
        method: str = "GET",
        params: Optional[Dict] = None,
        data: Optional[Dict] = None,
        access_token: Optional[str] = None,
        **kwargs
    ) -> APIResponse:
        """Make Facebook API request with specialized error handling."""
        
        # Check rate limits
        if self._is_rate_limited():
            logger.warning("Facebook API rate limited, blocking request")
            return APIResponse(
                success=False,
                error="Facebook API rate limit exceeded",
                circuit_breaker_used=True,
            )
        
        # Prepare parameters
        if not params:
            params = {}
        
        if access_token:
            params["access_token"] = access_token
        elif settings.FACEBOOK_APP_SECRET:  # Use app token as fallback
            params["access_token"] = f"{settings.FACEBOOK_APP_ID}|{settings.FACEBOOK_APP_SECRET}"
        
        response = await self.request(
            method=method,
            url=endpoint,
            params=params,
            json_data=data,
            **kwargs
        )
        
        # Update rate limit usage
        self.quota.current_usage += 1
        
        # Parse Facebook specific errors
        if not response.success and response.data:
            try:
                error_data = json.loads(response.data) if isinstance(response.data, str) else response.data
                await self._handle_facebook_error(error_data, response)
            except (json.JSONDecodeError, KeyError):
                logger.warning("Could not parse Facebook error response")
        
        return response
    
    async def _handle_facebook_error(self, error_data: Dict, response: APIResponse):
        """Handle Facebook specific errors."""
        if "error" in error_data:
            error = error_data["error"]
            error_code = error.get("code")
            error_type = error.get("type", "")
            error_message = error.get("message", "")
            
            logger.warning(
                f"Facebook API error: {error_message}",
                extra={
                    "error_code": error_code,
                    "error_type": error_type,
                    "error_data": error_data
                }
            )
            
            # Handle rate limiting
            if error_code in [17, 613, 341]:  # Rate limit errors
                await self._handle_rate_limit_error(error_data)
                raise RateLimitError(f"Facebook API rate limit: {error_message}")
            
            # Handle authentication errors
            if error_code in [190, 102, 104]:  # Auth errors
                raise AuthenticationError(f"Facebook authentication error: {error_message}")
            
            # Check if error should trigger circuit breaker
            if error_code in self.circuit_breaker_errors:
                logger.warning(
                    f"Facebook error triggering circuit breaker: {error_message}",
                    extra={"error_code": error_code}
                )
                raise Exception(f"Facebook API error: {error_message}")
    
    async def _handle_rate_limit_error(self, error_data: Dict):
        """Handle rate limit error."""
        # Set reset time (Facebook typically uses 1-hour windows)
        self.quota.reset_time = datetime.now(UTC) + timedelta(hours=1)
        
        # Force circuit breaker open
        await self.circuit_breaker.force_open()
        
        log_alert(
            alert_type="facebook_rate_limit",
            message="Facebook API rate limit exceeded, circuit breaker forced open",
            severity="warning",
            metadata={"error_data": error_data}
        )
    
    def _is_rate_limited(self) -> bool:
        """Check if rate limited."""
        if self.quota.reset_time and datetime.now(UTC) > self.quota.reset_time:
            self.quota.current_usage = 0
            self.quota.reset_time = None
        
        return (
            self.quota.requests_per_hour and 
            self.quota.current_usage >= self.quota.requests_per_hour
        )
    
    async def get_campaigns(self, ad_account_id: str, access_token: str) -> APIResponse:
        """Get campaigns with circuit breaker protection."""
        return await self.make_facebook_request(
            f"/v18.0/act_{ad_account_id}/campaigns",
            params={
                "fields": "id,name,status,objective,spend,impressions,clicks",
                "limit": 100,
            },
            access_token=access_token,
        )
    
    async def get_campaign_insights(
        self,
        campaign_id: str,
        access_token: str,
        date_preset: str = "last_7d"
    ) -> APIResponse:
        """Get campaign insights with circuit breaker protection."""
        return await self.make_facebook_request(
            f"/v18.0/{campaign_id}/insights",
            params={
                "fields": "impressions,clicks,spend,conversions,cost_per_conversion",
                "date_preset": date_preset,
            },
            access_token=access_token,
        )


class GoHighLevelCircuitBreaker(CircuitBreakerHTTPClient):
    """Circuit breaker specifically designed for GoHighLevel API."""
    
    def __init__(self):
        super().__init__("ghl_api", "https://rest.gohighlevel.com")
        
        self.quota = PlatformQuota(
            requests_per_minute=120,  # GHL rate limit
            current_usage=0,
        )
        
        # Set up health check
        self.set_health_check("/v1/users/", 200)
        
        logger.info("Initialized GoHighLevel circuit breaker")
    
    async def make_ghl_request(
        self,
        endpoint: str,
        method: str = "GET",
        data: Optional[Dict] = None,
        location_id: Optional[str] = None,
        **kwargs
    ) -> APIResponse:
        """Make GHL API request with specialized error handling."""
        
        if self._is_rate_limited():
            logger.warning("GHL API rate limited, blocking request")
            return APIResponse(
                success=False,
                error="GoHighLevel API rate limit exceeded",
                circuit_breaker_used=True,
            )
        
        headers = {
            "Authorization": f"Bearer {settings.GHL_API_KEY}",
            "Content-Type": "application/json",
        }
        
        if location_id:
            headers["location-id"] = location_id
        elif settings.GHL_LOCATION_ID:
            headers["location-id"] = settings.GHL_LOCATION_ID
        
        response = await self.request(
            method=method,
            url=endpoint,
            headers=headers,
            json_data=data,
            **kwargs
        )
        
        self.quota.current_usage += 1
        
        # Handle GHL specific errors
        if not response.success:
            await self._handle_ghl_error(response)
        
        return response
    
    async def _handle_ghl_error(self, response: APIResponse):
        """Handle GHL specific errors."""
        if response.status_code == 429:  # Rate limit
            await self._handle_rate_limit_error()
            raise RateLimitError("GoHighLevel rate limit exceeded")
        
        elif response.status_code in [401, 403]:  # Auth errors
            raise AuthenticationError(f"GoHighLevel authentication error: {response.error}")
        
        elif response.status_code >= 500:  # Server errors
            logger.warning(f"GHL server error: {response.error}")
            raise Exception(f"GoHighLevel server error: {response.error}")
    
    async def _handle_rate_limit_error(self):
        """Handle rate limit error."""
        self.quota.reset_time = datetime.now(UTC) + timedelta(minutes=1)
        
        log_alert(
            alert_type="ghl_rate_limit",
            message="GoHighLevel API rate limit exceeded",
            severity="warning",
            metadata={"quota_usage": self.quota.current_usage}
        )
    
    def _is_rate_limited(self) -> bool:
        """Check if rate limited."""
        current_time = datetime.now(UTC)
        
        # Reset quota every minute
        if not hasattr(self, '_last_reset') or current_time - self._last_reset > timedelta(minutes=1):
            self.quota.current_usage = 0
            self._last_reset = current_time
        
        return self.quota.current_usage >= self.quota.requests_per_minute
    
    async def get_contacts(self, limit: int = 100) -> APIResponse:
        """Get contacts with circuit breaker protection."""
        return await self.make_ghl_request(
            "/v1/contacts/",
            params={"limit": limit}
        )
    
    async def create_contact(self, contact_data: Dict) -> APIResponse:
        """Create contact with circuit breaker protection."""
        return await self.make_ghl_request(
            "/v1/contacts/",
            method="POST",
            data=contact_data
        )
    
    async def send_webhook(self, webhook_data: Dict) -> APIResponse:
        """Send webhook with circuit breaker protection."""
        return await self.make_ghl_request(
            "/v1/webhooks/",
            method="POST", 
            data=webhook_data
        )


class EmailCircuitBreaker(CircuitBreakerHTTPClient):
    """Circuit breaker for email services (SendGrid, etc.)."""
    
    def __init__(self, provider: str = "sendgrid"):
        service_name = f"email_{provider}"
        
        if provider == "sendgrid":
            base_url = "https://api.sendgrid.com"
        else:
            base_url = None
        
        super().__init__(service_name, base_url)
        
        self.provider = provider
        self.quota = PlatformQuota(
            requests_per_day=100000,  # SendGrid free tier
            requests_per_hour=6000,
            current_usage=0,
        )
        
        # Set up health check for SendGrid
        if provider == "sendgrid":
            self.set_health_check("/v3/user/profile", 200)
        
        logger.info(f"Initialized {provider} email circuit breaker")
    
    async def send_email(
        self,
        to_email: str,
        subject: str,
        content: str,
        from_email: Optional[str] = None,
        **kwargs
    ) -> APIResponse:
        """Send email with circuit breaker protection."""
        
        if self._is_quota_exceeded():
            logger.warning(f"{self.provider} email quota exceeded")
            return APIResponse(
                success=False,
                error=f"{self.provider} email quota exceeded",
                circuit_breaker_used=True,
            )
        
        if self.provider == "sendgrid":
            return await self._send_sendgrid_email(to_email, subject, content, from_email, **kwargs)
        else:
            raise NotImplementedError(f"Email provider {self.provider} not implemented")
    
    async def _send_sendgrid_email(
        self,
        to_email: str,
        subject: str,
        content: str,
        from_email: Optional[str] = None,
        **kwargs
    ) -> APIResponse:
        """Send email via SendGrid."""
        
        headers = {
            "Authorization": f"Bearer {settings.SENDGRID_API_KEY}",
            "Content-Type": "application/json",
        }
        
        payload = {
            "personalizations": [{"to": [{"email": to_email}]}],
            "from": {"email": from_email or settings.DEFAULT_FROM_EMAIL},
            "subject": subject,
            "content": [{"type": "text/html", "value": content}]
        }
        
        response = await self.request(
            method="POST",
            url="/v3/mail/send",
            headers=headers,
            json_data=payload,
            **kwargs
        )
        
        self.quota.current_usage += 1
        
        if not response.success:
            await self._handle_email_error(response)
        
        return response
    
    async def _handle_email_error(self, response: APIResponse):
        """Handle email service errors."""
        if response.status_code == 429:  # Rate limit
            await self._handle_rate_limit_error()
            raise RateLimitError(f"{self.provider} rate limit exceeded")
        
        elif response.status_code in [401, 403]:  # Auth errors
            raise AuthenticationError(f"{self.provider} authentication error: {response.error}")
        
        elif response.status_code >= 500:  # Server errors
            logger.warning(f"{self.provider} server error: {response.error}")
            raise Exception(f"{self.provider} server error: {response.error}")
    
    async def _handle_rate_limit_error(self):
        """Handle rate limit error."""
        self.quota.reset_time = datetime.now(UTC) + timedelta(hours=1)
        
        log_alert(
            alert_type=f"{self.provider}_rate_limit",
            message=f"{self.provider} email rate limit exceeded",
            severity="warning",
            metadata={"provider": self.provider, "quota_usage": self.quota.current_usage}
        )
    
    def _is_quota_exceeded(self) -> bool:
        """Check if quota exceeded."""
        if self.quota.reset_time and datetime.now(UTC) > self.quota.reset_time:
            self.quota.current_usage = 0
            self.quota.reset_time = None
        
        return (
            self.quota.requests_per_hour and 
            self.quota.current_usage >= self.quota.requests_per_hour
        )


class SMSCircuitBreaker(CircuitBreakerHTTPClient):
    """Circuit breaker for SMS services."""
    
    def __init__(self, provider: str = "twilio", is_primary: bool = True):
        service_name = "sms_primary" if is_primary else "sms_fallback"
        
        if provider == "twilio":
            base_url = "https://api.twilio.com"
        else:
            base_url = None
        
        super().__init__(service_name, base_url)
        
        self.provider = provider
        self.is_primary = is_primary
        self.quota = PlatformQuota(
            requests_per_minute=100,  # Conservative SMS rate limit
            current_usage=0,
        )
        
        logger.info(f"Initialized {provider} SMS circuit breaker ({'primary' if is_primary else 'fallback'})")
    
    async def send_sms(
        self,
        to_phone: str,
        message: str,
        from_phone: Optional[str] = None,
        **kwargs
    ) -> APIResponse:
        """Send SMS with circuit breaker protection."""
        
        if self._is_rate_limited():
            logger.warning(f"{self.provider} SMS rate limited")
            return APIResponse(
                success=False,
                error=f"{self.provider} SMS rate limit exceeded",
                circuit_breaker_used=True,
            )
        
        if self.provider == "twilio":
            return await self._send_twilio_sms(to_phone, message, from_phone, **kwargs)
        else:
            raise NotImplementedError(f"SMS provider {self.provider} not implemented")
    
    async def _send_twilio_sms(
        self,
        to_phone: str,
        message: str,
        from_phone: Optional[str] = None,
        **kwargs
    ) -> APIResponse:
        """Send SMS via Twilio."""
        
        # This is a placeholder - actual Twilio integration would need proper credentials
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
        }
        
        data = {
            "To": to_phone,
            "From": from_phone or "+1234567890",  # Default from number
            "Body": message,
        }
        
        response = await self.request(
            method="POST",
            url="/2010-04-01/Accounts/ACCOUNT_SID/Messages.json",
            headers=headers,
            data=data,
            **kwargs
        )
        
        self.quota.current_usage += 1
        
        if not response.success:
            await self._handle_sms_error(response)
        
        return response
    
    async def _handle_sms_error(self, response: APIResponse):
        """Handle SMS service errors."""
        if response.status_code == 429:  # Rate limit
            await self._handle_rate_limit_error()
            raise RateLimitError(f"{self.provider} SMS rate limit exceeded")
        
        elif response.status_code in [401, 403]:  # Auth errors
            raise AuthenticationError(f"{self.provider} SMS authentication error: {response.error}")
        
        elif response.status_code >= 500:  # Server errors
            logger.warning(f"{self.provider} SMS server error: {response.error}")
            raise Exception(f"{self.provider} SMS server error: {response.error}")
    
    async def _handle_rate_limit_error(self):
        """Handle rate limit error."""
        self.quota.reset_time = datetime.now(UTC) + timedelta(minutes=1)
        
        log_alert(
            alert_type=f"{self.provider}_sms_rate_limit",
            message=f"{self.provider} SMS rate limit exceeded",
            severity="warning",
            metadata={
                "provider": self.provider,
                "is_primary": self.is_primary,
                "quota_usage": self.quota.current_usage
            }
        )
    
    def _is_rate_limited(self) -> bool:
        """Check if rate limited."""
        current_time = datetime.now(UTC)
        
        # Reset quota every minute
        if not hasattr(self, '_last_reset') or current_time - self._last_reset > timedelta(minutes=1):
            self.quota.current_usage = 0
            self._last_reset = current_time
        
        return self.quota.current_usage >= self.quota.requests_per_minute


class PlatformCircuitBreakerManager:
    """Manager for all platform-specific circuit breakers."""
    
    def __init__(self):
        self.google_ads = GoogleAdsCircuitBreaker()
        self.facebook_ads = FacebookAdsCircuitBreaker()
        self.ghl = GoHighLevelCircuitBreaker()
        self.email_primary = EmailCircuitBreaker("sendgrid")
        self.sms_primary = SMSCircuitBreaker("twilio", is_primary=True)
        self.sms_fallback = SMSCircuitBreaker("twilio", is_primary=False)
        
        logger.info("Initialized platform circuit breaker manager")
    
    def get_all_stats(self) -> Dict[str, Dict[str, Any]]:
        """Get stats from all platform circuit breakers."""
        return {
            "google_ads": self.google_ads.get_stats(),
            "facebook_ads": self.facebook_ads.get_stats(),
            "ghl": self.ghl.get_stats(),
            "email_primary": self.email_primary.get_stats(),
            "sms_primary": self.sms_primary.get_stats(),
            "sms_fallback": self.sms_fallback.get_stats(),
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Health check for all platforms."""
        platforms = {
            "google_ads": self.google_ads,
            "facebook_ads": self.facebook_ads,
            "ghl": self.ghl,
            "email_primary": self.email_primary,
            "sms_primary": self.sms_primary,
            "sms_fallback": self.sms_fallback,
        }
        
        health_status = {
            "status": "healthy",
            "timestamp": datetime.now(UTC).isoformat(),
            "platforms": {},
        }
        
        unhealthy_count = 0
        
        for name, platform in platforms.items():
            stats = platform.get_stats()
            platform_health = {
                "status": "healthy" if stats["state"] != "open" else "unhealthy",
                "state": stats["state"],
                "success_rate": stats["success_rate"],
                "total_requests": stats["total_requests"],
                "consecutive_failures": stats["consecutive_failures"],
            }
            
            if platform_health["status"] == "unhealthy":
                unhealthy_count += 1
            
            health_status["platforms"][name] = platform_health
        
        # Determine overall status
        if unhealthy_count > 0:
            if unhealthy_count == len(platforms):
                health_status["status"] = "unhealthy"
            else:
                health_status["status"] = "degraded"
        
        return health_status
    
    async def shutdown(self):
        """Shutdown all platform circuit breakers."""
        platforms = [
            self.google_ads,
            self.facebook_ads,
            self.ghl,
            self.email_primary,
            self.sms_primary,
            self.sms_fallback,
        ]
        
        for platform in platforms:
            await platform.close()
        
        logger.info("Platform circuit breaker manager shutdown complete")


# Global platform circuit breaker manager
platform_circuit_breaker_manager = PlatformCircuitBreakerManager()


# Convenience functions
def get_google_ads_client() -> GoogleAdsCircuitBreaker:
    """Get Google Ads client with circuit breaker."""
    return platform_circuit_breaker_manager.google_ads

def get_facebook_ads_client() -> FacebookAdsCircuitBreaker:
    """Get Facebook Ads client with circuit breaker.""" 
    return platform_circuit_breaker_manager.facebook_ads

def get_ghl_client() -> GoHighLevelCircuitBreaker:
    """Get GoHighLevel client with circuit breaker."""
    return platform_circuit_breaker_manager.ghl

def get_email_client() -> EmailCircuitBreaker:
    """Get email client with circuit breaker."""
    return platform_circuit_breaker_manager.email_primary

def get_sms_client(primary: bool = True) -> SMSCircuitBreaker:
    """Get SMS client with circuit breaker."""
    return (platform_circuit_breaker_manager.sms_primary if primary 
            else platform_circuit_breaker_manager.sms_fallback)


# Export
__all__ = [
    "PlatformError",
    "QuotaExceededError", 
    "RateLimitError",
    "AuthenticationError",
    "PlatformQuota",
    "GoogleAdsCircuitBreaker",
    "FacebookAdsCircuitBreaker",
    "GoHighLevelCircuitBreaker",
    "EmailCircuitBreaker",
    "SMSCircuitBreaker",
    "PlatformCircuitBreakerManager",
    "platform_circuit_breaker_manager",
    "get_google_ads_client",
    "get_facebook_ads_client",
    "get_ghl_client",
    "get_email_client",
    "get_sms_client",
]