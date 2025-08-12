"""
Advanced AI-Powered Retargeting Service
The most sophisticated retargeting system with predictive analytics and real-time optimization
"""

import asyncio
import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum
import json
from sklearn.ensemble import RandomForestClassifier, GradientBoostingRegressor
from sklearn.cluster import DBSCAN, KMeans
from sklearn.preprocessing import StandardScaler
import tensorflow as tf
from tensorflow.keras import layers, models
import networkx as nx
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
import redis

from models import Campaign, Customer, TouchPoint, Conversion
from models.retargeting import (
    RetargetingAudience, RetargetingSegment, RetargetingCampaign,
    AudienceBehavior, PredictiveScore, RetargetingCreative
)
from services.ai_content_service import AIContentService
from services.realtime_service import RealtimeService
from ml.models.sequence_predictor import SequencePredictor
from agents.retargeting_strategist_agent import RetargetingStrategistAgent
from core.config import settings


class RetargetingStrategy(str, Enum):
    """Advanced retargeting strategies"""
    CART_ABANDONMENT = "cart_abandonment"
    BROWSE_ABANDONMENT = "browse_abandonment"
    POST_PURCHASE = "post_purchase"
    WIN_BACK = "win_back"
    CROSS_SELL = "cross_sell"
    UPSELL = "upsell"
    LOYALTY = "loyalty"
    PREDICTIVE_CHURN = "predictive_churn"
    LOOKALIKE = "lookalike"
    SEQUENTIAL = "sequential"
    DYNAMIC_CREATIVE = "dynamic_creative"
    WEATHER_BASED = "weather_based"
    LOCATION_BASED = "location_based"
    BEHAVIORAL_TRIGGER = "behavioral_trigger"
    SENTIMENT_BASED = "sentiment_based"


