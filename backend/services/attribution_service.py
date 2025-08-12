"""
Advanced Attribution Modeling Service
Multi-touch attribution with ML-powered insights
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
import json
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestRegressor
import networkx as nx
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func

from models import Campaign, Conversion, TouchPoint, Customer
from services.ai_content_service import AIContentService
from ml.models.conversion_predictor import ConversionPredictor
from core.config import settings


class AttributionService:
    """Advanced attribution modeling with multiple methodologies."""
    
    def __init__(self):
        self.ai_service = AIContentService()
        self.conversion_predictor = ConversionPredictor()
        
        # Attribution models configuration
        self.models = {
            "last_click": {
                "name": "Last Click",
                "description": "100% credit to the last touchpoint"
            },
            "first_click": {
                "name": "First Click", 
                "description": "100% credit to the first touchpoint"
            },
            "linear": {
                "name": "Linear",
                "description": "Equal credit to all touchpoints"
            },
            "time_decay": {
                "name": "Time Decay",
                "description": "More credit to recent touchpoints"
            },
            "position_based": {
                "name": "Position Based",
                "description": "40% first, 40% last, 20% middle"
            },
            "data_driven": {
                "name": "Data-Driven",
                "description": "ML-based credit distribution"
            },
            "markov_chain": {
                "name": "Markov Chain",
                "description": "Probabilistic journey modeling"
            },
            "shapley_value": {
                "name": "Shapley Value",
                "description": "Game theory based attribution"
            }
        }
        
        # Time decay parameters
        self.time_decay_half_life = 7  # days
        
        # Position-based weights
        self.position_weights = {
            "first": 0.4,
            "last": 0.4,
            "middle": 0.2
        }
    
    async def analyze_attribution(
        self,
        workspace_id: str,
        date_range: Dict[str, datetime],
        model_type: str = "data_driven",
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Analyze attribution across all channels and campaigns."""
        
        # Get conversion data with touchpoints
        conversions = await self._get_conversions_with_touchpoints(
            workspace_id, date_range, db
        )
        
        if not conversions:
            return {
                "error": "No conversion data found",
                "date_range": date_range
            }
        
        # Apply attribution model
        attribution_results = await self._apply_attribution_model(
            conversions, model_type
        )
        
        # Calculate channel performance
        channel_performance = self._calculate_channel_performance(
            attribution_results
        )
        
        # Generate insights
        insights = await self._generate_attribution_insights(
            attribution_results, channel_performance
        )
        
        # Calculate ROI and efficiency metrics
        roi_metrics = self._calculate_roi_metrics(
            attribution_results, channel_performance
        )
        
        return {
            "model_used": self.models[model_type],
            "attribution_results": attribution_results,
            "channel_performance": channel_performance,
            "roi_metrics": roi_metrics,
            "insights": insights,
            "summary": {
                "total_conversions": len(conversions),
                "total_revenue": sum(c.get("revenue", 0) for c in conversions),
                "avg_touchpoints": np.mean([len(c["touchpoints"]) for c in conversions]),
                "top_converting_channel": max(
                    channel_performance.items(),
                    key=lambda x: x[1]["conversions"]
                )[0] if channel_performance else None
            }
        }
    
    async def compare_attribution_models(
        self,
        workspace_id: str,
        date_range: Dict[str, datetime],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Compare results across different attribution models."""
        
        conversions = await self._get_conversions_with_touchpoints(
            workspace_id, date_range, db
        )
        
        comparisons = {}
        
        for model_type in ["last_click", "first_click", "linear", "time_decay", "data_driven"]:
            results = await self._apply_attribution_model(conversions, model_type)
            channel_performance = self._calculate_channel_performance(results)
            
            comparisons[model_type] = {
                "channel_credits": {
                    channel: data["credit"]
                    for channel, data in channel_performance.items()
                },
                "top_channel": max(
                    channel_performance.items(),
                    key=lambda x: x[1]["credit"]
                )[0] if channel_performance else None
            }
        
        # Calculate variance between models
        variance_analysis = self._analyze_model_variance(comparisons)
        
        return {
            "model_comparisons": comparisons,
            "variance_analysis": variance_analysis,
            "recommendation": self._recommend_attribution_model(
                comparisons, variance_analysis
            )
        }
    
    async def get_customer_journey_analysis(
        self,
        workspace_id: str,
        customer_id: Optional[str] = None,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Analyze customer journey patterns."""
        
        # Get journey data
        if customer_id:
            journeys = await self._get_customer_journey(customer_id, db)
        else:
            journeys = await self._get_all_customer_journeys(workspace_id, db)
        
        # Analyze journey patterns
        patterns = self._analyze_journey_patterns(journeys)
        
        # Build journey graph
        journey_graph = self._build_journey_graph(journeys)
        
        # Find optimal paths
        optimal_paths = self._find_optimal_paths(journey_graph)
        
        # Calculate journey metrics
        journey_metrics = {
            "avg_journey_length": np.mean([len(j["touchpoints"]) for j in journeys]),
            "avg_time_to_conversion": np.mean([
                (j["conversion_time"] - j["first_touch_time"]).days
                for j in journeys if j.get("conversion_time")
            ]),
            "common_paths": patterns["common_paths"][:10],
            "conversion_rate_by_path_length": patterns["conversion_by_length"],
            "channel_sequences": patterns["channel_sequences"]
        }
        
        return {
            "journey_metrics": journey_metrics,
            "optimal_paths": optimal_paths,
            "patterns": patterns,
            "recommendations": await self._generate_journey_recommendations(
                patterns, optimal_paths
            )
        }
    
    async def calculate_incrementality(
        self,
        workspace_id: str,
        channel: str,
        date_range: Dict[str, datetime],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Calculate incremental impact of a channel."""
        
        # Get conversions with and without the channel
        all_conversions = await self._get_conversions_with_touchpoints(
            workspace_id, date_range, db
        )
        
        # Split into exposed and control groups
        exposed_group = [
            c for c in all_conversions
            if any(t["channel"] == channel for t in c["touchpoints"])
        ]
        
        control_group = [
            c for c in all_conversions
            if not any(t["channel"] == channel for t in c["touchpoints"])
        ]
        
        if not exposed_group or not control_group:
            return {
                "error": "Insufficient data for incrementality analysis",
                "channel": channel
            }
        
        # Calculate lift
        exposed_conversion_rate = len([c for c in exposed_group if c["converted"]]) / len(exposed_group)
        control_conversion_rate = len([c for c in control_group if c["converted"]]) / len(control_group)
        
        lift = (exposed_conversion_rate - control_conversion_rate) / control_conversion_rate
        
        # Calculate incremental conversions
        incremental_conversions = len(exposed_group) * (exposed_conversion_rate - control_conversion_rate)
        
        # Statistical significance test
        significance = self._test_statistical_significance(
            exposed_group, control_group
        )
        
        return {
            "channel": channel,
            "exposed_group_size": len(exposed_group),
            "control_group_size": len(control_group),
            "exposed_conversion_rate": exposed_conversion_rate,
            "control_conversion_rate": control_conversion_rate,
            "lift": lift,
            "lift_percentage": lift * 100,
            "incremental_conversions": incremental_conversions,
            "statistical_significance": significance,
            "confidence_interval": self._calculate_confidence_interval(
                exposed_group, control_group
            ),
            "recommendation": self._generate_incrementality_recommendation(
                lift, significance
            )
        }
    
    async def predict_channel_impact(
        self,
        workspace_id: str,
        budget_changes: Dict[str, float],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Predict impact of budget changes on conversions."""
        
        # Get historical performance data
        historical_data = await self._get_historical_performance(workspace_id, db)
        
        # Build predictive model
        model = self._build_budget_impact_model(historical_data)
        
        # Predict impact
        predictions = {}
        current_performance = historical_data["current"]
        
        for channel, budget_change in budget_changes.items():
            new_budget = current_performance[channel]["budget"] * (1 + budget_change)
            
            predicted_conversions = model.predict([[new_budget]])[0]
            current_conversions = current_performance[channel]["conversions"]
            
            predictions[channel] = {
                "current_budget": current_performance[channel]["budget"],
                "new_budget": new_budget,
                "budget_change_percentage": budget_change * 100,
                "current_conversions": current_conversions,
                "predicted_conversions": predicted_conversions,
                "conversion_change": predicted_conversions - current_conversions,
                "conversion_change_percentage": (
                    (predicted_conversions - current_conversions) / current_conversions * 100
                ),
                "efficiency": predicted_conversions / new_budget if new_budget > 0 else 0
            }
        
        # Calculate overall impact
        total_current_conversions = sum(
            current_performance[ch]["conversions"] for ch in budget_changes
        )
        total_predicted_conversions = sum(
            predictions[ch]["predicted_conversions"] for ch in budget_changes
        )
        
        return {
            "predictions": predictions,
            "total_impact": {
                "current_conversions": total_current_conversions,
                "predicted_conversions": total_predicted_conversions,
                "total_change": total_predicted_conversions - total_current_conversions,
                "percentage_change": (
                    (total_predicted_conversions - total_current_conversions) / 
                    total_current_conversions * 100
                )
            },
            "recommendations": await self._generate_budget_recommendations(
                predictions, current_performance
            )
        }
    
    # Attribution model implementations
    
    async def _apply_attribution_model(
        self,
        conversions: List[Dict[str, Any]],
        model_type: str
    ) -> List[Dict[str, Any]]:
        """Apply specified attribution model to conversions."""
        
        if model_type == "last_click":
            return self._last_click_attribution(conversions)
        elif model_type == "first_click":
            return self._first_click_attribution(conversions)
        elif model_type == "linear":
            return self._linear_attribution(conversions)
        elif model_type == "time_decay":
            return self._time_decay_attribution(conversions)
        elif model_type == "position_based":
            return self._position_based_attribution(conversions)
        elif model_type == "data_driven":
            return await self._data_driven_attribution(conversions)
        elif model_type == "markov_chain":
            return self._markov_chain_attribution(conversions)
        elif model_type == "shapley_value":
            return self._shapley_value_attribution(conversions)
        else:
            raise ValueError(f"Unknown attribution model: {model_type}")
    
    def _last_click_attribution(self, conversions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Last click attribution - 100% credit to last touchpoint."""
        results = []
        
        for conversion in conversions:
            if conversion["touchpoints"]:
                last_touch = conversion["touchpoints"][-1]
                results.append({
                    "conversion_id": conversion["id"],
                    "revenue": conversion.get("revenue", 0),
                    "credits": {
                        last_touch["channel"]: 1.0
                    }
                })
        
        return results
    
    def _first_click_attribution(self, conversions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """First click attribution - 100% credit to first touchpoint."""
        results = []
        
        for conversion in conversions:
            if conversion["touchpoints"]:
                first_touch = conversion["touchpoints"][0]
                results.append({
                    "conversion_id": conversion["id"],
                    "revenue": conversion.get("revenue", 0),
                    "credits": {
                        first_touch["channel"]: 1.0
                    }
                })
        
        return results
    
    def _linear_attribution(self, conversions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Linear attribution - equal credit to all touchpoints."""
        results = []
        
        for conversion in conversions:
            if conversion["touchpoints"]:
                credit_per_touch = 1.0 / len(conversion["touchpoints"])
                credits = defaultdict(float)
                
                for touch in conversion["touchpoints"]:
                    credits[touch["channel"]] += credit_per_touch
                
                results.append({
                    "conversion_id": conversion["id"],
                    "revenue": conversion.get("revenue", 0),
                    "credits": dict(credits)
                })
        
        return results
    
    def _time_decay_attribution(self, conversions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Time decay attribution - exponential decay based on time."""
        results = []
        
        for conversion in conversions:
            if conversion["touchpoints"]:
                credits = defaultdict(float)
                conversion_time = conversion["conversion_time"]
                
                # Calculate time-based weights
                weights = []
                for touch in conversion["touchpoints"]:
                    days_before = (conversion_time - touch["timestamp"]).days
                    weight = 2 ** (-days_before / self.time_decay_half_life)
                    weights.append(weight)
                
                # Normalize weights
                total_weight = sum(weights)
                normalized_weights = [w / total_weight for w in weights]
                
                # Assign credits
                for touch, weight in zip(conversion["touchpoints"], normalized_weights):
                    credits[touch["channel"]] += weight
                
                results.append({
                    "conversion_id": conversion["id"],
                    "revenue": conversion.get("revenue", 0),
                    "credits": dict(credits)
                })
        
        return results
    
    def _position_based_attribution(self, conversions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Position-based attribution - 40% first, 40% last, 20% middle."""
        results = []
        
        for conversion in conversions:
            touchpoints = conversion["touchpoints"]
            if not touchpoints:
                continue
            
            credits = defaultdict(float)
            
            if len(touchpoints) == 1:
                credits[touchpoints[0]["channel"]] = 1.0
            elif len(touchpoints) == 2:
                credits[touchpoints[0]["channel"]] = 0.5
                credits[touchpoints[1]["channel"]] = 0.5
            else:
                # First touch
                credits[touchpoints[0]["channel"]] = self.position_weights["first"]
                
                # Last touch
                credits[touchpoints[-1]["channel"]] = self.position_weights["last"]
                
                # Middle touches
                middle_count = len(touchpoints) - 2
                middle_credit = self.position_weights["middle"] / middle_count
                
                for touch in touchpoints[1:-1]:
                    credits[touch["channel"]] += middle_credit
            
            results.append({
                "conversion_id": conversion["id"],
                "revenue": conversion.get("revenue", 0),
                "credits": dict(credits)
            })
        
        return results
    
    async def _data_driven_attribution(self, conversions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Data-driven attribution using machine learning."""
        
        # Prepare training data
        X, y, channel_mapping = self._prepare_ml_data(conversions)
        
        if len(X) < 100:
            # Fall back to linear attribution if not enough data
            logger.warning("Insufficient data for ML attribution, using linear model")
            return self._linear_attribution(conversions)
        
        # Train model
        model = LogisticRegression(random_state=42)
        model.fit(X, y)
        
        # Get feature importance
        feature_importance = abs(model.coef_[0])
        channel_importance = {
            channel: feature_importance[idx]
            for channel, idx in channel_mapping.items()
        }
        
        # Apply attribution based on model
        results = []
        
        for conversion in conversions:
            if conversion["touchpoints"]:
                credits = defaultdict(float)
                
                # Get channels in journey
                journey_channels = [t["channel"] for t in conversion["touchpoints"]]
                
                # Calculate credits based on importance
                total_importance = sum(
                    channel_importance.get(ch, 0) for ch in journey_channels
                )
                
                for touch in conversion["touchpoints"]:
                    channel = touch["channel"]
                    if total_importance > 0:
                        credit = channel_importance.get(channel, 0) / total_importance
                    else:
                        credit = 1.0 / len(conversion["touchpoints"])
                    
                    credits[channel] += credit
                
                results.append({
                    "conversion_id": conversion["id"],
                    "revenue": conversion.get("revenue", 0),
                    "credits": dict(credits)
                })
        
        return results
    
    def _markov_chain_attribution(self, conversions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Markov chain attribution modeling."""
        
        # Build transition matrix
        transitions = defaultdict(lambda: defaultdict(int))
        
        for conversion in conversions:
            touchpoints = conversion["touchpoints"]
            
            # Add start state
            if touchpoints:
                transitions["start"][touchpoints[0]["channel"]] += 1
            
            # Add transitions
            for i in range(len(touchpoints) - 1):
                current = touchpoints[i]["channel"]
                next_channel = touchpoints[i + 1]["channel"]
                transitions[current][next_channel] += 1
            
            # Add conversion state
            if touchpoints and conversion.get("converted"):
                transitions[touchpoints[-1]["channel"]]["conversion"] += 1
        
        # Calculate removal effects
        removal_effects = {}
        total_conversions = sum(
            transitions[channel]["conversion"]
            for channel in transitions
        )
        
        for channel in transitions:
            if channel in ["start", "conversion"]:
                continue
            
            # Calculate conversion probability without channel
            conversions_without = self._calculate_conversions_without_channel(
                transitions, channel
            )
            
            removal_effect = (total_conversions - conversions_without) / total_conversions
            removal_effects[channel] = max(0, removal_effect)
        
        # Normalize removal effects
        total_effect = sum(removal_effects.values())
        if total_effect > 0:
            normalized_effects = {
                ch: effect / total_effect
                for ch, effect in removal_effects.items()
            }
        else:
            normalized_effects = removal_effects
        
        # Apply attribution
        results = []
        
        for conversion in conversions:
            if conversion["touchpoints"]:
                credits = defaultdict(float)
                
                for touch in conversion["touchpoints"]:
                    channel = touch["channel"]
                    credits[channel] += normalized_effects.get(channel, 0)
                
                # Normalize credits
                total_credit = sum(credits.values())
                if total_credit > 0:
                    credits = {ch: c / total_credit for ch, c in credits.items()}
                
                results.append({
                    "conversion_id": conversion["id"],
                    "revenue": conversion.get("revenue", 0),
                    "credits": dict(credits)
                })
        
        return results
    
    def _shapley_value_attribution(self, conversions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Shapley value attribution from game theory."""
        
        # Get all unique channels
        all_channels = set()
        for conversion in conversions:
            for touch in conversion["touchpoints"]:
                all_channels.add(touch["channel"])
        
        # Calculate Shapley values
        shapley_values = {}
        
        for channel in all_channels:
            value = 0
            n = len(all_channels)
            
            # Calculate marginal contribution
            for subset_size in range(n):
                weight = 1 / (n * self._binomial_coefficient(n - 1, subset_size))
                
                # Get all subsets of size subset_size that don't include channel
                other_channels = all_channels - {channel}
                subsets = self._get_subsets(other_channels, subset_size)
                
                for subset in subsets:
                    # Calculate value with and without channel
                    value_with = self._calculate_coalition_value(
                        conversions, subset | {channel}
                    )
                    value_without = self._calculate_coalition_value(
                        conversions, subset
                    )
                    
                    marginal_contribution = value_with - value_without
                    value += weight * marginal_contribution
            
            shapley_values[channel] = value
        
        # Normalize Shapley values
        total_value = sum(shapley_values.values())
        if total_value > 0:
            normalized_values = {
                ch: val / total_value
                for ch, val in shapley_values.items()
            }
        else:
            normalized_values = shapley_values
        
        # Apply attribution
        results = []
        
        for conversion in conversions:
            if conversion["touchpoints"]:
                credits = defaultdict(float)
                
                # Get channels in journey
                journey_channels = set(t["channel"] for t in conversion["touchpoints"])
                
                # Distribute credit based on Shapley values
                total_shapley = sum(
                    normalized_values.get(ch, 0) for ch in journey_channels
                )
                
                for touch in conversion["touchpoints"]:
                    channel = touch["channel"]
                    if total_shapley > 0:
                        credit = normalized_values.get(channel, 0) / total_shapley
                    else:
                        credit = 1.0 / len(conversion["touchpoints"])
                    
                    credits[channel] += credit
                
                results.append({
                    "conversion_id": conversion["id"],
                    "revenue": conversion.get("revenue", 0),
                    "credits": dict(credits)
                })
        
        return results
    
    # Helper methods
    
    def _calculate_channel_performance(
        self,
        attribution_results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Calculate performance metrics by channel."""
        
        channel_metrics = defaultdict(lambda: {
            "credit": 0,
            "revenue": 0,
            "conversions": 0
        })
        
        for result in attribution_results:
            for channel, credit in result["credits"].items():
                channel_metrics[channel]["credit"] += credit
                channel_metrics[channel]["revenue"] += result["revenue"] * credit
                channel_metrics[channel]["conversions"] += credit
        
        return dict(channel_metrics)
    
    def _calculate_roi_metrics(
        self,
        attribution_results: List[Dict[str, Any]],
        channel_performance: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate ROI and efficiency metrics."""
        
        roi_metrics = {}
        
        for channel, performance in channel_performance.items():
            # Mock cost data - in production, get from database
            cost = performance["conversions"] * 50  # $50 per conversion
            
            roi_metrics[channel] = {
                "cost": cost,
                "revenue": performance["revenue"],
                "roi": (performance["revenue"] - cost) / cost if cost > 0 else 0,
                "roas": performance["revenue"] / cost if cost > 0 else 0,
                "cpa": cost / performance["conversions"] if performance["conversions"] > 0 else 0,
                "conversion_value": performance["revenue"] / performance["conversions"] if performance["conversions"] > 0 else 0
            }
        
        return roi_metrics
    
    async def _generate_attribution_insights(
        self,
        attribution_results: List[Dict[str, Any]],
        channel_performance: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Generate AI-powered insights from attribution data."""
        
        insights = []
        
        # Top performing channels
        top_channels = sorted(
            channel_performance.items(),
            key=lambda x: x[1]["revenue"],
            reverse=True
        )[:3]
        
        insights.append({
            "type": "performance",
            "title": "Top Converting Channels",
            "description": f"Your top 3 channels are {', '.join([ch[0] for ch in top_channels])} "
                          f"generating ${sum(ch[1]['revenue'] for ch in top_channels):,.2f} in attributed revenue",
            "impact": "high"
        })
        
        # Underperforming channels
        underperformers = [
            ch for ch, perf in channel_performance.items()
            if perf["conversions"] > 0 and perf["revenue"] / perf["conversions"] < 100
        ]
        
        if underperformers:
            insights.append({
                "type": "optimization",
                "title": "Optimization Opportunities",
                "description": f"Channels {', '.join(underperformers)} have low conversion values. "
                              f"Consider optimizing targeting or creative.",
                "impact": "medium",
                "action": "Review and optimize underperforming channels"
            })
        
        # Multi-touch insights
        avg_touchpoints = np.mean([
            len(r["credits"]) for r in attribution_results
        ])
        
        if avg_touchpoints > 3:
            insights.append({
                "type": "journey",
                "title": "Complex Customer Journeys",
                "description": f"Customers interact with an average of {avg_touchpoints:.1f} touchpoints. "
                              f"Consider simplifying the journey or improving channel coordination.",
                "impact": "medium"
            })
        
        return insights
    
    def _analyze_model_variance(
        self,
        comparisons: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze variance between different attribution models."""
        
        # Get all channels
        all_channels = set()
        for model_data in comparisons.values():
            all_channels.update(model_data["channel_credits"].keys())
        
        # Calculate variance for each channel
        channel_variance = {}
        
        for channel in all_channels:
            credits = [
                model_data["channel_credits"].get(channel, 0)
                for model_data in comparisons.values()
            ]
            
            channel_variance[channel] = {
                "mean": np.mean(credits),
                "std": np.std(credits),
                "cv": np.std(credits) / np.mean(credits) if np.mean(credits) > 0 else 0,
                "range": max(credits) - min(credits)
            }
        
        # Overall variance metrics
        overall_variance = {
            "avg_cv": np.mean([v["cv"] for v in channel_variance.values()]),
            "max_variance_channel": max(
                channel_variance.items(),
                key=lambda x: x[1]["cv"]
            )[0] if channel_variance else None,
            "stable_channels": [
                ch for ch, var in channel_variance.items()
                if var["cv"] < 0.1
            ],
            "volatile_channels": [
                ch for ch, var in channel_variance.items()
                if var["cv"] > 0.3
            ]
        }
        
        return {
            "channel_variance": channel_variance,
            "overall": overall_variance
        }
    
    def _recommend_attribution_model(
        self,
        comparisons: Dict[str, Any],
        variance_analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Recommend best attribution model based on analysis."""
        
        avg_cv = variance_analysis["overall"]["avg_cv"]
        
        if avg_cv < 0.15:
            return {
                "recommended_model": "linear",
                "reason": "Low variance between models suggests simple attribution is sufficient",
                "confidence": 0.85
            }
        elif avg_cv > 0.4:
            return {
                "recommended_model": "data_driven",
                "reason": "High variance indicates complex interactions requiring ML-based attribution",
                "confidence": 0.90
            }
        else:
            return {
                "recommended_model": "time_decay",
                "reason": "Moderate variance suggests time-based attribution captures journey dynamics well",
                "confidence": 0.75
            }
    
    def _prepare_ml_data(
        self,
        conversions: List[Dict[str, Any]]
    ) -> Tuple[np.ndarray, np.ndarray, Dict[str, int]]:
        """Prepare data for ML attribution model."""
        
        # Get all unique channels
        all_channels = set()
        for conversion in conversions:
            for touch in conversion["touchpoints"]:
                all_channels.add(touch["channel"])
        
        # Create channel mapping
        channel_mapping = {ch: idx for idx, ch in enumerate(sorted(all_channels))}
        
        # Create feature matrix
        X = []
        y = []
        
        for conversion in conversions:
            # Create feature vector
            features = [0] * len(channel_mapping)
            
            for touch in conversion["touchpoints"]:
                channel_idx = channel_mapping[touch["channel"]]
                features[channel_idx] = 1
            
            X.append(features)
            y.append(1 if conversion.get("converted") else 0)
        
        return np.array(X), np.array(y), channel_mapping
    
    def _calculate_conversions_without_channel(
        self,
        transitions: Dict[str, Dict[str, int]],
        excluded_channel: str
    ) -> float:
        """Calculate conversions when excluding a channel."""
        
        # Create modified transition matrix
        modified_transitions = defaultdict(lambda: defaultdict(int))
        
        for from_state, to_states in transitions.items():
            if from_state == excluded_channel:
                continue
            
            for to_state, count in to_states.items():
                if to_state == excluded_channel:
                    # Redistribute to other channels
                    other_channels = [
                        ch for ch in to_states.keys()
                        if ch != excluded_channel
                    ]
                    if other_channels:
                        for other in other_channels:
                            modified_transitions[from_state][other] += count / len(other_channels)
                else:
                    modified_transitions[from_state][to_state] += count
        
        # Calculate conversion probability
        return sum(
            modified_transitions[channel]["conversion"]
            for channel in modified_transitions
        )
    
    def _binomial_coefficient(self, n: int, k: int) -> int:
        """Calculate binomial coefficient (n choose k)."""
        if k > n:
            return 0
        if k == 0 or k == n:
            return 1
        
        k = min(k, n - k)
        c = 1
        for i in range(k):
            c = c * (n - i) // (i + 1)
        return c
    
    def _get_subsets(self, items: set, size: int) -> List[set]:
        """Get all subsets of given size."""
        import itertools
        return [set(subset) for subset in itertools.combinations(items, size)]
    
    def _calculate_coalition_value(
        self,
        conversions: List[Dict[str, Any]],
        coalition: set
    ) -> float:
        """Calculate value of a coalition of channels."""
        
        value = 0
        for conversion in conversions:
            journey_channels = set(t["channel"] for t in conversion["touchpoints"])
            
            # Check if coalition channels are in journey
            if coalition.issubset(journey_channels) and conversion.get("converted"):
                value += conversion.get("revenue", 1)
        
        return value
    
    async def _get_conversions_with_touchpoints(
        self,
        workspace_id: str,
        date_range: Dict[str, datetime],
        db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Get conversions with their touchpoint journeys."""
        
        # Mock data - in production, query from database
        return [
            {
                "id": "conv_1",
                "customer_id": "cust_1",
                "conversion_time": datetime.now() - timedelta(days=1),
                "revenue": 150.00,
                "converted": True,
                "touchpoints": [
                    {"channel": "Facebook", "timestamp": datetime.now() - timedelta(days=7)},
                    {"channel": "Google", "timestamp": datetime.now() - timedelta(days=5)},
                    {"channel": "Email", "timestamp": datetime.now() - timedelta(days=2)},
                    {"channel": "Facebook", "timestamp": datetime.now() - timedelta(days=1)}
                ]
            },
            {
                "id": "conv_2",
                "customer_id": "cust_2",
                "conversion_time": datetime.now() - timedelta(days=2),
                "revenue": 200.00,
                "converted": True,
                "touchpoints": [
                    {"channel": "Google", "timestamp": datetime.now() - timedelta(days=10)},
                    {"channel": "TikTok", "timestamp": datetime.now() - timedelta(days=8)},
                    {"channel": "Email", "timestamp": datetime.now() - timedelta(days=3)}
                ]
            },
            {
                "id": "conv_3",
                "customer_id": "cust_3",
                "conversion_time": datetime.now() - timedelta(days=1),
                "revenue": 75.00,
                "converted": True,
                "touchpoints": [
                    {"channel": "LinkedIn", "timestamp": datetime.now() - timedelta(days=5)},
                    {"channel": "Google", "timestamp": datetime.now() - timedelta(days=2)}
                ]
            }
        ]
    
    def _test_statistical_significance(
        self,
        exposed_group: List[Dict[str, Any]],
        control_group: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Test statistical significance of incrementality."""
        
        from scipy import stats
        
        exposed_conversions = [1 if c.get("converted") else 0 for c in exposed_group]
        control_conversions = [1 if c.get("converted") else 0 for c in control_group]
        
        # Chi-square test
        chi2, p_value = stats.chi2_contingency([
            [sum(exposed_conversions), len(exposed_conversions) - sum(exposed_conversions)],
            [sum(control_conversions), len(control_conversions) - sum(control_conversions)]
        ])[:2]
        
        return {
            "p_value": p_value,
            "is_significant": p_value < 0.05,
            "confidence_level": (1 - p_value) * 100
        }
    
    def _calculate_confidence_interval(
        self,
        exposed_group: List[Dict[str, Any]],
        control_group: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Calculate confidence interval for lift."""
        
        from scipy import stats
        
        exposed_rate = sum(1 for c in exposed_group if c.get("converted")) / len(exposed_group)
        control_rate = sum(1 for c in control_group if c.get("converted")) / len(control_group)
        
        # Calculate standard error
        se_exposed = np.sqrt(exposed_rate * (1 - exposed_rate) / len(exposed_group))
        se_control = np.sqrt(control_rate * (1 - control_rate) / len(control_group))
        se_diff = np.sqrt(se_exposed**2 + se_control**2)
        
        # 95% confidence interval
        z_score = 1.96
        diff = exposed_rate - control_rate
        
        return {
            "lower": diff - z_score * se_diff,
            "upper": diff + z_score * se_diff,
            "point_estimate": diff
        }
    
    def _generate_incrementality_recommendation(
        self,
        lift: float,
        significance: Dict[str, Any]
    ) -> str:
        """Generate recommendation based on incrementality results."""
        
        if not significance["is_significant"]:
            return "Results are not statistically significant. Continue testing with larger sample size."
        
        if lift > 0.2:
            return f"Channel shows strong incremental impact ({lift:.1%} lift). Consider increasing investment."
        elif lift > 0.05:
            return f"Channel shows moderate incremental impact ({lift:.1%} lift). Maintain current strategy."
        elif lift > -0.05:
            return f"Channel shows minimal incremental impact ({lift:.1%} lift). Test optimization opportunities."
        else:
            return f"Channel shows negative impact ({lift:.1%} lift). Consider pausing or major strategy revision."
    
    async def _get_historical_performance(
        self,
        workspace_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Get historical performance data for modeling."""
        
        # Mock data - in production, query from database
        return {
            "current": {
                "Facebook": {"budget": 10000, "conversions": 200},
                "Google": {"budget": 15000, "conversions": 350},
                "TikTok": {"budget": 5000, "conversions": 150},
                "Email": {"budget": 2000, "conversions": 100}
            }
        }
    
    def _build_budget_impact_model(
        self,
        historical_data: Dict[str, Any]
    ) -> RandomForestRegressor:
        """Build model to predict budget impact."""
        
        # Simple model for demonstration
        # In production, use more sophisticated modeling
        model = RandomForestRegressor(n_estimators=100, random_state=42)
        
        # Mock training data
        X = np.array([[5000], [10000], [15000], [20000]])
        y = np.array([100, 200, 300, 380])
        
        model.fit(X, y)
        return model
    
    async def _generate_budget_recommendations(
        self,
        predictions: Dict[str, Any],
        current_performance: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Generate budget allocation recommendations."""
        
        recommendations = []
        
        # Find most efficient channels
        efficiency_scores = {
            ch: pred["efficiency"]
            for ch, pred in predictions.items()
        }
        
        best_channel = max(efficiency_scores.items(), key=lambda x: x[1])[0]
        worst_channel = min(efficiency_scores.items(), key=lambda x: x[1])[0]
        
        if best_channel != worst_channel:
            recommendations.append({
                "type": "reallocation",
                "title": "Budget Reallocation Opportunity",
                "description": f"Shift budget from {worst_channel} to {best_channel} for better efficiency",
                "impact": "high",
                "estimated_gain": predictions[best_channel]["conversion_change"]
            })
        
        # Check for diminishing returns
        for channel, pred in predictions.items():
            if pred["budget_change_percentage"] > 50 and pred["conversion_change_percentage"] < 25:
                recommendations.append({
                    "type": "warning",
                    "title": f"Diminishing Returns on {channel}",
                    "description": f"Large budget increase ({pred['budget_change_percentage']:.0f}%) "
                                  f"yields modest conversion gain ({pred['conversion_change_percentage']:.0f}%)",
                    "impact": "medium"
                })
        
        return recommendations
    
    async def _get_customer_journey(
        self,
        customer_id: str,
        db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Get journey data for specific customer."""
        
        # Mock data - in production, query from database
        return [{
            "customer_id": customer_id,
            "journey_id": "journey_1",
            "first_touch_time": datetime.now() - timedelta(days=30),
            "conversion_time": datetime.now() - timedelta(days=1),
            "touchpoints": [
                {"channel": "Facebook", "action": "view", "timestamp": datetime.now() - timedelta(days=30)},
                {"channel": "Google", "action": "click", "timestamp": datetime.now() - timedelta(days=25)},
                {"channel": "Email", "action": "open", "timestamp": datetime.now() - timedelta(days=10)},
                {"channel": "Google", "action": "click", "timestamp": datetime.now() - timedelta(days=5)},
                {"channel": "Direct", "action": "purchase", "timestamp": datetime.now() - timedelta(days=1)}
            ]
        }]
    
    async def _get_all_customer_journeys(
        self,
        workspace_id: str,
        db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Get all customer journey data."""
        
        # Mock data - in production, query from database
        journeys = []
        
        # Generate sample journeys
        channels = ["Facebook", "Google", "TikTok", "Email", "LinkedIn", "Direct"]
        
        for i in range(50):
            journey_length = np.random.randint(2, 8)
            touchpoints = []
            
            for j in range(journey_length):
                touchpoints.append({
                    "channel": np.random.choice(channels),
                    "action": np.random.choice(["view", "click", "open"]),
                    "timestamp": datetime.now() - timedelta(days=30-j*4)
                })
            
            # Add conversion touchpoint
            if np.random.random() > 0.3:  # 70% conversion rate
                touchpoints.append({
                    "channel": "Direct",
                    "action": "purchase",
                    "timestamp": datetime.now() - timedelta(days=np.random.randint(0, 5))
                })
                
                journeys.append({
                    "customer_id": f"cust_{i}",
                    "journey_id": f"journey_{i}",
                    "first_touch_time": touchpoints[0]["timestamp"],
                    "conversion_time": touchpoints[-1]["timestamp"],
                    "touchpoints": touchpoints,
                    "converted": True
                })
        
        return journeys
    
    def _analyze_journey_patterns(
        self,
        journeys: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyze patterns in customer journeys."""
        
        patterns = {
            "common_paths": [],
            "conversion_by_length": {},
            "channel_sequences": defaultdict(int),
            "avg_time_between_touches": []
        }
        
        # Analyze path sequences
        path_counts = defaultdict(int)
        
        for journey in journeys:
            # Create path string
            path = " -> ".join([t["channel"] for t in journey["touchpoints"]])
            path_counts[path] += 1
            
            # Analyze channel sequences
            for i in range(len(journey["touchpoints"]) - 1):
                sequence = f"{journey['touchpoints'][i]['channel']} -> {journey['touchpoints'][i+1]['channel']}"
                patterns["channel_sequences"][sequence] += 1
        
        # Get most common paths
        patterns["common_paths"] = sorted(
            path_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        # Analyze conversion by journey length
        length_conversions = defaultdict(lambda: {"total": 0, "converted": 0})
        
        for journey in journeys:
            length = len(journey["touchpoints"])
            length_conversions[length]["total"] += 1
            if journey.get("converted"):
                length_conversions[length]["converted"] += 1
        
        patterns["conversion_by_length"] = {
            length: data["converted"] / data["total"] if data["total"] > 0 else 0
            for length, data in length_conversions.items()
        }
        
        return patterns
    
    def _build_journey_graph(
        self,
        journeys: List[Dict[str, Any]]
    ) -> nx.DiGraph:
        """Build directed graph of customer journeys."""
        
        G = nx.DiGraph()
        
        # Add edges from journeys
        for journey in journeys:
            touchpoints = journey["touchpoints"]
            
            # Add start node
            if touchpoints:
                G.add_edge("START", touchpoints[0]["channel"], weight=1)
            
            # Add journey edges
            for i in range(len(touchpoints) - 1):
                current = touchpoints[i]["channel"]
                next_node = touchpoints[i + 1]["channel"]
                
                if G.has_edge(current, next_node):
                    G[current][next_node]["weight"] += 1
                else:
                    G.add_edge(current, next_node, weight=1)
            
            # Add conversion edge
            if touchpoints and journey.get("converted"):
                last_channel = touchpoints[-1]["channel"]
                G.add_edge(last_channel, "CONVERSION", weight=1)
        
        return G
    
    def _find_optimal_paths(
        self,
        journey_graph: nx.DiGraph
    ) -> List[Dict[str, Any]]:
        """Find optimal conversion paths in journey graph."""
        
        optimal_paths = []
        
        try:
            # Find all paths from START to CONVERSION
            all_paths = list(nx.all_simple_paths(
                journey_graph,
                source="START",
                target="CONVERSION",
                cutoff=10
            ))
            
            # Calculate path metrics
            for path in all_paths[:20]:  # Limit to top 20 paths
                path_weight = 0
                for i in range(len(path) - 1):
                    if journey_graph.has_edge(path[i], path[i + 1]):
                        path_weight += journey_graph[path[i]][path[i + 1]]["weight"]
                
                optimal_paths.append({
                    "path": " -> ".join(path[1:-1]),  # Exclude START and CONVERSION
                    "frequency": path_weight,
                    "length": len(path) - 2
                })
            
            # Sort by frequency
            optimal_paths.sort(key=lambda x: x["frequency"], reverse=True)
            
        except nx.NetworkXNoPath:
            logger.warning("No paths found from START to CONVERSION")
        
        return optimal_paths[:10]  # Return top 10 paths
    
    async def _generate_journey_recommendations(
        self,
        patterns: Dict[str, Any],
        optimal_paths: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Generate recommendations based on journey analysis."""
        
        recommendations = []
        
        # Recommend optimal path length
        best_length = max(
            patterns["conversion_by_length"].items(),
            key=lambda x: x[1]
        )[0] if patterns["conversion_by_length"] else 0
        
        recommendations.append({
            "type": "optimization",
            "title": "Optimal Journey Length",
            "description": f"Journeys with {best_length} touchpoints have the highest conversion rate",
            "action": f"Design campaigns to guide customers through {best_length} meaningful interactions"
        })
        
        # Recommend high-frequency paths
        if optimal_paths:
            top_path = optimal_paths[0]
            recommendations.append({
                "type": "strategy",
                "title": "Most Successful Path",
                "description": f"The path '{top_path['path']}' leads to most conversions",
                "action": "Optimize budget allocation to support this journey sequence"
            })
        
        # Channel sequence recommendations
        top_sequences = sorted(
            patterns["channel_sequences"].items(),
            key=lambda x: x[1],
            reverse=True
        )[:3]
        
        if top_sequences:
            recommendations.append({
                "type": "tactics",
                "title": "Effective Channel Transitions",
                "description": f"Top performing sequences: {', '.join([s[0] for s in top_sequences])}",
                "action": "Ensure smooth handoffs between these channel pairs"
            })
        
        return recommendations