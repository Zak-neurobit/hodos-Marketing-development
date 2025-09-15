"""Client Context Manager - Central client configuration and context management.

This service manages all client-specific configurations, credentials, preferences,
and subscription tiers for the multi-tenant SaaS platform.
"""

from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from enum import Enum
import json

from core.cache import cache
from core.database import get_db_session


class SubscriptionTier(str, Enum):
    """Client subscription tiers."""
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"
    CUSTOM = "custom"


class ClientContext:
    """Encapsulates all client-specific data and configuration."""

    def __init__(
        self,
        client_id: str,
        firm_data: Dict[str, Any],
        credentials: Dict[str, Any],
        preferences: Dict[str, Any],
        limits: Dict[str, Any],
        features: Dict[str, Any]
    ):
        # Basic Information
        self.client_id = client_id
        self.firm_name = firm_data.get('name')
        self.practice_areas = firm_data.get('practice_areas', [])
        self.location = firm_data.get('location', {})
        self.city = self.location.get('city', '')
        self.state = self.location.get('state', '')
        self.timezone = firm_data.get('timezone', 'UTC')

        # Subscription Information
        self.tier = SubscriptionTier(firm_data.get('subscription_tier', 'starter'))
        self.subscription_start = firm_data.get('subscription_start')
        self.subscription_end = firm_data.get('subscription_end')
        self.is_active = firm_data.get('is_active', True)

        # Platform Credentials (encrypted in database)
        self.google_ads_credentials = credentials.get('google')
        self.facebook_credentials = credentials.get('facebook')
        self.linkedin_credentials = credentials.get('linkedin')
        self.tiktok_credentials = credentials.get('tiktok')
        self.email_credentials = credentials.get('email')

        # Marketing Preferences
        self.brand_voice = preferences.get('brand_voice', 'professional')
        self.target_audience = preferences.get('target_audience', {})
        self.excluded_keywords = preferences.get('excluded_keywords', [])
        self.competitor_names = preferences.get('competitors', [])
        self.unique_selling_points = preferences.get('usps', [])

        # Subscription Limits
        self.monthly_budget = limits.get('monthly_budget', 1000)
        self.api_calls_limit = limits.get('api_calls', 1000)
        self.campaigns_limit = limits.get('campaigns', 10)
        self.users_limit = limits.get('users', 5)

        # Enabled Features
        self.enabled_platforms = features.get('platforms', ['google', 'facebook'])
        self.enabled_analytics = features.get('analytics', ['basic'])
        self.enabled_automation = features.get('automation', False)
        self.white_label = features.get('white_label', False)

        # Usage Tracking
        self.current_month_spend = 0
        self.current_month_api_calls = 0
        self.last_activity = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        """Convert context to dictionary."""
        return {
            'client_id': self.client_id,
            'firm_name': self.firm_name,
            'tier': self.tier.value,
            'location': {
                'city': self.city,
                'state': self.state
            },
            'practice_areas': self.practice_areas,
            'enabled_platforms': self.enabled_platforms,
            'monthly_budget': self.monthly_budget,
            'api_calls_limit': self.api_calls_limit
        }

    def to_json(self) -> str:
        """Serialize context to JSON."""
        return json.dumps(self.to_dict())

    @classmethod
    def from_json(cls, json_str: str) -> 'ClientContext':
        """Deserialize context from JSON."""
        data = json.loads(json_str)
        # Reconstruct full context from cached data
        return cls(
            client_id=data['client_id'],
            firm_data=data,
            credentials={},  # Don't cache credentials
            preferences=data.get('preferences', {}),
            limits=data.get('limits', {}),
            features=data.get('features', {})
        )


