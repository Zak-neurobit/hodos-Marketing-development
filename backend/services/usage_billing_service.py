"""
Usage-Based Billing Service
Advanced metered billing with real-time usage tracking and cost optimization
"""

import asyncio
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum
import uuid
import json

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func, update
from loguru import logger
import stripe

from core.config import settings
from core.cache import cache_service
from models import User, Workspace, Subscription, UsageRecord
from services.billing_service import BillingService
from services.crewai_service import CrewAIService
from services.usage_analytics_service import usage_analytics_service, UsageMetric


class UsageType(str, Enum):
    """Types of billable usage"""
    # AI Features
    AI_CONTENT_GENERATION = "ai_content_generation"
    AI_IMAGE_GENERATION = "ai_image_generation"
    AI_VIDEO_GENERATION = "ai_video_generation"
    AI_VOICE_SYNTHESIS = "ai_voice_synthesis"
    AI_OPTIMIZATION = "ai_optimization"
    AI_ANALYSIS = "ai_analysis"
    
    # API & Platform
    API_CALLS = "api_calls"
    API_WEBHOOKS = "api_webhooks"
    REALTIME_CONNECTIONS = "realtime_connections"
    
    # Data & Storage
    DATA_STORAGE = "data_storage"
    DATA_TRANSFER = "data_transfer"
    DATA_PROCESSING = "data_processing"
    
    # Marketing Features
    EMAIL_SENDS = "email_sends"
    SMS_SENDS = "sms_sends"
    PUSH_NOTIFICATIONS = "push_notifications"
    AD_IMPRESSIONS = "ad_impressions"
    
    # Advanced Features
    ML_MODEL_TRAINING = "ml_model_training"
    ML_MODEL_INFERENCE = "ml_model_inference"
    WORKFLOW_EXECUTIONS = "workflow_executions"
    CAMPAIGN_RUNS = "campaign_runs"


class PricingTier(str, Enum):
    """Pricing tiers for volume discounts"""
    TIER_1 = "tier_1"  # 0-1000 units
    TIER_2 = "tier_2"  # 1001-10000 units
    TIER_3 = "tier_3"  # 10001-100000 units
    TIER_4 = "tier_4"  # 100001+ units


