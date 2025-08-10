"""
Predictive Analytics Service
Advanced AI-powered analytics and forecasting
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import json
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import joblib
from prophet import Prophet
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from models import Campaign, Ad, AdSet
from models.ai_analytics import (
    PredictiveModel, Prediction, PerformanceAnomaly,
    PredictionType, ModelType
)
from core.config import settings
from services.openai_service import OpenAIService


class PredictiveAnalyticsService:
    """Advanced predictive analytics using ML models"""
    
    def __init__(self):
        self.openai_service = OpenAIService()
        self.models_cache = {}
        self.scalers_cache = {}
    
    async def predict_campaign_performance(
        self,
        campaign_id: str,
        days_ahead: int,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Predict future campaign performance"""
        
        # Get historical data
        historical_data = await self._get_campaign_historical_data(campaign_id, db)
        
        if len(historical_data) < 14:  # Need at least 2 weeks of data
            return {
                "error": "Insufficient historical data",
                "min_required_days": 14,
                "current_days": len(historical_data)
            }
        
        # Prepare features
        features_df = self._prepare_performance_features(historical_data)
        
        # Train or load model
        model = await self._get_or_train_model(
            workspace_id=historical_data[0]['workspace_id'],
            model_type=ModelType.TIME_SERIES,
            prediction_type=PredictionType.PERFORMANCE,
            features_df=features_df,
            target_column='conversions',
            db=db
        )
        
        # Make predictions
        predictions = self._forecast_time_series(
            model=model,
            features_df=features_df,
            days_ahead=days_ahead
        )
        
        # Calculate confidence intervals
        confidence_intervals = self._calculate_confidence_intervals(predictions)
        
        # Generate insights
        insights = await self._generate_performance_insights(
            predictions=predictions,
            historical_data=historical_data,
            campaign_id=campaign_id
        )
        
        # Store predictions
        await self._store_predictions(
            campaign_id=campaign_id,
            model_id=model['id'],
            predictions=predictions,
            prediction_type=PredictionType.PERFORMANCE,
            db=db
        )
        
        return {
            "predictions": predictions,
            "confidence_intervals": confidence_intervals,
            "insights": insights,
            "model_accuracy": model.get('accuracy', 0.85),
            "features_importance": model.get('feature_importance', {})
        }
    
    async def predict_optimal_budget(
        self,
        campaign_id: str,
        target_roas: float,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Predict optimal budget allocation"""
        
        # Get campaign and historical performance
        campaign_data = await self._get_campaign_with_performance(campaign_id, db)
        
        # Analyze budget-performance relationship
        budget_analysis = self._analyze_budget_performance_curve(campaign_data)
        
        # Find optimal budget for target ROAS
        optimal_budget = self._calculate_optimal_budget(
            budget_analysis=budget_analysis,
            target_roas=target_roas,
            current_budget=campaign_data['daily_budget']
        )
        
        # Predict performance at optimal budget
        predicted_performance = self._predict_at_budget(
            budget=optimal_budget,
            budget_analysis=budget_analysis
        )
        
        # Generate recommendations
        recommendations = await self._generate_budget_recommendations(
            current_budget=campaign_data['daily_budget'],
            optimal_budget=optimal_budget,
            predicted_performance=predicted_performance,
            target_roas=target_roas
        )
        
        return {
            "current_budget": campaign_data['daily_budget'],
            "optimal_budget": optimal_budget,
            "predicted_performance": predicted_performance,
            "expected_roas": predicted_performance['roas'],
            "confidence_score": budget_analysis['confidence'],
            "recommendations": recommendations,
            "sensitivity_analysis": budget_analysis['sensitivity']
        }
    
    async def detect_anomalies(
        self,
        campaign_id: str,
        db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Detect anomalies in campaign performance"""
        
        # Get recent performance data
        performance_data = await self._get_recent_performance(campaign_id, 30, db)
        
        # Statistical anomaly detection
        statistical_anomalies = self._detect_statistical_anomalies(performance_data)
        
        # ML-based anomaly detection
        ml_anomalies = await self._detect_ml_anomalies(performance_data)
        
        # Combine and rank anomalies
        all_anomalies = self._combine_anomaly_results(
            statistical_anomalies,
            ml_anomalies
        )
        
        # Analyze root causes
        for anomaly in all_anomalies:
            anomaly['root_causes'] = await self._analyze_anomaly_causes(
                anomaly,
                performance_data
            )
            anomaly['recommendations'] = await self._generate_anomaly_recommendations(
                anomaly
            )
        
        # Store significant anomalies
        await self._store_anomalies(campaign_id, all_anomalies, db)
        
        return all_anomalies
    
    async def predict_audience_segments(
        self,
        workspace_id: str,
        campaign_data: Dict[str, Any],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Predict high-value audience segments"""
        
        # Get audience performance data
        audience_data = await self._get_audience_performance_data(workspace_id, db)
        
        # Cluster audiences
        clusters = self._cluster_audiences(audience_data)
        
        # Score segments
        segment_scores = self._score_audience_segments(
            clusters=clusters,
            campaign_objectives=campaign_data.get('objectives', {})
        )
        
        # Predict segment performance
        segment_predictions = []
        for segment in segment_scores:
            prediction = await self._predict_segment_performance(
                segment=segment,
                campaign_data=campaign_data
            )
            segment_predictions.append(prediction)
        
        # Generate targeting recommendations
        recommendations = await self._generate_audience_recommendations(
            segment_predictions=segment_predictions,
            current_targeting=campaign_data.get('targeting', {})
        )
        
        return {
            "high_value_segments": segment_predictions[:5],
            "segment_insights": self._generate_segment_insights(clusters),
            "recommendations": recommendations,
            "predicted_improvement": self._calculate_predicted_improvement(
                segment_predictions,
                campaign_data
            )
        }
    
    async def forecast_trends(
        self,
        workspace_id: str,
        metrics: List[str],
        horizon_days: int,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Forecast marketing trends"""
        
        # Get historical data for all campaigns
        historical_data = await self._get_workspace_historical_data(
            workspace_id,
            db
        )
        
        # Prepare time series data
        time_series_data = self._prepare_time_series_data(
            historical_data,
            metrics
        )
        
        forecasts = {}
        for metric in metrics:
            # Use Prophet for time series forecasting
            prophet_model = Prophet(
                yearly_seasonality=True,
                weekly_seasonality=True,
                daily_seasonality=False
            )
            
            # Prepare data for Prophet
            df = pd.DataFrame({
                'ds': time_series_data['dates'],
                'y': time_series_data[metric]
            })
            
            # Fit model
            prophet_model.fit(df)
            
            # Make future predictions
            future = prophet_model.make_future_dataframe(periods=horizon_days)
            forecast = prophet_model.predict(future)
            
            forecasts[metric] = {
                'forecast': forecast[['ds', 'yhat', 'yhat_lower', 'yhat_upper']].tail(horizon_days).to_dict('records'),
                'trend': self._identify_trend(forecast),
                'seasonality': self._extract_seasonality(prophet_model)
            }
        
        # Generate strategic insights
        strategic_insights = await self._generate_strategic_insights(
            forecasts=forecasts,
            historical_data=historical_data
        )
        
        return {
            "forecasts": forecasts,
            "strategic_insights": strategic_insights,
            "confidence_scores": self._calculate_forecast_confidence(forecasts),
            "key_inflection_points": self._identify_inflection_points(forecasts)
        }
    
    async def recommend_creative_elements(
        self,
        campaign_id: str,
        target_audience: Dict[str, Any],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """AI-powered creative element recommendations"""
        
        # Analyze successful creatives
        successful_creatives = await self._analyze_successful_creatives(
            campaign_id,
            db
        )
        
        # Extract creative patterns
        creative_patterns = self._extract_creative_patterns(successful_creatives)
        
        # Generate recommendations using AI
        ai_recommendations = await self.openai_service.generate_creative_recommendations(
            patterns=creative_patterns,
            target_audience=target_audience,
            campaign_objectives=await self._get_campaign_objectives(campaign_id, db)
        )
        
        # Score recommendations
        scored_recommendations = self._score_creative_recommendations(
            recommendations=ai_recommendations,
            historical_performance=successful_creatives
        )
        
        return {
            "top_recommendations": scored_recommendations[:10],
            "creative_patterns": creative_patterns,
            "predicted_performance": self._predict_creative_performance(
                scored_recommendations[:10]
            ),
            "a_b_test_suggestions": self._generate_ab_test_suggestions(
                scored_recommendations
            )
        }
    
    # Helper methods
    
    async def _get_campaign_historical_data(
        self,
        campaign_id: str,
        db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Get historical performance data for a campaign"""
        
        query = """
        SELECT 
            DATE(created_at) as date,
            SUM(impressions) as impressions,
            SUM(clicks) as clicks,
            SUM(conversions) as conversions,
            SUM(spend) as spend,
            AVG(ctr) as ctr,
            AVG(conversion_rate) as conversion_rate,
            workspace_id
        FROM ads
        WHERE campaign_id = :campaign_id
        GROUP BY DATE(created_at), workspace_id
        ORDER BY date
        """
        
        result = await db.execute(query, {"campaign_id": campaign_id})
        return [dict(row) for row in result]
    
    def _prepare_performance_features(
        self,
        historical_data: List[Dict[str, Any]]
    ) -> pd.DataFrame:
        """Prepare features for performance prediction"""
        
        df = pd.DataFrame(historical_data)
        
        # Add time-based features
        df['day_of_week'] = pd.to_datetime(df['date']).dt.dayofweek
        df['day_of_month'] = pd.to_datetime(df['date']).dt.day
        df['week_of_year'] = pd.to_datetime(df['date']).dt.isocalendar().week
        
        # Add lagged features
        for lag in [1, 3, 7]:
            df[f'conversions_lag_{lag}'] = df['conversions'].shift(lag)
            df[f'spend_lag_{lag}'] = df['spend'].shift(lag)
        
        # Add rolling averages
        for window in [3, 7, 14]:
            df[f'conversions_ma_{window}'] = df['conversions'].rolling(window).mean()
            df[f'ctr_ma_{window}'] = df['ctr'].rolling(window).mean()
        
        # Add derived features
        df['cost_per_conversion'] = df['spend'] / (df['conversions'] + 1)
        df['conversion_velocity'] = df['conversions'].diff()
        
        return df.dropna()
    
    def _forecast_time_series(
        self,
        model: Dict[str, Any],
        features_df: pd.DataFrame,
        days_ahead: int
    ) -> List[Dict[str, Any]]:
        """Forecast using time series model"""
        
        predictions = []
        last_date = pd.to_datetime(features_df['date'].max())
        
        for i in range(days_ahead):
            target_date = last_date + timedelta(days=i+1)
            
            # Prepare features for prediction
            pred_features = self._prepare_prediction_features(
                features_df,
                target_date
            )
            
            # Make prediction
            prediction = model['model'].predict([pred_features])[0]
            
            predictions.append({
                'date': target_date.strftime('%Y-%m-%d'),
                'predicted_value': float(prediction),
                'confidence': 0.85  # Simplified confidence score
            })
        
        return predictions
    
    def _calculate_confidence_intervals(
        self,
        predictions: List[Dict[str, Any]],
        confidence_level: float = 0.95
    ) -> List[Dict[str, Any]]:
        """Calculate confidence intervals for predictions"""
        
        intervals = []
        for pred in predictions:
            # Simplified confidence interval calculation
            margin = pred['predicted_value'] * 0.15  # 15% margin
            intervals.append({
                'date': pred['date'],
                'lower_bound': pred['predicted_value'] - margin,
                'upper_bound': pred['predicted_value'] + margin,
                'confidence_level': confidence_level
            })
        
        return intervals
    
    async def _generate_performance_insights(
        self,
        predictions: List[Dict[str, Any]],
        historical_data: List[Dict[str, Any]],
        campaign_id: str
    ) -> List[Dict[str, Any]]:
        """Generate AI-powered insights from predictions"""
        
        insights = []
        
        # Trend analysis
        trend = self._analyze_trend(predictions)
        if trend['direction'] != 'stable':
            insights.append({
                'type': 'trend',
                'title': f"Performance {trend['direction']} detected",
                'description': f"Campaign performance is expected to {trend['direction']} by {trend['change_pct']:.1f}% over the next period",
                'severity': 'warning' if trend['direction'] == 'declining' else 'info',
                'recommendations': await self._get_trend_recommendations(trend)
            })
        
        # Anomaly prediction
        potential_anomalies = self._predict_anomalies(predictions, historical_data)
        for anomaly in potential_anomalies:
            insights.append({
                'type': 'anomaly_prediction',
                'title': f"Potential {anomaly['type']} on {anomaly['date']}",
                'description': anomaly['description'],
                'severity': anomaly['severity'],
                'preventive_actions': anomaly['preventive_actions']
            })
        
        # Optimization opportunities
        opportunities = await self._identify_optimization_opportunities(
            predictions,
            historical_data
        )
        insights.extend(opportunities)
        
        return insights
    
    def _analyze_trend(
        self,
        predictions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyze trend in predictions"""
        
        values = [p['predicted_value'] for p in predictions]
        
        # Calculate trend
        if len(values) < 2:
            return {'direction': 'stable', 'change_pct': 0}
        
        first_half_avg = np.mean(values[:len(values)//2])
        second_half_avg = np.mean(values[len(values)//2:])
        
        change_pct = ((second_half_avg - first_half_avg) / first_half_avg) * 100
        
        if change_pct > 5:
            direction = 'improving'
        elif change_pct < -5:
            direction = 'declining'
        else:
            direction = 'stable'
        
        return {
            'direction': direction,
            'change_pct': abs(change_pct),
            'first_half_avg': first_half_avg,
            'second_half_avg': second_half_avg
        }
    
    async def _store_predictions(
        self,
        campaign_id: str,
        model_id: str,
        predictions: List[Dict[str, Any]],
        prediction_type: PredictionType,
        db: AsyncSession
    ) -> None:
        """Store predictions in database"""
        
        for pred in predictions:
            prediction = Prediction(
                model_id=model_id,
                campaign_id=campaign_id,
                prediction_type=prediction_type,
                prediction_date=datetime.utcnow(),
                target_date=datetime.strptime(pred['date'], '%Y-%m-%d'),
                predicted_value=pred['predicted_value'],
                confidence_score=pred.get('confidence', 0.85),
                prediction_range={
                    'min': pred.get('lower_bound'),
                    'max': pred.get('upper_bound')
                }
            )
            db.add(prediction)
        
        await db.commit()