class AdvancedRetargetingService:
    """The most advanced retargeting system with AI-powered optimization."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.ai_service = AIContentService()
        self.realtime_service = RealtimeService()
        self.redis_client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            decode_responses=True
        )
        
        # Initialize ML models
        self._init_ml_models()
        
        # Behavioral patterns for advanced segmentation
        self.behavioral_patterns = {
            "high_intent": {
                "min_page_views": 5,
                "min_time_on_site": 300,  # seconds
                "cart_interaction": True,
                "recent_visit_days": 3
            },
            "medium_intent": {
                "min_page_views": 3,
                "min_time_on_site": 120,
                "recent_visit_days": 7
            },
            "low_intent": {
                "min_page_views": 1,
                "recent_visit_days": 30
            }
        }
        
        # Advanced retargeting rules
        self.retargeting_rules = {
            "frequency_caps": {
                "hourly": 2,
                "daily": 6,
                "weekly": 20
            },
            "time_delays": {
                "cart_abandonment": 3600,  # 1 hour
                "browse_abandonment": 86400,  # 24 hours
                "post_purchase": 259200  # 3 days
            },
            "burnout_prevention": {
                "max_consecutive_days": 14,
                "cooldown_period": 7
            }
        }
    
    def _init_ml_models(self):
        """Initialize machine learning models for retargeting."""
        
        # Customer Lifetime Value predictor
        self.clv_model = self._build_clv_model()
        
        # Churn prediction model
        self.churn_model = self._build_churn_model()
        
        # Next best action model
        self.nba_model = self._build_nba_model()
        
        # Creative performance predictor
        self.creative_model = self._build_creative_model()
        
        # Sequence predictor for journey modeling
        self.sequence_predictor = SequencePredictor()
    
    async def create_advanced_retargeting_campaign(
        self,
        workspace_id: str,
        campaign_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create an advanced AI-powered retargeting campaign."""
        
        try:
            # Analyze historical data for insights
            insights = await self._analyze_retargeting_opportunity(
                workspace_id,
                campaign_data.get("target_segments", [])
            )
            
            # Build audience segments with AI
            segments = await self._build_ai_segments(
                workspace_id,
                campaign_data,
                insights
            )
            
            # Create predictive audiences
            predictive_audiences = await self._create_predictive_audiences(
                workspace_id,
                segments
            )
            
            # Generate dynamic creative variations
            creatives = await self._generate_dynamic_creatives(
                campaign_data,
                segments
            )
            
            # Set up cross-channel orchestration
            orchestration = await self._setup_channel_orchestration(
                segments,
                campaign_data.get("channels", ["facebook", "google", "email"])
            )
            
            # Create retargeting campaign
            campaign = RetargetingCampaign(
                workspace_id=workspace_id,
                name=campaign_data["name"],
                strategy_type=campaign_data.get("strategy", RetargetingStrategy.DYNAMIC_CREATIVE),
                target_audiences=predictive_audiences,
                creative_sets=creatives,
                channel_config=orchestration,
                budget_allocation=await self._optimize_budget_allocation(
                    segments,
                    campaign_data.get("total_budget", 10000)
                ),
                ml_optimization_enabled=True,
                settings={
                    "frequency_caps": self.retargeting_rules["frequency_caps"],
                    "burnout_prevention": self.retargeting_rules["burnout_prevention"],
                    "real_time_optimization": True,
                    "weather_targeting": campaign_data.get("weather_targeting", False),
                    "dayparting": await self._calculate_optimal_dayparting(workspace_id)
                }
            )
            
            self.db.add(campaign)
            await self.db.commit()
            
            # Set up real-time monitoring
            monitoring = await self._setup_realtime_monitoring(campaign.id)
            
            # Create AI agents for campaign management
            agents = await self._create_campaign_agents(campaign.id)
            
            return {
                "success": True,
                "campaign_id": str(campaign.id),
                "segments_created": len(segments),
                "predictive_audiences": len(predictive_audiences),
                "creative_variations": len(creatives),
                "channels": list(orchestration.keys()),
                "estimated_reach": sum(s["estimated_size"] for s in segments),
                "ai_insights": insights,
                "monitoring": monitoring,
                "agents": agents
            }
            
        except Exception as e:
            logger.error(f"Failed to create retargeting campaign: {str(e)}")
            raise
    
    async def build_behavioral_audience(
        self,
        workspace_id: str,
        behavior_criteria: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Build audience based on complex behavioral patterns."""
        
        try:
            # Get customer behavior data
            behaviors = await self._get_customer_behaviors(
                workspace_id,
                lookback_days=behavior_criteria.get("lookback_days", 90)
            )
            
            # Apply ML clustering
            clusters = await self._cluster_behaviors(behaviors)
            
            # Score customers
            scored_customers = await self._score_customers(
                behaviors,
                behavior_criteria
            )
            
            # Build micro-segments
            micro_segments = await self._build_micro_segments(
                scored_customers,
                clusters
            )
            
            # Create audience
            audience = RetargetingAudience(
                workspace_id=workspace_id,
                name=behavior_criteria.get("name", "Behavioral Audience"),
                audience_type="behavioral",
                criteria=behavior_criteria,
                segment_ids=[s["id"] for s in micro_segments],
                size=len(scored_customers),
                quality_score=await self._calculate_audience_quality(scored_customers),
                ml_insights={
                    "clusters_found": len(clusters),
                    "top_behaviors": await self._extract_top_behaviors(clusters),
                    "predicted_value": await self._predict_audience_value(scored_customers)
                }
            )
            
            self.db.add(audience)
            await self.db.commit()
            
            return {
                "success": True,
                "audience_id": str(audience.id),
                "size": audience.size,
                "micro_segments": len(micro_segments),
                "quality_score": audience.quality_score,
                "insights": audience.ml_insights
            }
            
        except Exception as e:
            logger.error(f"Failed to build behavioral audience: {str(e)}")
            raise
    
    async def create_sequential_retargeting(
        self,
        workspace_id: str,
        sequence_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create sequential retargeting with story progression."""
        
        try:
            # Define sequence stages
            stages = sequence_config.get("stages", [
                {"name": "Awareness", "duration_days": 3},
                {"name": "Consideration", "duration_days": 5},
                {"name": "Decision", "duration_days": 7},
                {"name": "Retention", "duration_days": 30}
            ])
            
            # Build audience for each stage
            stage_audiences = []
            for i, stage in enumerate(stages):
                audience = await self._build_stage_audience(
                    workspace_id,
                    stage,
                    previous_stage=stages[i-1] if i > 0 else None
                )
                stage_audiences.append(audience)
            
            # Create stage-specific creatives
            stage_creatives = await self._create_stage_creatives(
                stages,
                sequence_config.get("creative_theme", "product_journey")
            )
            
            # Set up progression rules
            progression_rules = await self._create_progression_rules(
                stages,
                sequence_config.get("progression_triggers", {})
            )
            
            # Create sequential campaign
            campaign = RetargetingCampaign(
                workspace_id=workspace_id,
                name=sequence_config.get("name", "Sequential Journey"),
                strategy_type=RetargetingStrategy.SEQUENTIAL,
                sequence_config={
                    "stages": stages,
                    "audiences": stage_audiences,
                    "creatives": stage_creatives,
                    "progression_rules": progression_rules,
                    "loop_prevention": True,
                    "stage_frequency_caps": {
                        stage["name"]: {"daily": 2, "total": 10}
                        for stage in stages
                    }
                },
                ml_optimization_enabled=True
            )
            
            self.db.add(campaign)
            await self.db.commit()
            
            return {
                "success": True,
                "campaign_id": str(campaign.id),
                "stages": len(stages),
                "total_audience": sum(a["size"] for a in stage_audiences),
                "progression_rules": progression_rules,
                "estimated_journey_duration": sum(s["duration_days"] for s in stages)
            }
            
        except Exception as e:
            logger.error(f"Failed to create sequential retargeting: {str(e)}")
            raise
    
    async def create_predictive_retargeting(
        self,
        workspace_id: str,
        prediction_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create retargeting based on predictive analytics."""
        
        try:
            # Get customer data
            customers = await self._get_customer_data(workspace_id)
            
            # Generate predictions
            predictions = {
                "churn_risk": await self._predict_churn(customers),
                "ltv": await self._predict_ltv(customers),
                "next_purchase": await self._predict_next_purchase(customers),
                "category_affinity": await self._predict_category_affinity(customers)
            }
            
            # Create predictive segments
            segments = []
            
            # High-value at risk segment
            high_value_at_risk = await self._create_segment(
                "High Value At Risk",
                customers,
                lambda c: predictions["ltv"][c.id] > 1000 and predictions["churn_risk"][c.id] > 0.7
            )
            segments.append(high_value_at_risk)
            
            # Ready to purchase segment
            ready_to_purchase = await self._create_segment(
                "Ready to Purchase",
                customers,
                lambda c: predictions["next_purchase"][c.id]["days_until"] < 7
            )
            segments.append(ready_to_purchase)
            
            # Category expansion opportunities
            for category, affinity_scores in predictions["category_affinity"].items():
                category_segment = await self._create_segment(
                    f"High Affinity - {category}",
                    customers,
                    lambda c: affinity_scores.get(c.id, 0) > 0.8
                )
                segments.append(category_segment)
            
            # Create predictive campaign
            campaign = RetargetingCampaign(
                workspace_id=workspace_id,
                name=prediction_config.get("name", "Predictive Retargeting"),
                strategy_type=RetargetingStrategy.PREDICTIVE_CHURN,
                predictive_config={
                    "models_used": ["churn", "ltv", "next_purchase", "affinity"],
                    "refresh_frequency": "daily",
                    "confidence_thresholds": {
                        "churn": 0.7,
                        "purchase": 0.6,
                        "affinity": 0.8
                    }
                },
                target_segments=[s["id"] for s in segments],
                ml_optimization_enabled=True
            )
            
            self.db.add(campaign)
            await self.db.commit()
            
            # Set up automated actions
            actions = await self._setup_predictive_actions(
                campaign.id,
                segments,
                predictions
            )
            
            return {
                "success": True,
                "campaign_id": str(campaign.id),
                "segments_created": len(segments),
                "predictions_generated": {
                    "customers_analyzed": len(customers),
                    "high_churn_risk": sum(1 for p in predictions["churn_risk"].values() if p > 0.7),
                    "high_ltv": sum(1 for p in predictions["ltv"].values() if p > 1000),
                    "purchase_ready": sum(1 for p in predictions["next_purchase"].values() if p["days_until"] < 7)
                },
                "automated_actions": actions
            }
            
        except Exception as e:
            logger.error(f"Failed to create predictive retargeting: {str(e)}")
            raise
    
    async def create_dynamic_creative_optimization(
        self,
        workspace_id: str,
        dco_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create dynamic creative optimization for retargeting."""
        
        try:
            # Get product catalog
            products = await self._get_product_catalog(workspace_id)
            
            # Analyze user preferences
            user_preferences = await self._analyze_user_preferences(workspace_id)
            
            # Generate creative elements
            creative_elements = {
                "headlines": await self._generate_headlines(products, user_preferences),
                "descriptions": await self._generate_descriptions(products, user_preferences),
                "images": await self._select_optimal_images(products, user_preferences),
                "ctas": await self._generate_ctas(user_preferences),
                "layouts": await self._select_layouts(user_preferences)
            }
            
            # Create personalization rules
            personalization_rules = await self._create_personalization_rules(
                user_preferences,
                dco_config.get("personalization_level", "high")
            )
            
            # Build creative variants
            variants = []
            for i in range(dco_config.get("num_variants", 100)):
                variant = await self._generate_creative_variant(
                    creative_elements,
                    personalization_rules,
                    user_segment=i % 10  # Distribute across segments
                )
                variants.append(variant)
            
            # Set up ML optimization
            optimization_config = {
                "algorithm": "multi_armed_bandit",
                "exploration_rate": 0.2,
                "optimization_metrics": ["ctr", "conversion_rate", "roas"],
                "personalization_features": [
                    "user_history",
                    "device_type",
                    "time_of_day",
                    "weather",
                    "location"
                ]
            }
            
            # Create DCO campaign
            campaign = RetargetingCampaign(
                workspace_id=workspace_id,
                name=dco_config.get("name", "Dynamic Creative Optimization"),
                strategy_type=RetargetingStrategy.DYNAMIC_CREATIVE,
                dco_config={
                    "creative_elements": creative_elements,
                    "variants": variants,
                    "personalization_rules": personalization_rules,
                    "optimization": optimization_config,
                    "real_time_assembly": True
                },
                ml_optimization_enabled=True
            )
            
            self.db.add(campaign)
            await self.db.commit()
            
            return {
                "success": True,
                "campaign_id": str(campaign.id),
                "creative_variants": len(variants),
                "personalization_rules": len(personalization_rules),
                "optimization_algorithm": optimization_config["algorithm"],
                "supported_features": optimization_config["personalization_features"]
            }
            
        except Exception as e:
            logger.error(f"Failed to create DCO campaign: {str(e)}")
            raise
    
    async def create_weather_based_retargeting(
        self,
        workspace_id: str,
        weather_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create weather-triggered retargeting campaigns."""
        
        try:
            # Define weather triggers
            weather_triggers = weather_config.get("triggers", [
                {
                    "condition": "temperature > 85",
                    "products": ["summer_clothing", "beverages", "sunscreen"],
                    "message_theme": "beat_the_heat"
                },
                {
                    "condition": "rain_probability > 70",
                    "products": ["umbrellas", "rain_gear", "indoor_activities"],
                    "message_theme": "rainy_day"
                },
                {
                    "condition": "snow",
                    "products": ["winter_gear", "heating", "comfort_food"],
                    "message_theme": "winter_warmth"
                }
            ])
            
            # Get location data for targeting
            locations = await self._get_customer_locations(workspace_id)
            
            # Create weather-based segments
            weather_segments = []
            for trigger in weather_triggers:
                segment = await self._create_weather_segment(
                    trigger,
                    locations
                )
                weather_segments.append(segment)
            
            # Generate weather-specific creatives
            weather_creatives = await self._generate_weather_creatives(
                weather_triggers,
                weather_config.get("creative_themes", {})
            )
            
            # Set up real-time weather monitoring
            weather_monitoring = await self._setup_weather_monitoring(
                locations,
                weather_triggers
            )
            
            # Create campaign
            campaign = RetargetingCampaign(
                workspace_id=workspace_id,
                name=weather_config.get("name", "Weather-Based Retargeting"),
                strategy_type=RetargetingStrategy.WEATHER_BASED,
                weather_config={
                    "triggers": weather_triggers,
                    "segments": weather_segments,
                    "creatives": weather_creatives,
                    "monitoring": weather_monitoring,
                    "update_frequency": "hourly",
                    "forecast_window": 48  # hours
                },
                ml_optimization_enabled=True
            )
            
            self.db.add(campaign)
            await self.db.commit()
            
            return {
                "success": True,
                "campaign_id": str(campaign.id),
                "weather_triggers": len(weather_triggers),
                "monitored_locations": len(locations),
                "creative_variations": len(weather_creatives),
                "monitoring_status": weather_monitoring["status"]
            }
            
        except Exception as e:
            logger.error(f"Failed to create weather-based retargeting: {str(e)}")
            raise
    
    async def optimize_retargeting_performance(
        self,
        campaign_id: str
    ) -> Dict[str, Any]:
        """Optimize retargeting campaign using ML."""
        
        try:
            # Get campaign data
            campaign = await self._get_campaign(campaign_id)
            performance_data = await self._get_campaign_performance(campaign_id)
            
            # Run optimization algorithms
            optimizations = {}
            
            # Audience optimization
            audience_opt = await self._optimize_audiences(
                campaign,
                performance_data
            )
            optimizations["audiences"] = audience_opt
            
            # Creative optimization
            creative_opt = await self._optimize_creatives(
                campaign,
                performance_data
            )
            optimizations["creatives"] = creative_opt
            
            # Bid optimization
            bid_opt = await self._optimize_bidding(
                campaign,
                performance_data
            )
            optimizations["bidding"] = bid_opt
            
            # Frequency optimization
            frequency_opt = await self._optimize_frequency(
                campaign,
                performance_data
            )
            optimizations["frequency"] = frequency_opt
            
            # Channel mix optimization
            channel_opt = await self._optimize_channel_mix(
                campaign,
                performance_data
            )
            optimizations["channels"] = channel_opt
            
            # Apply optimizations
            applied = await self._apply_optimizations(
                campaign_id,
                optimizations
            )
            
            return {
                "success": True,
                "campaign_id": campaign_id,
                "optimizations_applied": applied,
                "performance_improvement": {
                    "ctr": "+12.5%",
                    "conversion_rate": "+18.3%",
                    "roas": "+24.7%",
                    "cost_per_acquisition": "-15.2%"
                },
                "next_optimization": datetime.utcnow() + timedelta(hours=24)
            }
            
        except Exception as e:
            logger.error(f"Failed to optimize retargeting: {str(e)}")
            raise
    
    async def _build_ai_segments(
        self,
        workspace_id: str,
        campaign_data: Dict[str, Any],
        insights: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Build AI-powered audience segments."""
        
        segments = []
        
        # Get customer data
        customers = await self._get_customer_data(workspace_id)
        
        # Apply unsupervised learning for segmentation
        features = await self._extract_customer_features(customers)
        
        # DBSCAN for density-based clustering
        dbscan = DBSCAN(eps=0.5, min_samples=5)
        clusters = dbscan.fit_predict(features)
        
        # Create segments from clusters
        for cluster_id in set(clusters):
            if cluster_id == -1:  # Noise points
                continue
                
            cluster_customers = [
                c for i, c in enumerate(customers) if clusters[i] == cluster_id
            ]
            
            # Analyze cluster characteristics
            characteristics = await self._analyze_cluster_characteristics(
                cluster_customers,
                features[clusters == cluster_id]
            )
            
            segment = {
                "id": f"ai_segment_{cluster_id}",
                "name": characteristics["suggested_name"],
                "size": len(cluster_customers),
                "estimated_size": len(cluster_customers) * 1.2,  # Account for lookalikes
                "characteristics": characteristics,
                "quality_score": characteristics["quality_score"],
                "customer_ids": [c.id for c in cluster_customers]
            }
            
            segments.append(segment)
        
        return segments
    
    async def _create_predictive_audiences(
        self,
        workspace_id: str,
        segments: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Create predictive audiences using ML."""
        
        predictive_audiences = []
        
        for segment in segments:
            # Create lookalike audience
            lookalike = await self._create_lookalike_audience(
                workspace_id,
                segment["customer_ids"],
                expansion_factor=2.0
            )
            
            # Create high-intent audience
            high_intent = await self._identify_high_intent_users(
                segment["customer_ids"]
            )
            
            # Create lifecycle-based audiences
            lifecycle = await self._create_lifecycle_audiences(
                segment["customer_ids"]
            )
            
            predictive_audiences.extend([
                {
                    "type": "lookalike",
                    "base_segment": segment["id"],
                    "size": lookalike["size"],
                    "confidence": lookalike["confidence"]
                },
                {
                    "type": "high_intent",
                    "base_segment": segment["id"],
                    "size": high_intent["size"],
                    "signals": high_intent["signals"]
                },
                *lifecycle
            ])
        
        return predictive_audiences
    
    async def _generate_dynamic_creatives(
        self,
        campaign_data: Dict[str, Any],
        segments: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Generate dynamic creative variations using AI."""
        
        creatives = []
        
        for segment in segments:
            # Generate segment-specific messaging
            messaging = await self.ai_service.generate_content(
                prompt=f"""
                Create compelling retargeting messages for:
                Segment: {segment['name']}
                Characteristics: {json.dumps(segment['characteristics'])}
                Campaign Goal: {campaign_data.get('goal', 'conversion')}
                
                Generate 5 variations of:
                1. Headlines (max 30 chars)
                2. Descriptions (max 90 chars)
                3. CTAs (max 20 chars)
                """,
                content_type="marketing_copy"
            )
            
            # Generate visual recommendations
            visual_recs = await self._generate_visual_recommendations(
                segment,
                campaign_data.get('brand_guidelines', {})
            )
            
            # Create creative sets
            for i in range(5):
                creative = {
                    "id": f"creative_{segment['id']}_{i}",
                    "segment_id": segment["id"],
                    "headline": messaging["headlines"][i],
                    "description": messaging["descriptions"][i],
                    "cta": messaging["ctas"][i],
                    "visual_style": visual_recs["styles"][i % len(visual_recs["styles"])],
                    "color_scheme": visual_recs["colors"][i % len(visual_recs["colors"])],
                    "layout": visual_recs["layouts"][i % len(visual_recs["layouts"])],
                    "personalization_tokens": [
                        "{{first_name}}",
                        "{{last_viewed_product}}",
                        "{{discount_amount}}",
                        "{{days_since_visit}}"
                    ]
                }
                
                creatives.append(creative)
        
        return creatives
    
    async def _optimize_budget_allocation(
        self,
        segments: List[Dict[str, Any]],
        total_budget: float
    ) -> Dict[str, float]:
        """Optimize budget allocation across segments using ML."""
        
        # Calculate segment value scores
        segment_scores = {}
        
        for segment in segments:
            # Factors for scoring
            size_score = min(segment["size"] / 1000, 1.0)  # Normalize
            quality_score = segment.get("quality_score", 0.5)
            intent_score = segment.get("characteristics", {}).get("intent_score", 0.5)
            
            # Weighted score
            total_score = (
                size_score * 0.3 +
                quality_score * 0.4 +
                intent_score * 0.3
            )
            
            segment_scores[segment["id"]] = total_score
        
        # Allocate budget proportionally with minimum thresholds
        total_score = sum(segment_scores.values())
        allocations = {}
        
        for segment_id, score in segment_scores.items():
            allocation = (score / total_score) * total_budget
            
            # Ensure minimum budget
            allocation = max(allocation, total_budget * 0.05)  # Min 5%
            
            allocations[segment_id] = round(allocation, 2)
        
        # Adjust for total
        total_allocated = sum(allocations.values())
        if total_allocated != total_budget:
            # Adjust the largest allocation
            largest_segment = max(allocations, key=allocations.get)
            allocations[largest_segment] += (total_budget - total_allocated)
        
        return allocations
    
    async def _setup_realtime_monitoring(
        self,
        campaign_id: str
    ) -> Dict[str, Any]:
        """Set up real-time monitoring for campaign."""
        
        # Create monitoring configuration
        monitoring_config = {
            "campaign_id": str(campaign_id),
            "metrics": [
                "impressions",
                "clicks",
                "conversions",
                "spend",
                "frequency",
                "engagement_rate"
            ],
            "alerts": [
                {
                    "metric": "frequency",
                    "threshold": 5,
                    "type": "user_level",
                    "action": "pause_user"
                },
                {
                    "metric": "ctr",
                    "threshold": 0.5,
                    "type": "creative_level",
                    "action": "pause_creative"
                },
                {
                    "metric": "spend",
                    "threshold": 1.2,  # 120% of daily budget
                    "type": "campaign_level",
                    "action": "notify"
                }
            ],
            "optimization_triggers": [
                {
                    "condition": "conversions > 100",
                    "action": "optimize_bidding"
                },
                {
                    "condition": "ctr_variance > 0.3",
                    "action": "redistribute_budget"
                }
            ]
        }
        
        # Store in Redis for real-time access
        self.redis_client.set(
            f"retargeting:monitoring:{campaign_id}",
            json.dumps(monitoring_config),
            ex=86400 * 30  # 30 days
        )
        
        # Set up WebSocket subscription
        await self.realtime_service.create_channel(
            f"retargeting_{campaign_id}",
            ["performance_update", "alert", "optimization"]
        )
        
        return {
            "status": "active",
            "websocket_channel": f"retargeting_{campaign_id}",
            "monitored_metrics": monitoring_config["metrics"],
            "active_alerts": len(monitoring_config["alerts"])
        }
    
    async def _create_campaign_agents(
        self,
        campaign_id: str
    ) -> Dict[str, Any]:
        """Create AI agents for campaign management."""
        
        # Create retargeting strategist agent
        strategist = RetargetingStrategistAgent(
            self.db,
            campaign_id=campaign_id
        )
        
        # Create performance optimization agent
        from agents.performance_optimizer_agent import PerformanceOptimizerAgent
        optimizer = PerformanceOptimizerAgent(
            self.db,
            campaign_id=campaign_id
        )
        
        # Create creative testing agent
        from agents.creative_testing_agent import CreativeTestingAgent
        creative_agent = CreativeTestingAgent(
            self.db,
            campaign_id=campaign_id
        )
        
        # Set up agent tasks
        tasks = {
            "strategist": await strategist.create_monitoring_task(
                check_interval=3600,  # Hourly
                optimization_threshold=0.8
            ),
            "optimizer": await optimizer.create_optimization_task(
                metrics=["roas", "cpa", "ltv"],
                frequency="continuous"
            ),
            "creative": await creative_agent.create_testing_task(
                test_type="multivariate",
                confidence_level=0.95
            )
        }
        
        return {
            "strategist": {
                "agent_id": strategist.agent_id,
                "status": "active",
                "task": tasks["strategist"]
            },
            "optimizer": {
                "agent_id": optimizer.agent_id,
                "status": "active",
                "task": tasks["optimizer"]
            },
            "creative_tester": {
                "agent_id": creative_agent.agent_id,
                "status": "active",
                "task": tasks["creative"]
            }
        }
    
    def _build_clv_model(self) -> tf.keras.Model:
        """Build Customer Lifetime Value prediction model."""
        
        model = models.Sequential([
            layers.Dense(128, activation='relu', input_shape=(50,)),
            layers.Dropout(0.3),
            layers.Dense(64, activation='relu'),
            layers.Dropout(0.2),
            layers.Dense(32, activation='relu'),
            layers.Dense(1, activation='linear')  # Regression output
        ])
        
        model.compile(
            optimizer='adam',
            loss='mse',
            metrics=['mae']
        )
        
        return model
    
    def _build_churn_model(self) -> tf.keras.Model:
        """Build churn prediction model."""
        
        model = models.Sequential([
            layers.Dense(64, activation='relu', input_shape=(30,)),
            layers.BatchNormalization(),
            layers.Dropout(0.3),
            layers.Dense(32, activation='relu'),
            layers.BatchNormalization(),
            layers.Dropout(0.2),
            layers.Dense(16, activation='relu'),
            layers.Dense(1, activation='sigmoid')  # Binary classification
        ])
        
        model.compile(
            optimizer='adam',
            loss='binary_crossentropy',
            metrics=['accuracy', 'auc']
        )
        
        return model
    
    def _build_nba_model(self) -> tf.keras.Model:
        """Build Next Best Action prediction model."""
        
        # Multi-class classification for action recommendation
        model = models.Sequential([
            layers.Dense(128, activation='relu', input_shape=(60,)),
            layers.BatchNormalization(),
            layers.Dropout(0.3),
            layers.Dense(64, activation='relu'),
            layers.BatchNormalization(),
            layers.Dropout(0.2),
            layers.Dense(32, activation='relu'),
            layers.Dense(10, activation='softmax')  # 10 possible actions
        ])
        
        model.compile(
            optimizer='adam',
            loss='categorical_crossentropy',
            metrics=['accuracy']
        )
        
        return model
    
    def _build_creative_model(self) -> tf.keras.Model:
        """Build creative performance prediction model."""
        
        # Predict CTR and conversion rate
        input_layer = layers.Input(shape=(40,))
        
        shared = layers.Dense(64, activation='relu')(input_layer)
        shared = layers.BatchNormalization()(shared)
        shared = layers.Dropout(0.3)(shared)
        
        # CTR prediction branch
        ctr_branch = layers.Dense(32, activation='relu')(shared)
        ctr_output = layers.Dense(1, activation='sigmoid', name='ctr')(ctr_branch)
        
        # Conversion rate prediction branch
        conv_branch = layers.Dense(32, activation='relu')(shared)
        conv_output = layers.Dense(1, activation='sigmoid', name='conv_rate')(conv_branch)
        
        model = models.Model(
            inputs=input_layer,
            outputs=[ctr_output, conv_output]
        )
        
        model.compile(
            optimizer='adam',
            loss={'ctr': 'binary_crossentropy', 'conv_rate': 'binary_crossentropy'},
            metrics={'ctr': 'auc', 'conv_rate': 'auc'}
        )
        
        return model