class UsageBillingService:
    """Advanced usage-based billing service"""
    
    def __init__(self):
        self.billing_service = BillingService()
        self.crewai = CrewAIService()
        self._initialize_pricing()
        self._initialize_stripe_meters()
    
    def _initialize_pricing(self):
        """Initialize usage-based pricing"""
        
        # Base prices per unit (in cents)
        self.base_prices = {
            UsageType.AI_CONTENT_GENERATION: {
                "unit": "request",
                "tiers": {
                    PricingTier.TIER_1: 50,      # $0.50 per request
                    PricingTier.TIER_2: 40,      # $0.40 per request
                    PricingTier.TIER_3: 30,      # $0.30 per request
                    PricingTier.TIER_4: 20       # $0.20 per request
                }
            },
            UsageType.AI_IMAGE_GENERATION: {
                "unit": "image",
                "tiers": {
                    PricingTier.TIER_1: 200,     # $2.00 per image
                    PricingTier.TIER_2: 150,     # $1.50 per image
                    PricingTier.TIER_3: 100,     # $1.00 per image
                    PricingTier.TIER_4: 75       # $0.75 per image
                }
            },
            UsageType.AI_VIDEO_GENERATION: {
                "unit": "minute",
                "tiers": {
                    PricingTier.TIER_1: 1000,    # $10.00 per minute
                    PricingTier.TIER_2: 800,     # $8.00 per minute
                    PricingTier.TIER_3: 600,     # $6.00 per minute
                    PricingTier.TIER_4: 500      # $5.00 per minute
                }
            },
            UsageType.AI_VOICE_SYNTHESIS: {
                "unit": "character",
                "tiers": {
                    PricingTier.TIER_1: 0.06,    # $0.0006 per character
                    PricingTier.TIER_2: 0.04,    # $0.0004 per character
                    PricingTier.TIER_3: 0.03,    # $0.0003 per character
                    PricingTier.TIER_4: 0.02     # $0.0002 per character
                }
            },
            UsageType.API_CALLS: {
                "unit": "1000 calls",
                "tiers": {
                    PricingTier.TIER_1: 100,     # $1.00 per 1k calls
                    PricingTier.TIER_2: 80,      # $0.80 per 1k calls
                    PricingTier.TIER_3: 60,      # $0.60 per 1k calls
                    PricingTier.TIER_4: 40       # $0.40 per 1k calls
                }
            },
            UsageType.DATA_STORAGE: {
                "unit": "GB-month",
                "tiers": {
                    PricingTier.TIER_1: 10,      # $0.10 per GB-month
                    PricingTier.TIER_2: 8,       # $0.08 per GB-month
                    PricingTier.TIER_3: 6,       # $0.06 per GB-month
                    PricingTier.TIER_4: 5        # $0.05 per GB-month
                }
            },
            UsageType.EMAIL_SENDS: {
                "unit": "1000 emails",
                "tiers": {
                    PricingTier.TIER_1: 100,     # $1.00 per 1k emails
                    PricingTier.TIER_2: 80,      # $0.80 per 1k emails
                    PricingTier.TIER_3: 60,      # $0.60 per 1k emails
                    PricingTier.TIER_4: 40       # $0.40 per 1k emails
                }
            },
            UsageType.ML_MODEL_TRAINING: {
                "unit": "GPU-hour",
                "tiers": {
                    PricingTier.TIER_1: 5000,    # $50.00 per GPU-hour
                    PricingTier.TIER_2: 4000,    # $40.00 per GPU-hour
                    PricingTier.TIER_3: 3000,    # $30.00 per GPU-hour
                    PricingTier.TIER_4: 2500     # $25.00 per GPU-hour
                }
            },
            UsageType.WORKFLOW_EXECUTIONS: {
                "unit": "execution",
                "tiers": {
                    PricingTier.TIER_1: 10,      # $0.10 per execution
                    PricingTier.TIER_2: 8,       # $0.08 per execution
                    PricingTier.TIER_3: 6,       # $0.06 per execution
                    PricingTier.TIER_4: 4        # $0.04 per execution
                }
            }
        }
        
        # Free tier allowances per month
        self.free_tier_allowances = {
            UsageType.AI_CONTENT_GENERATION: 100,
            UsageType.AI_IMAGE_GENERATION: 10,
            UsageType.API_CALLS: 10000,
            UsageType.EMAIL_SENDS: 1000,
            UsageType.WORKFLOW_EXECUTIONS: 100
        }
    
    def _initialize_stripe_meters(self):
        """Initialize Stripe billing meters"""
        if hasattr(settings, 'STRIPE_API_KEY'):
            stripe.api_key = settings.STRIPE_API_KEY
            
            # Create meters for each usage type
            # In production, this would be done once during setup
            self.stripe_meters = {}
    
    async def record_usage(
        self,
        workspace_id: str,
        usage_type: UsageType,
        quantity: Decimal,
        metadata: Optional[Dict[str, Any]] = None,
        idempotency_key: Optional[str] = None,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """
        Record usage for billing
        
        Args:
            workspace_id: Workspace ID
            usage_type: Type of usage
            quantity: Amount used
            metadata: Additional context
            idempotency_key: Prevent duplicate records
            db: Database session
        
        Returns:
            Usage record with cost calculation
        """
        
        # Check for duplicate if idempotency key provided
        if idempotency_key:
            existing = await cache_service.get(f"usage:idempotent:{idempotency_key}")
            if existing:
                return existing
        
        # Get subscription
        subscription = await self._get_active_subscription(workspace_id, db)
        if not subscription:
            raise ValueError("No active subscription found")
        
        # Calculate cost
        cost_data = await self._calculate_usage_cost(
            workspace_id,
            usage_type,
            quantity
        )
        
        # Record in database
        usage_record = await self.billing_service.record_usage(
            workspace_id=workspace_id,
            usage_type=usage_type.value,
            quantity=int(quantity),
            feature=metadata.get("feature") if metadata else None,
            metadata={
                **(metadata or {}),
                "cost_cents": cost_data["cost_cents"],
                "pricing_tier": cost_data["pricing_tier"],
                "unit_price_cents": cost_data["unit_price_cents"]
            },
            db=db
        )
        
        # Record in Stripe if configured
        if hasattr(settings, 'STRIPE_API_KEY') and subscription.stripe_subscription_id:
            await self._record_stripe_usage(
                subscription.stripe_subscription_id,
                usage_type,
                quantity,
                cost_data["cost_cents"]
            )
        
        # Track in usage analytics
        await usage_analytics_service.track_usage(
            workspace_id=workspace_id,
            metric=UsageMetric.BILLABLE_USAGE,
            value=float(quantity),
            metadata={
                "usage_type": usage_type.value,
                "cost_cents": cost_data["cost_cents"]
            }
        )
        
        # Real-time cost alert
        await self._check_cost_alerts(workspace_id)
        
        # Cache if idempotency key provided
        result = {
            "usage_id": usage_record.id,
            "usage_type": usage_type.value,
            "quantity": float(quantity),
            "cost": cost_data,
            "recorded_at": datetime.utcnow().isoformat()
        }
        
        if idempotency_key:
            await cache_service.set(
                f"usage:idempotent:{idempotency_key}",
                result,
                ttl=86400  # 24 hours
            )
        
        return result
    
    async def get_current_usage(
        self,
        workspace_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        usage_types: Optional[List[UsageType]] = None
    ) -> Dict[str, Any]:
        """
        Get current usage and costs
        
        Args:
            workspace_id: Workspace ID
            start_date: Period start (default: current billing period)
            end_date: Period end (default: now)
            usage_types: Filter by usage types
        
        Returns:
            Detailed usage report
        """
        
        # Default to current billing period
        if not start_date:
            subscription = await self._get_active_subscription(workspace_id, None)
            if subscription:
                start_date = subscription.current_period_start
            else:
                start_date = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0)
        
        if not end_date:
            end_date = datetime.utcnow()
        
        # Get usage data from cache
        cache_key = f"usage:summary:{workspace_id}:{start_date.date()}:{end_date.date()}"
        cached = await cache_service.get(cache_key)
        
        if cached and not usage_types:  # Use cache only if not filtering
            return cached
        
        # Aggregate usage by type
        usage_summary = {}
        total_cost_cents = 0
        
        for usage_type in UsageType:
            if usage_types and usage_type not in usage_types:
                continue
            
            # Get usage for type
            type_usage = await self._get_usage_by_type(
                workspace_id,
                usage_type,
                start_date,
                end_date
            )
            
            if type_usage["quantity"] > 0:
                usage_summary[usage_type.value] = type_usage
                total_cost_cents += type_usage["cost_cents"]
        
        # Get free tier usage
        free_tier_usage = await self._get_free_tier_usage(
            workspace_id,
            start_date
        )
        
        # Calculate projections
        projections = await self._calculate_usage_projections(
            workspace_id,
            usage_summary,
            start_date,
            end_date
        )
        
        # Get cost optimization suggestions
        optimizations = await self._get_cost_optimizations(
            workspace_id,
            usage_summary
        )
        
        result = {
            "workspace_id": workspace_id,
            "period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat()
            },
            "usage_by_type": usage_summary,
            "total_cost": {
                "cents": total_cost_cents,
                "formatted": f"${total_cost_cents / 100:.2f}"
            },
            "free_tier": free_tier_usage,
            "projections": projections,
            "optimizations": optimizations,
            "generated_at": datetime.utcnow().isoformat()
        }
        
        # Cache for 15 minutes
        if not usage_types:
            await cache_service.set(cache_key, result, ttl=900)
        
        return result
    
    async def set_usage_alerts(
        self,
        workspace_id: str,
        alerts: List[Dict[str, Any]],
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """
        Set usage-based alerts
        
        Args:
            workspace_id: Workspace ID
            alerts: List of alert configurations
            db: Database session
        
        Returns:
            Configured alerts
        """
        
        # Validate alerts
        valid_alerts = []
        for alert in alerts:
            if not all(k in alert for k in ["type", "threshold", "action"]):
                continue
            
            valid_alerts.append({
                "id": str(uuid.uuid4()),
                "type": alert["type"],  # cost_threshold, usage_threshold, anomaly
                "threshold": alert["threshold"],
                "action": alert["action"],  # email, webhook, api_limit
                "usage_type": alert.get("usage_type"),  # Optional: specific usage type
                "enabled": alert.get("enabled", True),
                "created_at": datetime.utcnow().isoformat()
            })
        
        # Store alerts
        await cache_service.set(
            f"usage:alerts:{workspace_id}",
            valid_alerts,
            ttl=None  # Permanent
        )
        
        # Set up monitoring
        asyncio.create_task(
            self._monitor_usage_alerts(workspace_id)
        )
        
        return {
            "workspace_id": workspace_id,
            "alerts": valid_alerts,
            "monitoring_active": True
        }
    
    async def get_usage_forecast(
        self,
        workspace_id: str,
        forecast_days: int = 30
    ) -> Dict[str, Any]:
        """
        Forecast future usage and costs
        
        Args:
            workspace_id: Workspace ID
            forecast_days: Days to forecast
        
        Returns:
            Usage forecast with cost projections
        """
        
        # Get historical usage (last 90 days)
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=90)
        
        historical_usage = await self.get_current_usage(
            workspace_id,
            start_date,
            end_date
        )
        
        # Use AI for forecasting
        forecast_request = await self.crewai.process_request(
            agent_type="data_analyst",
            request={
                "action": "forecast_usage",
                "historical_data": historical_usage["usage_by_type"],
                "forecast_period": forecast_days,
                "include_seasonality": True,
                "confidence_intervals": [0.80, 0.95]
            }
        )
        
        if not forecast_request.get("success"):
            # Fallback to simple linear projection
            return await self._simple_usage_forecast(
                workspace_id,
                historical_usage,
                forecast_days
            )
        
        forecast_data = forecast_request.get("forecast", {})
        
        # Calculate costs for forecasted usage
        total_forecasted_cost = 0
        usage_forecasts = {}
        
        for usage_type, forecast in forecast_data.items():
            if usage_type in [ut.value for ut in UsageType]:
                # Calculate cost for forecasted quantity
                cost_data = await self._calculate_usage_cost(
                    workspace_id,
                    UsageType(usage_type),
                    Decimal(str(forecast["point_estimate"]))
                )
                
                usage_forecasts[usage_type] = {
                    "current_rate": forecast.get("current_daily_rate", 0),
                    "forecasted_total": forecast["point_estimate"],
                    "confidence_80": forecast.get("confidence_80", {}),
                    "confidence_95": forecast.get("confidence_95", {}),
                    "trend": forecast.get("trend", "stable"),
                    "seasonality_factor": forecast.get("seasonality_factor", 1.0),
                    "forecasted_cost": cost_data
                }
                
                total_forecasted_cost += cost_data["cost_cents"]
        
        # Get recommendations
        recommendations = await self._get_forecast_recommendations(
            workspace_id,
            usage_forecasts,
            total_forecasted_cost
        )
        
        return {
            "workspace_id": workspace_id,
            "forecast_period": {
                "days": forecast_days,
                "start": end_date.isoformat(),
                "end": (end_date + timedelta(days=forecast_days)).isoformat()
            },
            "usage_forecasts": usage_forecasts,
            "total_forecasted_cost": {
                "cents": total_forecasted_cost,
                "formatted": f"${total_forecasted_cost / 100:.2f}"
            },
            "recommendations": recommendations,
            "model_confidence": forecast_request.get("model_confidence", 0),
            "generated_at": datetime.utcnow().isoformat()
        }
    
    async def optimize_usage_costs(
        self,
        workspace_id: str,
        target_reduction: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Get AI-powered cost optimization recommendations
        
        Args:
            workspace_id: Workspace ID
            target_reduction: Target cost reduction percentage
        
        Returns:
            Optimization plan with specific actions
        """
        
        # Get current usage patterns
        current_usage = await self.get_current_usage(workspace_id)
        
        # Analyze with AI
        optimization_request = await self.crewai.process_request(
            agent_type="optimization_specialist",
            request={
                "action": "optimize_usage_costs",
                "current_usage": current_usage["usage_by_type"],
                "target_reduction": target_reduction or 0.20,  # Default 20%
                "constraints": {
                    "maintain_quality": True,
                    "preserve_features": True
                }
            }
        )
        
        if not optimization_request.get("success"):
            # Fallback to rule-based optimizations
            return await self._rule_based_optimizations(
                workspace_id,
                current_usage
            )
        
        optimizations = optimization_request.get("optimizations", [])
        
        # Calculate potential savings
        total_savings = 0
        actionable_optimizations = []
        
        for opt in optimizations:
            # Validate optimization
            if opt.get("usage_type") in [ut.value for ut in UsageType]:
                current_cost = current_usage["usage_by_type"].get(
                    opt["usage_type"], {}
                ).get("cost_cents", 0)
                
                savings = int(current_cost * opt.get("savings_percentage", 0) / 100)
                
                actionable_optimizations.append({
                    "id": str(uuid.uuid4()),
                    "usage_type": opt["usage_type"],
                    "action": opt["action"],
                    "description": opt["description"],
                    "implementation": opt.get("implementation_steps", []),
                    "estimated_savings": {
                        "cents": savings,
                        "formatted": f"${savings / 100:.2f}",
                        "percentage": opt.get("savings_percentage", 0)
                    },
                    "effort": opt.get("effort_level", "medium"),
                    "impact": opt.get("impact_level", "medium"),
                    "priority": opt.get("priority", 5)
                })
                
                total_savings += savings
        
        # Sort by priority
        actionable_optimizations.sort(
            key=lambda x: (x["priority"], x["estimated_savings"]["cents"]),
            reverse=True
        )
        
        # Get automated optimization options
        automated_options = await self._get_automated_optimizations(
            workspace_id,
            actionable_optimizations
        )
        
        return {
            "workspace_id": workspace_id,
            "current_monthly_cost": current_usage["total_cost"],
            "potential_savings": {
                "cents": total_savings,
                "formatted": f"${total_savings / 100:.2f}",
                "percentage": (total_savings / current_usage["total_cost"]["cents"] * 100) if current_usage["total_cost"]["cents"] > 0 else 0
            },
            "optimizations": actionable_optimizations[:10],  # Top 10
            "automated_options": automated_options,
            "implementation_timeline": self._estimate_implementation_timeline(
                actionable_optimizations[:10]
            ),
            "generated_at": datetime.utcnow().isoformat()
        }
    
    async def enable_auto_optimization(
        self,
        workspace_id: str,
        optimization_rules: List[Dict[str, Any]],
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """
        Enable automatic cost optimization
        
        Args:
            workspace_id: Workspace ID
            optimization_rules: Rules for auto-optimization
            db: Database session
        
        Returns:
            Auto-optimization configuration
        """
        
        # Validate rules
        valid_rules = []
        for rule in optimization_rules:
            if rule.get("type") == "usage_limit":
                valid_rules.append({
                    "id": str(uuid.uuid4()),
                    "type": "usage_limit",
                    "usage_type": rule["usage_type"],
                    "limit": rule["limit"],
                    "action": rule.get("action", "throttle"),  # throttle, block, notify
                    "enabled": True
                })
            elif rule.get("type") == "cost_limit":
                valid_rules.append({
                    "id": str(uuid.uuid4()),
                    "type": "cost_limit",
                    "limit_cents": rule["limit_cents"],
                    "period": rule.get("period", "daily"),  # daily, weekly, monthly
                    "action": rule.get("action", "notify"),
                    "enabled": True
                })
            elif rule.get("type") == "auto_scale":
                valid_rules.append({
                    "id": str(uuid.uuid4()),
                    "type": "auto_scale",
                    "usage_type": rule["usage_type"],
                    "scale_down_threshold": rule.get("scale_down_threshold", 0.3),
                    "scale_up_threshold": rule.get("scale_up_threshold", 0.8),
                    "enabled": True
                })
        
        # Store configuration
        config = {
            "workspace_id": workspace_id,
            "rules": valid_rules,
            "enabled": True,
            "created_at": datetime.utcnow().isoformat(),
            "last_optimization": None
        }
        
        await cache_service.set(
            f"usage:auto_optimization:{workspace_id}",
            config,
            ttl=None
        )
        
        # Start optimization monitor
        asyncio.create_task(
            self._auto_optimization_monitor(workspace_id)
        )
        
        return {
            "status": "enabled",
            "configuration": config,
            "monitoring_active": True
        }
    
    async def get_usage_insights(
        self,
        workspace_id: str,
        insight_types: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Get AI-powered usage insights
        
        Args:
            workspace_id: Workspace ID
            insight_types: Specific insights to generate
        
        Returns:
            Usage insights and recommendations
        """
        
        # Get comprehensive usage data
        usage_data = await self.get_current_usage(workspace_id)
        historical_data = await self._get_historical_usage_trends(
            workspace_id,
            days=90
        )
        
        # Request insights from AI
        insights_request = await self.crewai.process_request(
            agent_type="data_analyst",
            request={
                "action": "generate_usage_insights",
                "current_usage": usage_data,
                "historical_trends": historical_data,
                "insight_types": insight_types or [
                    "usage_patterns",
                    "cost_drivers",
                    "anomalies",
                    "optimization_opportunities",
                    "growth_trends"
                ]
            }
        )
        
        if not insights_request.get("success"):
            # Fallback to basic insights
            return await self._basic_usage_insights(
                workspace_id,
                usage_data,
                historical_data
            )
        
        insights = insights_request.get("insights", {})
        
        # Enhance with specific recommendations
        enhanced_insights = {}
        
        for insight_type, insight_data in insights.items():
            enhanced_insights[insight_type] = {
                "summary": insight_data.get("summary", ""),
                "details": insight_data.get("details", []),
                "metrics": insight_data.get("metrics", {}),
                "recommendations": await self._get_insight_recommendations(
                    workspace_id,
                    insight_type,
                    insight_data
                ),
                "visualizations": self._generate_insight_visualizations(
                    insight_type,
                    insight_data
                )
            }
        
        return {
            "workspace_id": workspace_id,
            "insights": enhanced_insights,
            "key_findings": insights_request.get("key_findings", []),
            "action_items": insights_request.get("action_items", []),
            "generated_at": datetime.utcnow().isoformat()
        }
    
    # Helper methods
    
    async def _calculate_usage_cost(
        self,
        workspace_id: str,
        usage_type: UsageType,
        quantity: Decimal
    ) -> Dict[str, Any]:
        """Calculate cost based on pricing tiers"""
        
        # Get pricing config
        pricing = self.base_prices.get(usage_type, {})
        if not pricing:
            return {
                "cost_cents": 0,
                "unit_price_cents": 0,
                "pricing_tier": None,
                "free_tier_used": False
            }
        
        # Check free tier
        free_allowance = self.free_tier_allowances.get(usage_type, 0)
        if free_allowance > 0:
            # Get current month usage
            month_usage = await self._get_month_usage(
                workspace_id,
                usage_type
            )
            
            if month_usage < free_allowance:
                remaining_free = free_allowance - month_usage
                if quantity <= remaining_free:
                    return {
                        "cost_cents": 0,
                        "unit_price_cents": 0,
                        "pricing_tier": "free",
                        "free_tier_used": True
                    }
                else:
                    # Partial free tier
                    quantity = quantity - remaining_free
        
        # Determine pricing tier based on total monthly usage
        total_month_usage = await self._get_month_usage(
            workspace_id,
            usage_type
        ) + quantity
        
        if total_month_usage <= 1000:
            tier = PricingTier.TIER_1
        elif total_month_usage <= 10000:
            tier = PricingTier.TIER_2
        elif total_month_usage <= 100000:
            tier = PricingTier.TIER_3
        else:
            tier = PricingTier.TIER_4
        
        # Calculate cost
        unit_price = pricing["tiers"][tier]
        
        # Adjust for unit type
        if pricing["unit"] == "1000 calls":
            quantity = quantity / 1000
        elif pricing["unit"] == "1000 emails":
            quantity = quantity / 1000
        
        cost_cents = int(quantity * unit_price)
        
        return {
            "cost_cents": cost_cents,
            "unit_price_cents": unit_price,
            "pricing_tier": tier.value,
            "free_tier_used": free_allowance > 0
        }
    
    async def _get_active_subscription(
        self,
        workspace_id: str,
        db: Optional[AsyncSession]
    ) -> Optional[Any]:
        """Get active subscription for workspace"""
        
        # Try cache first
        cached = await cache_service.get(f"subscription:active:{workspace_id}")
        if cached:
            return cached
        
        # Would query database in production
        return None
    
    async def _record_stripe_usage(
        self,
        subscription_id: str,
        usage_type: UsageType,
        quantity: Decimal,
        cost_cents: int
    ):
        """Record usage in Stripe for billing"""
        
        if not hasattr(settings, 'STRIPE_API_KEY'):
            return
        
        try:
            # Create usage record in Stripe
            stripe.SubscriptionItem.create_usage_record(
                subscription_item=subscription_id,
                quantity=int(quantity),
                timestamp=int(datetime.utcnow().timestamp()),
                action="increment"
            )
        except Exception as e:
            logger.error(f"Failed to record Stripe usage: {str(e)}")
    
    async def _check_cost_alerts(self, workspace_id: str):
        """Check and trigger cost alerts"""
        
        alerts = await cache_service.get(f"usage:alerts:{workspace_id}")
        if not alerts:
            return
        
        # Get current month costs
        current_usage = await self.get_current_usage(workspace_id)
        total_cost = current_usage["total_cost"]["cents"]
        
        for alert in alerts:
            if not alert.get("enabled"):
                continue
            
            if alert["type"] == "cost_threshold":
                if total_cost >= alert["threshold"]:
                    await self._trigger_alert(workspace_id, alert, {
                        "current_cost": total_cost,
                        "threshold": alert["threshold"]
                    })
    
    async def _trigger_alert(
        self,
        workspace_id: str,
        alert: Dict[str, Any],
        data: Dict[str, Any]
    ):
        """Trigger usage alert action"""
        
        logger.warning(
            f"Usage alert triggered for workspace {workspace_id}: "
            f"{alert['type']} - {data}"
        )
        
        # Implement alert actions (email, webhook, etc.)
        if alert["action"] == "email":
            # Send email notification
            pass
        elif alert["action"] == "webhook":
            # Call webhook
            pass
        elif alert["action"] == "api_limit":
            # Implement rate limiting
            pass
    
    async def _get_usage_by_type(
        self,
        workspace_id: str,
        usage_type: UsageType,
        start_date: datetime,
        end_date: datetime
    ) -> Dict[str, Any]:
        """Get usage data for specific type"""
        
        # Aggregate from cache or database
        cache_key = f"usage:type:{workspace_id}:{usage_type.value}:{start_date.date()}"
        cached = await cache_service.get(cache_key)
        
        if cached:
            return cached
        
        # In production, query from database
        # For now, return sample data
        quantity = 0
        cost_cents = 0
        
        result = {
            "usage_type": usage_type.value,
            "quantity": quantity,
            "unit": self.base_prices.get(usage_type, {}).get("unit", "unit"),
            "cost_cents": cost_cents,
            "cost_formatted": f"${cost_cents / 100:.2f}"
        }
        
        # Cache for 1 hour
        await cache_service.set(cache_key, result, ttl=3600)
        
        return result
    
    async def _get_month_usage(
        self,
        workspace_id: str,
        usage_type: UsageType
    ) -> Decimal:
        """Get current month usage for type"""
        
        cache_key = f"usage:month:{workspace_id}:{usage_type.value}:{datetime.utcnow().strftime('%Y-%m')}"
        cached = await cache_service.get(cache_key)
        
        if cached:
            return Decimal(str(cached))
        
        # In production, query from database
        return Decimal("0")
    
    async def _get_free_tier_usage(
        self,
        workspace_id: str,
        start_date: datetime
    ) -> Dict[str, Any]:
        """Get free tier usage status"""
        
        free_tier_status = {}
        
        for usage_type, allowance in self.free_tier_allowances.items():
            if allowance > 0:
                current_usage = await self._get_month_usage(
                    workspace_id,
                    usage_type
                )
                
                free_tier_status[usage_type.value] = {
                    "allowance": allowance,
                    "used": float(current_usage),
                    "remaining": max(0, allowance - float(current_usage)),
                    "percentage_used": (float(current_usage) / allowance * 100) if allowance > 0 else 0
                }
        
        return free_tier_status
    
    async def _calculate_usage_projections(
        self,
        workspace_id: str,
        current_usage: Dict[str, Any],
        start_date: datetime,
        end_date: datetime
    ) -> Dict[str, Any]:
        """Calculate usage projections"""
        
        days_elapsed = (end_date - start_date).days or 1
        days_in_month = 30  # Simplified
        
        projected_usage = {}
        projected_cost = 0
        
        for usage_type, usage_data in current_usage.items():
            daily_rate = usage_data["quantity"] / days_elapsed
            projected_quantity = daily_rate * days_in_month
            
            # Calculate projected cost
            cost_data = await self._calculate_usage_cost(
                workspace_id,
                UsageType(usage_type),
                Decimal(str(projected_quantity - usage_data["quantity"]))
            )
            
            projected_total_cost = usage_data["cost_cents"] + cost_data["cost_cents"]
            projected_cost += projected_total_cost
            
            projected_usage[usage_type] = {
                "current_quantity": usage_data["quantity"],
                "daily_rate": daily_rate,
                "projected_quantity": projected_quantity,
                "projected_cost_cents": projected_total_cost,
                "projected_cost_formatted": f"${projected_total_cost / 100:.2f}"
            }
        
        return {
            "projections_by_type": projected_usage,
            "total_projected_cost": {
                "cents": projected_cost,
                "formatted": f"${projected_cost / 100:.2f}"
            },
            "days_remaining": days_in_month - days_elapsed
        }
    
    async def _get_cost_optimizations(
        self,
        workspace_id: str,
        usage_summary: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Get cost optimization suggestions"""
        
        optimizations = []
        
        # Check for tier optimization opportunities
        for usage_type_str, usage_data in usage_summary.items():
            usage_type = UsageType(usage_type_str)
            current_quantity = usage_data["quantity"]
            
            # Check if close to next tier threshold
            if 800 < current_quantity < 1000:
                optimizations.append({
                    "type": "tier_optimization",
                    "usage_type": usage_type_str,
                    "suggestion": f"Increase {usage_type_str} usage by {1001 - current_quantity} to reach Tier 2 pricing",
                    "potential_savings": "20% on future usage"
                })
        
        return optimizations
    
    async def _monitor_usage_alerts(self, workspace_id: str):
        """Monitor usage alerts continuously"""
        
        while True:
            try:
                await self._check_cost_alerts(workspace_id)
                await asyncio.sleep(300)  # Check every 5 minutes
            except Exception as e:
                logger.error(f"Alert monitoring error: {str(e)}")
                await asyncio.sleep(60)
    
    async def _simple_usage_forecast(
        self,
        workspace_id: str,
        historical_usage: Dict[str, Any],
        forecast_days: int
    ) -> Dict[str, Any]:
        """Simple linear forecast fallback"""
        
        # Calculate average daily usage
        usage_forecasts = {}
        total_cost = 0
        
        for usage_type, usage_data in historical_usage["usage_by_type"].items():
            daily_avg = usage_data["quantity"] / 90  # 90 days history
            forecasted = daily_avg * forecast_days
            
            cost_data = await self._calculate_usage_cost(
                workspace_id,
                UsageType(usage_type),
                Decimal(str(forecasted))
            )
            
            usage_forecasts[usage_type] = {
                "current_rate": daily_avg,
                "forecasted_total": forecasted,
                "trend": "stable",
                "forecasted_cost": cost_data
            }
            
            total_cost += cost_data["cost_cents"]
        
        return {
            "workspace_id": workspace_id,
            "forecast_period": {
                "days": forecast_days
            },
            "usage_forecasts": usage_forecasts,
            "total_forecasted_cost": {
                "cents": total_cost,
                "formatted": f"${total_cost / 100:.2f}"
            },
            "model_confidence": 0.6,
            "method": "linear_projection"
        }
    
    async def _get_forecast_recommendations(
        self,
        workspace_id: str,
        usage_forecasts: Dict[str, Any],
        total_cost: int
    ) -> List[Dict[str, Any]]:
        """Get recommendations based on forecast"""
        
        recommendations = []
        
        # Check for high growth usage types
        for usage_type, forecast in usage_forecasts.items():
            if forecast.get("trend") == "increasing":
                recommendations.append({
                    "type": "growth_alert",
                    "usage_type": usage_type,
                    "message": f"{usage_type} usage is trending upward",
                    "action": "Consider volume discounts or optimization"
                })
        
        # Check total cost threshold
        if total_cost > 100000:  # $1000
            recommendations.append({
                "type": "cost_alert",
                "message": "Projected costs exceed $1000",
                "action": "Review usage patterns and consider enterprise pricing"
            })
        
        return recommendations
    
    async def _rule_based_optimizations(
        self,
        workspace_id: str,
        current_usage: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Fallback rule-based optimizations"""
        
        optimizations = []
        total_savings = 0
        
        # Basic optimization rules
        for usage_type, usage_data in current_usage["usage_by_type"].items():
            cost = usage_data["cost_cents"]
            
            # High-cost usage types
            if cost > 10000:  # $100
                optimizations.append({
                    "id": str(uuid.uuid4()),
                    "usage_type": usage_type,
                    "action": "reduce_usage",
                    "description": f"High cost detected for {usage_type}",
                    "implementation_steps": [
                        "Review usage patterns",
                        "Implement caching",
                        "Batch operations"
                    ],
                    "estimated_savings": {
                        "cents": int(cost * 0.2),
                        "formatted": f"${cost * 0.2 / 100:.2f}",
                        "percentage": 20
                    },
                    "effort": "medium",
                    "impact": "high",
                    "priority": 1
                })
                total_savings += int(cost * 0.2)
        
        return {
            "workspace_id": workspace_id,
            "optimizations": optimizations,
            "potential_savings": {
                "cents": total_savings,
                "formatted": f"${total_savings / 100:.2f}"
            }
        }
    
    async def _get_automated_optimizations(
        self,
        workspace_id: str,
        optimizations: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Get automated optimization options"""
        
        automated = []
        
        for opt in optimizations:
            if opt["effort"] == "low" and opt["impact"] in ["high", "medium"]:
                automated.append({
                    "optimization_id": opt["id"],
                    "automation_available": True,
                    "one_click_apply": True,
                    "estimated_time": "< 1 minute",
                    "risk": "low"
                })
        
        return automated
    
    def _estimate_implementation_timeline(
        self,
        optimizations: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Estimate timeline for implementing optimizations"""
        
        total_hours = 0
        
        effort_hours = {
            "low": 1,
            "medium": 4,
            "high": 8
        }
        
        for opt in optimizations:
            total_hours += effort_hours.get(opt["effort"], 4)
        
        return {
            "total_hours": total_hours,
            "recommended_pace": "2-4 optimizations per week",
            "estimated_completion": f"{total_hours / 20} weeks"  # 20 hours per week
        }
    
    async def _auto_optimization_monitor(self, workspace_id: str):
        """Monitor and apply auto-optimizations"""
        
        while True:
            try:
                config = await cache_service.get(
                    f"usage:auto_optimization:{workspace_id}"
                )
                
                if not config or not config.get("enabled"):
                    break
                
                # Apply optimization rules
                for rule in config["rules"]:
                    if rule["type"] == "usage_limit":
                        await self._apply_usage_limit(workspace_id, rule)
                    elif rule["type"] == "cost_limit":
                        await self._apply_cost_limit(workspace_id, rule)
                    elif rule["type"] == "auto_scale":
                        await self._apply_auto_scale(workspace_id, rule)
                
                # Update last optimization time
                config["last_optimization"] = datetime.utcnow().isoformat()
                await cache_service.set(
                    f"usage:auto_optimization:{workspace_id}",
                    config,
                    ttl=None
                )
                
                await asyncio.sleep(3600)  # Check hourly
                
            except Exception as e:
                logger.error(f"Auto-optimization error: {str(e)}")
                await asyncio.sleep(300)
    
    async def _apply_usage_limit(
        self,
        workspace_id: str,
        rule: Dict[str, Any]
    ):
        """Apply usage limit rule"""
        
        usage_type = UsageType(rule["usage_type"])
        current_usage = await self._get_month_usage(workspace_id, usage_type)
        
        if current_usage >= rule["limit"]:
            if rule["action"] == "throttle":
                # Implement throttling
                await cache_service.set(
                    f"usage:throttle:{workspace_id}:{usage_type.value}",
                    True,
                    ttl=3600
                )
            elif rule["action"] == "block":
                # Block further usage
                await cache_service.set(
                    f"usage:blocked:{workspace_id}:{usage_type.value}",
                    True,
                    ttl=86400
                )
    
    async def _apply_cost_limit(
        self,
        workspace_id: str,
        rule: Dict[str, Any]
    ):
        """Apply cost limit rule"""
        
        # Get period cost
        if rule["period"] == "daily":
            start_date = datetime.utcnow().replace(hour=0, minute=0, second=0)
        elif rule["period"] == "weekly":
            start_date = datetime.utcnow() - timedelta(days=7)
        else:  # monthly
            start_date = datetime.utcnow().replace(day=1)
        
        usage = await self.get_current_usage(workspace_id, start_date)
        
        if usage["total_cost"]["cents"] >= rule["limit_cents"]:
            # Trigger action
            await self._trigger_alert(workspace_id, rule, {
                "current_cost": usage["total_cost"]["cents"],
                "limit": rule["limit_cents"]
            })
    
    async def _apply_auto_scale(
        self,
        workspace_id: str,
        rule: Dict[str, Any]
    ):
        """Apply auto-scaling rule"""
        
        # This would integrate with infrastructure scaling
        logger.info(f"Auto-scale rule applied for {workspace_id}")
    
    async def _get_historical_usage_trends(
        self,
        workspace_id: str,
        days: int
    ) -> Dict[str, Any]:
        """Get historical usage trends"""
        
        # In production, query from time-series database
        return {
            "period_days": days,
            "trends": {}
        }
    
    async def _basic_usage_insights(
        self,
        workspace_id: str,
        usage_data: Dict[str, Any],
        historical_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate basic usage insights"""
        
        insights = {
            "usage_patterns": {
                "summary": "Usage analysis based on current data",
                "details": [
                    "Most used features identified",
                    "Peak usage times detected"
                ]
            },
            "cost_drivers": {
                "summary": "Primary cost contributors",
                "details": []
            }
        }
        
        # Identify top cost drivers
        cost_drivers = []
        for usage_type, data in usage_data["usage_by_type"].items():
            cost_drivers.append({
                "type": usage_type,
                "cost": data["cost_cents"],
                "percentage": (data["cost_cents"] / usage_data["total_cost"]["cents"] * 100) if usage_data["total_cost"]["cents"] > 0 else 0
            })
        
        cost_drivers.sort(key=lambda x: x["cost"], reverse=True)
        insights["cost_drivers"]["details"] = cost_drivers[:5]
        
        return {
            "workspace_id": workspace_id,
            "insights": insights,
            "generated_at": datetime.utcnow().isoformat()
        }
    
    async def _get_insight_recommendations(
        self,
        workspace_id: str,
        insight_type: str,
        insight_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Get recommendations for specific insight"""
        
        recommendations = []
        
        if insight_type == "cost_drivers":
            # Recommend optimizations for high-cost items
            recommendations.append({
                "action": "optimize_high_cost_usage",
                "priority": "high",
                "estimated_impact": "20-30% cost reduction"
            })
        
        return recommendations
    
    def _generate_insight_visualizations(
        self,
        insight_type: str,
        insight_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate visualization configs for insights"""
        
        if insight_type == "usage_patterns":
            return {
                "chart_type": "time_series",
                "data_points": insight_data.get("metrics", {})
            }
        elif insight_type == "cost_drivers":
            return {
                "chart_type": "pie_chart",
                "data_points": insight_data.get("details", [])
            }
        
        return {}


# Global instance
usage_billing_service = UsageBillingService()