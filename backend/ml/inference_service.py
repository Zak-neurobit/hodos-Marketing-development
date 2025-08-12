"""
ML Inference Service
Real-time prediction service for all ML models
"""

import asyncio
from typing import Dict, Any, List, Optional, Union, Tuple
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import redis
import json
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from loguru import logger
import torch

from ..database import Customer, Campaign, AdPerformance
from ..config import Settings
from .config import ml_config
from .feature_engineering import FeatureEngineer
from .models.conversion_predictor import ConversionPredictor
from .models.ctr_predictor import CTRPredictor
from .models.ltv_predictor import LTVPredictor
from .models.churn_predictor import ChurnPredictor
from .models.budget_optimizer import BudgetOptimizer


class MLInferenceService:
    """Service for real-time ML predictions with caching."""
    
    def __init__(self, db: AsyncSession, settings: Settings):
        self.db = db
        self.settings = settings
        self.redis_client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            decode_responses=True
        )
        
        # Initialize models
        self.models = {
            "conversion": ConversionPredictor(),
            "ctr": CTRPredictor(),
            "ltv": LTVPredictor(),
            "churn": ChurnPredictor(),
            "budget": BudgetOptimizer()
        }
        
        # Load trained models
        self._load_models()
        
        # Feature engineer
        self.feature_engineer = FeatureEngineer()
        
        # Cache settings
        self.cache_ttl = ml_config.MODEL_CACHE_TTL
    
    def _load_models(self):
        """Load all trained models from disk."""
        for model_name, model in self.models.items():
            try:
                model_path = ml_config.MODEL_REGISTRY_PATH / model_name / model.model_version
                if model_path.exists():
                    model.load_model(model_path)
                    logger.info(f"Loaded {model_name} model version {model.model_version}")
                else:
                    logger.warning(f"Model {model_name} not found at {model_path}")
            except Exception as e:
                logger.error(f"Failed to load {model_name} model: {str(e)}")
    
    async def predict_conversion(
        self,
        customer_id: int,
        campaign_data: Optional[Dict[str, Any]] = None,
        use_cache: bool = True
    ) -> Dict[str, Any]:
        """Predict conversion probability for a customer."""
        # Check cache
        cache_key = f"conversion:{customer_id}:{json.dumps(campaign_data or {}, sort_keys=True)}"
        if use_cache:
            cached_result = self._get_cached_prediction(cache_key)
            if cached_result:
                return cached_result
        
        # Get customer data
        customer = await self._get_customer_features(customer_id)
        if customer is None:
            return {"error": "Customer not found"}
        
        # Prepare features
        features = await self._prepare_conversion_features(customer, campaign_data)
        
        # Make prediction
        model = self.models["conversion"]
        if not model.is_trained:
            return {"error": "Conversion model not trained"}
        
        # Transform features
        X = self.feature_engineer.transform(pd.DataFrame([features]))
        
        # Get prediction with confidence
        prediction_proba = model.predict(X, return_proba=True)
        
        result = {
            "customer_id": customer_id,
            "conversion_probability": float(prediction_proba[0]),
            "will_convert": bool(prediction_proba[0] > ml_config.CONVERSION_THRESHOLD),
            "confidence": self._calculate_confidence(prediction_proba[0]),
            "factors": self._get_conversion_factors(features, model),
            "timestamp": datetime.now().isoformat()
        }
        
        # Cache result
        if use_cache:
            self._cache_prediction(cache_key, result)
        
        return result
    
    async def predict_ctr(
        self,
        ad_data: Dict[str, Any],
        use_cache: bool = True
    ) -> Dict[str, Any]:
        """Predict click-through rate for an ad."""
        # Check cache
        cache_key = f"ctr:{json.dumps(ad_data, sort_keys=True)}"
        if use_cache:
            cached_result = self._get_cached_prediction(cache_key)
            if cached_result:
                return cached_result
        
        # Prepare features
        categorical_features = pd.DataFrame([{
            'platform': ad_data.get('platform', 'google'),
            'ad_format': ad_data.get('ad_format', 'display'),
            'campaign_type': ad_data.get('campaign_type', 'awareness'),
            'channel': ad_data.get('channel', 'search'),
            'industry': ad_data.get('industry', 'technology'),
            'company_size': ad_data.get('company_size', 'medium')
        }])
        
        numeric_features = pd.DataFrame([{
            'hour': ad_data.get('hour', datetime.now().hour),
            'dayofweek': ad_data.get('dayofweek', datetime.now().weekday()),
            'is_weekend': int(datetime.now().weekday() >= 5)
        }])
        
        # Make prediction
        model = self.models["ctr"]
        if not model.is_trained:
            return {"error": "CTR model not trained"}
        
        ctr_probability = model.predict(
            X_categorical=categorical_features,
            X_numeric=numeric_features,
            return_proba=True
        )
        
        result = {
            "predicted_ctr": float(ctr_probability[0]),
            "expected_clicks": int(ad_data.get('impressions', 1000) * ctr_probability[0]),
            "performance_tier": self._get_performance_tier(ctr_probability[0]),
            "optimization_suggestions": self._get_ctr_optimizations(ad_data, ctr_probability[0]),
            "timestamp": datetime.now().isoformat()
        }
        
        # Cache result
        if use_cache:
            self._cache_prediction(cache_key, result)
        
        return result
    
    async def predict_ltv(
        self,
        customer_id: int,
        use_cache: bool = True
    ) -> Dict[str, Any]:
        """Predict customer lifetime value."""
        # Check cache
        cache_key = f"ltv:{customer_id}"
        if use_cache:
            cached_result = self._get_cached_prediction(cache_key)
            if cached_result:
                return cached_result
        
        # Get customer purchase history
        purchase_data = await self._get_purchase_history(customer_id)
        if not purchase_data:
            return {"error": "Insufficient purchase history"}
        
        # Prepare sequences
        purchase_sequences = [purchase_data['sequences']]
        static_features = np.array([purchase_data['static_features']])
        
        # Make prediction
        model = self.models["ltv"]
        if not model.is_trained:
            return {"error": "LTV model not trained"}
        
        ltv_prediction, confidence = model.predict(
            purchase_sequences=purchase_sequences,
            static_features=static_features,
            return_confidence=True
        )
        
        result = {
            "customer_id": customer_id,
            "predicted_ltv": float(ltv_prediction[0]),
            "confidence_interval": {
                "lower": float(max(0, ltv_prediction[0] - 2 * confidence[0])),
                "upper": float(ltv_prediction[0] + 2 * confidence[0])
            },
            "ltv_segment": self._get_ltv_segment(ltv_prediction[0]),
            "growth_potential": self._calculate_growth_potential(purchase_data, ltv_prediction[0]),
            "recommendations": self._get_ltv_recommendations(customer_id, ltv_prediction[0]),
            "timestamp": datetime.now().isoformat()
        }
        
        # Cache result
        if use_cache:
            self._cache_prediction(cache_key, result)
        
        return result
    
    async def predict_churn(
        self,
        customer_id: int,
        use_cache: bool = True
    ) -> Dict[str, Any]:
        """Predict customer churn probability."""
        # Check cache
        cache_key = f"churn:{customer_id}"
        if use_cache:
            cached_result = self._get_cached_prediction(cache_key)
            if cached_result:
                return cached_result
        
        # Get customer features
        customer_data = await self._get_churn_features(customer_id)
        if customer_data is None:
            return {"error": "Customer data not found"}
        
        # Make prediction
        model = self.models["churn"]
        if not model.is_trained:
            return {"error": "Churn model not trained"}
        
        # Get prediction with SHAP values
        churn_proba, shap_values = model.predict(
            pd.DataFrame([customer_data]),
            return_proba=True,
            return_shap_values=True
        )
        
        # Get retention recommendations
        recommendations = model.get_retention_recommendations(
            pd.DataFrame([customer_data]),
            top_n=3
        )
        
        result = {
            "customer_id": customer_id,
            "churn_probability": float(churn_proba[0]),
            "churn_risk": "high" if churn_proba[0] >= ml_config.CHURN_THRESHOLD else "low",
            "risk_factors": self._extract_risk_factors(customer_data, shap_values[0]),
            "retention_actions": recommendations[0]["recommended_actions"] if recommendations else [],
            "estimated_revenue_at_risk": float(customer_data.get('total_spend', 0) * churn_proba[0]),
            "timestamp": datetime.now().isoformat()
        }
        
        # Cache result
        if use_cache:
            self._cache_prediction(cache_key, result)
        
        return result
    
    async def optimize_budget(
        self,
        total_budget: float,
        channels: Optional[List[str]] = None,
        constraints: Optional[Dict[str, Any]] = None,
        use_cache: bool = True
    ) -> Dict[str, Any]:
        """Get optimal budget allocation across channels."""
        # Check cache
        cache_key = f"budget:{total_budget}:{json.dumps(channels or [], sort_keys=True)}"
        if use_cache:
            cached_result = self._get_cached_prediction(cache_key)
            if cached_result:
                return cached_result
        
        # Get historical performance data
        performance_data = await self._get_channel_performance(channels)
        
        # Make prediction
        model = self.models["budget"]
        if not model.is_trained:
            return {"error": "Budget optimizer not trained"}
        
        # Get optimal allocation
        optimization_result = model.predict(
            current_performance=performance_data,
            total_budget=total_budget,
            channels=channels
        )
        
        # Apply constraints if provided
        if constraints:
            optimization_result = self._apply_budget_constraints(
                optimization_result, constraints
            )
        
        result = {
            "total_budget": total_budget,
            "allocations": optimization_result["allocations"],
            "expected_performance": {
                "total_revenue": optimization_result["expected_total_revenue"],
                "total_roi": optimization_result["expected_total_roi"],
                "total_conversions": optimization_result["expected_total_conversions"]
            },
            "optimization_insights": self._get_budget_insights(
                optimization_result, performance_data
            ),
            "timestamp": datetime.now().isoformat()
        }
        
        # Cache result
        if use_cache:
            self._cache_prediction(cache_key, result, ttl=300)  # 5 min cache for budget
        
        return result
    
    async def batch_predict(
        self,
        predictions: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Make batch predictions for multiple requests."""
        results = []
        
        # Group by prediction type for efficiency
        grouped = {}
        for pred in predictions:
            pred_type = pred.get("type")
            if pred_type not in grouped:
                grouped[pred_type] = []
            grouped[pred_type].append(pred)
        
        # Process each group
        for pred_type, requests in grouped.items():
            if pred_type == "conversion":
                batch_results = await self._batch_conversion_predict(requests)
            elif pred_type == "ctr":
                batch_results = await self._batch_ctr_predict(requests)
            elif pred_type == "ltv":
                batch_results = await self._batch_ltv_predict(requests)
            elif pred_type == "churn":
                batch_results = await self._batch_churn_predict(requests)
            else:
                batch_results = [{"error": f"Unknown prediction type: {pred_type}"}] * len(requests)
            
            results.extend(batch_results)
        
        return results
    
    async def get_unified_customer_insights(
        self,
        customer_id: int
    ) -> Dict[str, Any]:
        """Get comprehensive ML insights for a customer."""
        # Run all predictions in parallel
        tasks = [
            self.predict_conversion(customer_id),
            self.predict_ltv(customer_id),
            self.predict_churn(customer_id)
        ]
        
        conversion, ltv, churn = await asyncio.gather(*tasks)
        
        # Combine insights
        insights = {
            "customer_id": customer_id,
            "ml_scores": {
                "conversion_probability": conversion.get("conversion_probability", 0),
                "predicted_ltv": ltv.get("predicted_ltv", 0),
                "churn_probability": churn.get("churn_probability", 0)
            },
            "customer_segment": self._determine_customer_segment(conversion, ltv, churn),
            "recommended_actions": self._prioritize_actions(conversion, ltv, churn),
            "health_score": self._calculate_customer_health_score(conversion, ltv, churn),
            "timestamp": datetime.now().isoformat()
        }
        
        return insights
    
    # Helper methods
    async def _get_customer_features(self, customer_id: int) -> Optional[Dict[str, Any]]:
        """Get customer features from database."""
        query = select(Customer).where(Customer.id == customer_id)
        result = await self.db.execute(query)
        customer = result.scalar_one_or_none()
        
        if not customer:
            return None
        
        # Get additional features from campaigns
        campaign_query = select(
            Campaign.channel,
            Campaign.campaign_type,
            Campaign.status
        ).where(Campaign.customer_id == customer_id)
        
        campaign_result = await self.db.execute(campaign_query)
        campaigns = campaign_result.fetchall()
        
        features = {
            "industry": customer.industry,
            "company_size": customer.company_size,
            "total_spend": float(customer.total_spend or 0),
            "account_age_days": (datetime.now() - customer.created_at).days,
            "active_campaigns": sum(1 for c in campaigns if c.status == "active"),
            "channels_used": len(set(c.channel for c in campaigns))
        }
        
        return features
    
    async def _prepare_conversion_features(
        self,
        customer: Dict[str, Any],
        campaign_data: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Prepare features for conversion prediction."""
        features = customer.copy()
        
        if campaign_data:
            features.update({
                "campaign_type": campaign_data.get("campaign_type", "awareness"),
                "channel": campaign_data.get("channel", "search"),
                "budget": campaign_data.get("budget", 1000),
                "target_audience": campaign_data.get("target_audience", "general")
            })
        
        return features
    
    async def _get_purchase_history(self, customer_id: int) -> Optional[Dict[str, Any]]:
        """Get customer purchase history for LTV prediction."""
        query = select(
            AdPerformance.date,
            AdPerformance.spend,
            AdPerformance.revenue,
            AdPerformance.conversions,
            Customer.industry,
            Customer.company_size,
            Customer.created_at
        ).join(
            Campaign, Campaign.id == AdPerformance.campaign_id
        ).join(
            Customer, Customer.id == Campaign.customer_id
        ).where(
            Customer.id == customer_id
        ).order_by(AdPerformance.date)
        
        result = await self.db.execute(query)
        data = result.fetchall()
        
        if len(data) < 3:
            return None
        
        # Create sequences
        sequences = np.array([[row.spend, row.revenue, row.conversions] for row in data])
        
        # Static features
        static_features = [
            len(data[0].industry) if data[0].industry else 0,
            {"small": 1, "medium": 2, "large": 3}.get(data[0].company_size, 0),
            (datetime.now() - data[0].created_at).days
        ]
        
        return {
            "sequences": sequences,
            "static_features": static_features
        }
    
    async def _get_churn_features(self, customer_id: int) -> Optional[Dict[str, Any]]:
        """Get features for churn prediction."""
        customer = await self._get_customer_features(customer_id)
        if not customer:
            return None
        
        # Get last activity
        activity_query = select(Campaign.created_at).where(
            Campaign.customer_id == customer_id
        ).order_by(Campaign.created_at.desc()).limit(1)
        
        result = await self.db.execute(activity_query)
        last_activity = result.scalar_one_or_none()
        
        if last_activity:
            customer["days_since_last_activity"] = (datetime.now() - last_activity).days
        else:
            customer["days_since_last_activity"] = 999
        
        return customer
    
    async def _get_channel_performance(
        self,
        channels: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """Get channel performance data."""
        query = select(
            Campaign.channel,
            AdPerformance.date,
            AdPerformance.spend,
            AdPerformance.revenue,
            AdPerformance.impressions,
            AdPerformance.clicks,
            AdPerformance.conversions
        ).join(
            AdPerformance, AdPerformance.campaign_id == Campaign.id
        ).where(
            AdPerformance.date >= datetime.now() - timedelta(days=90)
        )
        
        if channels:
            query = query.where(Campaign.channel.in_(channels))
        
        result = await self.db.execute(query)
        data = pd.DataFrame(result.fetchall())
        
        if data.empty:
            # Return dummy data if no history
            return pd.DataFrame({
                'channel': channels or ['search'],
                'date': [datetime.now()],
                'spend': [1000],
                'revenue': [2000],
                'impressions': [10000],
                'clicks': [500],
                'conversions': [50]
            })
        
        # Add calculated metrics
        data['roi'] = data['revenue'] / (data['spend'] + 1)
        data['ctr'] = data['clicks'] / (data['impressions'] + 1)
        data['conversion_rate'] = data['conversions'] / (data['clicks'] + 1)
        data['cpa'] = data['spend'] / (data['conversions'] + 1)
        data['avg_order_value'] = data['revenue'] / (data['conversions'] + 1)
        
        return data
    
    def _get_cached_prediction(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """Get prediction from cache."""
        try:
            cached = self.redis_client.get(cache_key)
            if cached:
                return json.loads(cached)
        except Exception as e:
            logger.error(f"Cache retrieval error: {str(e)}")
        return None
    
    def _cache_prediction(
        self,
        cache_key: str,
        result: Dict[str, Any],
        ttl: Optional[int] = None
    ):
        """Cache prediction result."""
        try:
            self.redis_client.setex(
                cache_key,
                ttl or self.cache_ttl,
                json.dumps(result)
            )
        except Exception as e:
            logger.error(f"Cache storage error: {str(e)}")
    
    def _calculate_confidence(self, probability: float) -> str:
        """Calculate confidence level from probability."""
        distance_from_threshold = abs(probability - 0.5)
        if distance_from_threshold > 0.3:
            return "high"
        elif distance_from_threshold > 0.15:
            return "medium"
        else:
            return "low"
    
    def _get_performance_tier(self, ctr: float) -> str:
        """Determine performance tier from CTR."""
        if ctr > 0.05:
            return "excellent"
        elif ctr > 0.03:
            return "good"
        elif ctr > 0.01:
            return "average"
        else:
            return "poor"
    
    def _get_ltv_segment(self, ltv: float) -> str:
        """Determine LTV segment."""
        if ltv > 10000:
            return "whale"
        elif ltv > 5000:
            return "high_value"
        elif ltv > 1000:
            return "medium_value"
        else:
            return "low_value"
    
    def _determine_customer_segment(
        self,
        conversion: Dict[str, Any],
        ltv: Dict[str, Any],
        churn: Dict[str, Any]
    ) -> str:
        """Determine overall customer segment."""
        conv_prob = conversion.get("conversion_probability", 0)
        ltv_value = ltv.get("predicted_ltv", 0)
        churn_prob = churn.get("churn_probability", 0)
        
        if conv_prob > 0.7 and ltv_value > 5000 and churn_prob < 0.3:
            return "champion"
        elif conv_prob > 0.5 and churn_prob < 0.5:
            return "loyal"
        elif ltv_value > 5000 and churn_prob > 0.7:
            return "at_risk_high_value"
        elif churn_prob > 0.7:
            return "at_risk"
        elif conv_prob < 0.3:
            return "needs_nurturing"
        else:
            return "potential"
    
    def _calculate_customer_health_score(
        self,
        conversion: Dict[str, Any],
        ltv: Dict[str, Any],
        churn: Dict[str, Any]
    ) -> float:
        """Calculate overall customer health score (0-100)."""
        conv_score = conversion.get("conversion_probability", 0) * 30
        ltv_score = min(ltv.get("predicted_ltv", 0) / 10000, 1) * 40
        churn_score = (1 - churn.get("churn_probability", 0)) * 30
        
        return float(conv_score + ltv_score + churn_score)