class ClientContextManager:
    """Manages client contexts for multi-tenant operations."""

    # Tier configurations
    TIER_CONFIGS = {
        SubscriptionTier.STARTER: {
            'monthly_budget': 5000,
            'api_calls': 1000,
            'campaigns': 10,
            'users': 2,
            'platforms': ['google', 'facebook'],
            'analytics': ['basic'],
            'automation': False,
            'support': 'email',
            'price': 299
        },
        SubscriptionTier.PROFESSIONAL: {
            'monthly_budget': 25000,
            'api_calls': 10000,
            'campaigns': 50,
            'users': 5,
            'platforms': ['google', 'facebook', 'linkedin', 'instagram', 'youtube'],
            'analytics': ['advanced', 'attribution', 'prediction'],
            'automation': True,
            'support': 'priority',
            'price': 999
        },
        SubscriptionTier.ENTERPRISE: {
            'monthly_budget': 100000,
            'api_calls': -1,  # Unlimited
            'campaigns': -1,  # Unlimited
            'users': -1,  # Unlimited
            'platforms': 'all',
            'analytics': 'all',
            'automation': True,
            'white_label': True,
            'support': 'dedicated',
            'custom_features': True,
            'price': 2999
        }
    }

    def __init__(self):
        self.cache_ttl = 300  # 5 minutes cache

    async def get_context(self, client_id: str) -> ClientContext:
        """
        Get complete client context with caching.

        Args:
            client_id: The client/law firm ID

        Returns:
            Complete client context
        """
        # Try cache first
        cache_key = f"context:{client_id}"
        cached = await cache.get(cache_key)
        if cached:
            return ClientContext.from_json(cached)

        # Load from database
        db = await get_db_session()

        # Get firm data
        firm_data = await self._get_firm_data(db, client_id)
        if not firm_data:
            raise ValueError(f"Client {client_id} not found")

        # Get credentials (encrypted)
        credentials = await self._get_credentials(db, client_id)

        # Get preferences
        preferences = await self._get_preferences(db, client_id)

        # Get tier-based limits
        limits = self._get_tier_limits(firm_data['subscription_tier'])

        # Get enabled features
        features = self._get_tier_features(firm_data['subscription_tier'])

        # Create context
        context = ClientContext(
            client_id=client_id,
            firm_data=firm_data,
            credentials=credentials,
            preferences=preferences,
            limits=limits,
            features=features
        )

        # Cache context (without credentials)
        await cache.setex(cache_key, self.cache_ttl, context.to_json())

        return context

    async def update_context(
        self,
        client_id: str,
        updates: Dict[str, Any]
    ) -> ClientContext:
        """
        Update client context and invalidate cache.

        Args:
            client_id: The client/law firm ID
            updates: Dictionary of updates to apply

        Returns:
            Updated client context
        """
        db = await get_db_session()

        # Update database
        if 'preferences' in updates:
            await self._update_preferences(db, client_id, updates['preferences'])

        if 'credentials' in updates:
            await self._update_credentials(db, client_id, updates['credentials'])

        if 'tier' in updates:
            await self._update_subscription_tier(db, client_id, updates['tier'])

        # Invalidate cache
        await cache.delete(f"context:{client_id}")

        # Return updated context
        return await self.get_context(client_id)

    async def check_limits(
        self,
        client_id: str,
        resource: str,
        amount: int = 1
    ) -> bool:
        """
        Check if client has resources available.

        Args:
            client_id: The client/law firm ID
            resource: Resource type (api_calls, campaigns, spend)
            amount: Amount to check

        Returns:
            True if within limits, False otherwise
        """
        context = await self.get_context(client_id)

        if resource == 'api_calls':
            if context.api_calls_limit == -1:  # Unlimited
                return True
            current = await self._get_current_usage(client_id, 'api_calls')
            return (current + amount) <= context.api_calls_limit

        elif resource == 'campaigns':
            if context.campaigns_limit == -1:  # Unlimited
                return True
            current = await self._get_current_count(client_id, 'campaigns')
            return (current + amount) <= context.campaigns_limit

        elif resource == 'spend':
            if context.monthly_budget == -1:  # Unlimited
                return True
            current = await self._get_current_usage(client_id, 'spend')
            return (current + amount) <= context.monthly_budget

        return False

    async def track_usage(
        self,
        client_id: str,
        resource: str,
        amount: int = 1
    ):
        """
        Track resource usage for billing.

        Args:
            client_id: The client/law firm ID
            resource: Resource type (api_calls, spend)
            amount: Amount to track
        """
        db = await get_db_session()

        # Update usage in database
        usage_record = {
            'client_id': client_id,
            'resource': resource,
            'amount': amount,
            'timestamp': datetime.utcnow()
        }

        await db.execute(
            "INSERT INTO client_usage (client_id, resource, amount, timestamp) VALUES (?, ?, ?, ?)",
            (client_id, resource, amount, usage_record['timestamp'])
        )

        # Update cached usage counters
        cache_key = f"usage:{client_id}:{resource}:{datetime.now().strftime('%Y-%m')}"
        await cache.incr(cache_key, amount)

    async def get_all_client_contexts(
        self,
        tier: Optional[SubscriptionTier] = None,
        active_only: bool = True
    ) -> List[ClientContext]:
        """
        Get contexts for multiple clients.

        Args:
            tier: Optional filter by tier
            active_only: Only return active subscriptions

        Returns:
            List of client contexts
        """
        db = await get_db_session()

        query = "SELECT client_id FROM clients WHERE 1=1"
        params = []

        if tier:
            query += " AND subscription_tier = ?"
            params.append(tier.value)

        if active_only:
            query += " AND is_active = ?"
            params.append(True)

        results = await db.execute(query, params)

        contexts = []
        for row in results:
            try:
                context = await self.get_context(row['client_id'])
                contexts.append(context)
            except Exception as e:
                # Log error but continue
                print(f"Error loading context for {row['client_id']}: {e}")

        return contexts

    def _get_tier_limits(self, tier: str) -> Dict[str, Any]:
        """Get limits based on subscription tier."""
        tier_config = self.TIER_CONFIGS.get(SubscriptionTier(tier), {})
        return {
            'monthly_budget': tier_config.get('monthly_budget', 1000),
            'api_calls': tier_config.get('api_calls', 1000),
            'campaigns': tier_config.get('campaigns', 10),
            'users': tier_config.get('users', 2)
        }

    def _get_tier_features(self, tier: str) -> Dict[str, Any]:
        """Get enabled features based on tier."""
        tier_config = self.TIER_CONFIGS.get(SubscriptionTier(tier), {})
        return {
            'platforms': tier_config.get('platforms', ['google', 'facebook']),
            'analytics': tier_config.get('analytics', ['basic']),
            'automation': tier_config.get('automation', False),
            'white_label': tier_config.get('white_label', False),
            'support': tier_config.get('support', 'email')
        }

    # Database interaction methods
    async def _get_firm_data(self, db, client_id: str) -> Dict[str, Any]:
        """Get firm data from database."""
        # Implementation depends on your database schema
        pass

    async def _get_credentials(self, db, client_id: str) -> Dict[str, Any]:
        """Get encrypted credentials from database."""
        # Implementation depends on your credential storage
        pass

    async def _get_preferences(self, db, client_id: str) -> Dict[str, Any]:
        """Get client preferences from database."""
        # Implementation depends on your database schema
        pass

    async def _get_current_usage(self, client_id: str, resource: str) -> int:
        """Get current month usage for resource."""
        cache_key = f"usage:{client_id}:{resource}:{datetime.now().strftime('%Y-%m')}"
        usage = await cache.get(cache_key)
        return int(usage) if usage else 0

    async def _get_current_count(self, client_id: str, resource: str) -> int:
        """Get current count of resource."""
        # Implementation depends on your database
        pass