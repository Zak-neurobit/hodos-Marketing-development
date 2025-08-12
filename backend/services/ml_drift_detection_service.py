"""
ML Model Drift Detection Service
Monitors machine learning models for performance degradation and data drift
"""

import asyncio
import json
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum
import numpy as np
from scipy import stats
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
import pandas as pd
from collections import defaultdict
import uuid

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from loguru import logger
import joblib

from core.config import settings
from core.cache import cache_service
from services.crewai_service import CrewAIService
from services.realtime_analytics_service import realtime_analytics_service


class DriftType(str, Enum):
    """Types of model drift"""
    CONCEPT_DRIFT = "concept_drift"  # Change in relationship between input and output
    DATA_DRIFT = "data_drift"  # Change in input data distribution
    PREDICTION_DRIFT = "prediction_drift"  # Change in model predictions distribution
    PERFORMANCE_DRIFT = "performance_drift"  # Degradation in model performance


class DriftSeverity(str, Enum):
    """Severity levels for drift detection"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    MINIMAL = "minimal"


class ModelMetrics:
    """Container for model performance metrics"""
    def __init__(
        self,
        accuracy: float = 0.0,
        precision: float = 0.0,
        recall: float = 0.0,
        f1: float = 0.0,
        auc: float = 0.0,
        timestamp: datetime = None
    ):
        self.accuracy = accuracy
        self.precision = precision
        self.recall = recall
        self.f1 = f1
        self.auc = auc
        self.timestamp = timestamp or datetime.utcnow()


class MLDriftDetectionService:
    """Service for detecting and handling ML model drift"""
    
    def __init__(self):
        self.crewai = CrewAIService()
        self.monitored_models = {}
        self.baseline_distributions = {}
        self.performance_baselines = {}
        self.drift_thresholds = {
            "psi": 0.1,  # Population Stability Index
            "kl_divergence": 0.1,  # Kullback-Leibler divergence
            "js_divergence": 0.1,  # Jensen-Shannon divergence
            "wasserstein": 0.05,  # Wasserstein distance
            "performance_drop": 0.05  # 5% performance drop
        }
        self._initialize_monitoring()
    
    def _initialize_monitoring(self):
        """Initialize model monitoring configuration"""
        self.monitored_models = {
            "click_fraud_detector": {
                "type": "classification",
                "metrics": ["accuracy", "precision", "recall", "f1"],
                "input_features": ["hour_of_day", "click_rate", "session_duration", "is_mobile"],
                "update_frequency": "daily",
                "last_checked": None
            },
            "conversion_predictor": {
                "type": "regression",
                "metrics": ["rmse", "mae", "r2"],
                "input_features": ["user_engagement", "ad_relevance", "landing_page_score"],
                "update_frequency": "weekly",
                "last_checked": None
            },
            "audience_segmentation": {
                "type": "clustering",
                "metrics": ["silhouette_score", "calinski_harabasz"],
                "input_features": ["demographics", "behavior", "interests"],
                "update_frequency": "monthly",
                "last_checked": None
            },
            "bid_optimizer": {
                "type": "regression",
                "metrics": ["rmse", "mae"],
                "input_features": ["competition", "quality_score", "historical_cpc"],
                "update_frequency": "daily",
                "last_checked": None
            }
        }
    
    async def monitor_model(
        self,
        model_name: str,
        current_data: pd.DataFrame,
        current_predictions: np.ndarray,
        actual_outcomes: Optional[np.ndarray] = None,
        db: Optional[AsyncSession] = None
    ) -> Dict[str, Any]:
        """
        Monitor a specific model for drift
        
        Args:
            model_name: Name of the model to monitor
            current_data: Current input data
            current_predictions: Model predictions on current data
            actual_outcomes: Actual outcomes (if available)
            db: Database session
        
        Returns:
            Drift detection results
        """
        
        if model_name not in self.monitored_models:
            raise ValueError(f"Model {model_name} not registered for monitoring")
        
        model_config = self.monitored_models[model_name]
        
        # Detect different types of drift
        drift_results = {
            "model_name": model_name,
            "timestamp": datetime.utcnow().isoformat(),
            "drift_detected": False,
            "drift_types": [],
            "severity": DriftSeverity.MINIMAL,
            "metrics": {},
            "recommendations": []
        }
        
        # Check data drift
        data_drift = await self._detect_data_drift(
            model_name,
            current_data,
            model_config["input_features"]
        )
        if data_drift["detected"]:
            drift_results["drift_types"].append(DriftType.DATA_DRIFT)
            drift_results["metrics"]["data_drift"] = data_drift
        
        # Check prediction drift
        prediction_drift = await self._detect_prediction_drift(
            model_name,
            current_predictions
        )
        if prediction_drift["detected"]:
            drift_results["drift_types"].append(DriftType.PREDICTION_DRIFT)
            drift_results["metrics"]["prediction_drift"] = prediction_drift
        
        # Check performance drift if actual outcomes available
        if actual_outcomes is not None:
            performance_drift = await self._detect_performance_drift(
                model_name,
                current_predictions,
                actual_outcomes,
                model_config["type"]
            )
            if performance_drift["detected"]:
                drift_results["drift_types"].append(DriftType.PERFORMANCE_DRIFT)
                drift_results["metrics"]["performance_drift"] = performance_drift
        
        # Check concept drift
        if actual_outcomes is not None:
            concept_drift = await self._detect_concept_drift(
                model_name,
                current_data,
                actual_outcomes
            )
            if concept_drift["detected"]:
                drift_results["drift_types"].append(DriftType.CONCEPT_DRIFT)
                drift_results["metrics"]["concept_drift"] = concept_drift
        
        # Determine overall severity
        if drift_results["drift_types"]:
            drift_results["drift_detected"] = True
            drift_results["severity"] = self._calculate_drift_severity(
                drift_results["metrics"]
            )
            
            # Generate recommendations
            drift_results["recommendations"] = await self._generate_recommendations(
                model_name,
                drift_results
            )
            
            # Store drift event
            await self._store_drift_event(model_name, drift_results)
            
            # Handle drift based on severity
            if drift_results["severity"] in [DriftSeverity.HIGH, DriftSeverity.CRITICAL]:
                await self._handle_severe_drift(model_name, drift_results, db)
        
        # Update monitoring state
        self.monitored_models[model_name]["last_checked"] = datetime.utcnow()
        
        return drift_results
    
    async def _detect_data_drift(
        self,
        model_name: str,
        current_data: pd.DataFrame,
        features: List[str]
    ) -> Dict[str, Any]:
        """Detect drift in input data distribution"""
        
        # Get baseline distribution
        baseline = await self._get_baseline_distribution(model_name)
        if not baseline:
            # Store current as baseline if none exists
            await self._store_baseline_distribution(model_name, current_data, features)
            return {"detected": False, "message": "Baseline established"}
        
        drift_scores = {}
        
        for feature in features:
            if feature not in current_data.columns:
                continue
            
            current_values = current_data[feature].values
            baseline_values = baseline.get(feature, {}).get("values", [])
            
            if len(baseline_values) == 0:
                continue
            
            # Calculate Population Stability Index (PSI)
            psi = self._calculate_psi(baseline_values, current_values)
            drift_scores[f"{feature}_psi"] = psi
            
            # Calculate KL Divergence
            kl_div = self._calculate_kl_divergence(baseline_values, current_values)
            drift_scores[f"{feature}_kl"] = kl_div
            
            # Calculate Wasserstein Distance
            wasserstein = stats.wasserstein_distance(baseline_values, current_values)
            drift_scores[f"{feature}_wasserstein"] = wasserstein
        
        # Check if any drift exceeds threshold
        drift_detected = any(
            score > self.drift_thresholds.get(metric.split('_')[-1], 0.1)
            for metric, score in drift_scores.items()
        )
        
        return {
            "detected": drift_detected,
            "scores": drift_scores,
            "threshold_violations": [
                metric for metric, score in drift_scores.items()
                if score > self.drift_thresholds.get(metric.split('_')[-1], 0.1)
            ]
        }
    
    async def _detect_prediction_drift(
        self,
        model_name: str,
        current_predictions: np.ndarray
    ) -> Dict[str, Any]:
        """Detect drift in model predictions distribution"""
        
        # Get baseline predictions
        baseline = await self._get_baseline_predictions(model_name)
        if not baseline:
            await self._store_baseline_predictions(model_name, current_predictions)
            return {"detected": False, "message": "Baseline established"}
        
        baseline_preds = np.array(baseline)
        
        # For classification, check class distribution
        if len(np.unique(current_predictions)) < 10:  # Likely classification
            current_dist = np.bincount(current_predictions.astype(int))
            baseline_dist = np.bincount(baseline_preds.astype(int))
            
            # Normalize
            current_dist = current_dist / current_dist.sum()
            baseline_dist = baseline_dist / baseline_dist.sum()
            
            # Chi-square test
            chi2, p_value = stats.chisquare(current_dist, baseline_dist)
            
            drift_detected = p_value < 0.05
        else:
            # For regression, use KS test
            ks_stat, p_value = stats.ks_2samp(baseline_preds, current_predictions)
            drift_detected = p_value < 0.05
        
        return {
            "detected": drift_detected,
            "p_value": float(p_value),
            "current_mean": float(np.mean(current_predictions)),
            "baseline_mean": float(np.mean(baseline_preds)),
            "distribution_shift": float(abs(np.mean(current_predictions) - np.mean(baseline_preds)))
        }
    
    async def _detect_performance_drift(
        self,
        model_name: str,
        predictions: np.ndarray,
        actual_outcomes: np.ndarray,
        model_type: str
    ) -> Dict[str, Any]:
        """Detect degradation in model performance"""
        
        # Calculate current metrics
        current_metrics = self._calculate_performance_metrics(
            predictions,
            actual_outcomes,
            model_type
        )
        
        # Get baseline performance
        baseline_metrics = await self._get_baseline_performance(model_name)
        if not baseline_metrics:
            await self._store_baseline_performance(model_name, current_metrics)
            return {"detected": False, "message": "Baseline established"}
        
        # Check for performance drop
        performance_drops = {}
        drift_detected = False
        
        for metric, current_value in current_metrics.items():
            baseline_value = baseline_metrics.get(metric, current_value)
            if baseline_value > 0:
                drop = (baseline_value - current_value) / baseline_value
                performance_drops[metric] = drop
                
                if drop > self.drift_thresholds["performance_drop"]:
                    drift_detected = True
        
        return {
            "detected": drift_detected,
            "current_metrics": current_metrics,
            "baseline_metrics": baseline_metrics,
            "performance_drops": performance_drops
        }
    
    async def _detect_concept_drift(
        self,
        model_name: str,
        features: pd.DataFrame,
        outcomes: np.ndarray
    ) -> Dict[str, Any]:
        """Detect changes in relationship between features and outcomes"""
        
        # Calculate feature-outcome correlations
        current_correlations = {}
        for col in features.columns:
            correlation = np.corrcoef(features[col].values, outcomes)[0, 1]
            current_correlations[col] = float(correlation)
        
        # Get baseline correlations
        baseline_correlations = await self._get_baseline_correlations(model_name)
        if not baseline_correlations:
            await self._store_baseline_correlations(model_name, current_correlations)
            return {"detected": False, "message": "Baseline established"}
        
        # Check for significant correlation changes
        correlation_changes = {}
        drift_detected = False
        
        for feature, current_corr in current_correlations.items():
            baseline_corr = baseline_correlations.get(feature, current_corr)
            change = abs(current_corr - baseline_corr)
            correlation_changes[feature] = change
            
            if change > 0.2:  # Significant correlation change
                drift_detected = True
        
        return {
            "detected": drift_detected,
            "correlation_changes": correlation_changes,
            "max_change": max(correlation_changes.values())
        }
    
    def _calculate_psi(
        self,
        baseline: np.ndarray,
        current: np.ndarray,
        n_bins: int = 10
    ) -> float:
        """Calculate Population Stability Index"""
        
        # Create bins based on baseline
        _, bin_edges = np.histogram(baseline, bins=n_bins)
        
        # Calculate frequencies
        baseline_freq, _ = np.histogram(baseline, bins=bin_edges)
        current_freq, _ = np.histogram(current, bins=bin_edges)
        
        # Normalize
        baseline_freq = baseline_freq / len(baseline)
        current_freq = current_freq / len(current)
        
        # Add small epsilon to avoid log(0)
        epsilon = 1e-10
        baseline_freq = baseline_freq + epsilon
        current_freq = current_freq + epsilon
        
        # Calculate PSI
        psi = np.sum((current_freq - baseline_freq) * np.log(current_freq / baseline_freq))
        
        return float(psi)
    
    def _calculate_kl_divergence(
        self,
        baseline: np.ndarray,
        current: np.ndarray,
        n_bins: int = 10
    ) -> float:
        """Calculate Kullback-Leibler divergence"""
        
        # Create common bins
        all_values = np.concatenate([baseline, current])
        _, bin_edges = np.histogram(all_values, bins=n_bins)
        
        # Calculate distributions
        p, _ = np.histogram(baseline, bins=bin_edges, density=True)
        q, _ = np.histogram(current, bins=bin_edges, density=True)
        
        # Normalize
        p = p / p.sum()
        q = q / q.sum()
        
        # Add small epsilon
        epsilon = 1e-10
        p = p + epsilon
        q = q + epsilon
        
        # Calculate KL divergence
        kl_div = np.sum(p * np.log(p / q))
        
        return float(kl_div)
    
    def _calculate_performance_metrics(
        self,
        predictions: np.ndarray,
        actual: np.ndarray,
        model_type: str
    ) -> Dict[str, float]:
        """Calculate performance metrics based on model type"""
        
        metrics = {}
        
        if model_type == "classification":
            metrics["accuracy"] = accuracy_score(actual, predictions)
            metrics["precision"] = precision_score(
                actual, predictions, average='weighted', zero_division=0
            )
            metrics["recall"] = recall_score(
                actual, predictions, average='weighted', zero_division=0
            )
            metrics["f1"] = f1_score(
                actual, predictions, average='weighted', zero_division=0
            )
        
        elif model_type == "regression":
            from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
            
            metrics["rmse"] = np.sqrt(mean_squared_error(actual, predictions))
            metrics["mae"] = mean_absolute_error(actual, predictions)
            metrics["r2"] = r2_score(actual, predictions)
        
        elif model_type == "clustering":
            # For clustering, we need different metrics
            # This would require the full dataset, not just predictions
            metrics["n_clusters"] = len(np.unique(predictions))
        
        return metrics
    
    def _calculate_drift_severity(
        self,
        drift_metrics: Dict[str, Any]
    ) -> DriftSeverity:
        """Calculate overall drift severity"""
        
        severity_scores = []
        
        # Data drift severity
        if "data_drift" in drift_metrics and drift_metrics["data_drift"]["detected"]:
            violations = len(drift_metrics["data_drift"]["threshold_violations"])
            if violations > 5:
                severity_scores.append(4)  # Critical
            elif violations > 3:
                severity_scores.append(3)  # High
            elif violations > 1:
                severity_scores.append(2)  # Medium
            else:
                severity_scores.append(1)  # Low
        
        # Performance drift severity
        if "performance_drift" in drift_metrics and drift_metrics["performance_drift"]["detected"]:
            max_drop = max(drift_metrics["performance_drift"]["performance_drops"].values())
            if max_drop > 0.2:
                severity_scores.append(4)
            elif max_drop > 0.1:
                severity_scores.append(3)
            elif max_drop > 0.05:
                severity_scores.append(2)
            else:
                severity_scores.append(1)
        
        # Concept drift is always high severity
        if "concept_drift" in drift_metrics and drift_metrics["concept_drift"]["detected"]:
            severity_scores.append(3)
        
        # Calculate overall severity
        if not severity_scores:
            return DriftSeverity.MINIMAL
        
        avg_severity = np.mean(severity_scores)
        
        if avg_severity >= 3.5:
            return DriftSeverity.CRITICAL
        elif avg_severity >= 2.5:
            return DriftSeverity.HIGH
        elif avg_severity >= 1.5:
            return DriftSeverity.MEDIUM
        elif avg_severity >= 0.5:
            return DriftSeverity.LOW
        else:
            return DriftSeverity.MINIMAL
    
    async def _generate_recommendations(
        self,
        model_name: str,
        drift_results: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Generate recommendations based on drift detection results"""
        
        recommendations = []
        
        if DriftType.DATA_DRIFT in drift_results["drift_types"]:
            recommendations.append({
                "type": "data_quality",
                "priority": "high",
                "action": "Review data collection pipeline",
                "details": "Significant changes detected in input data distribution. Check for data quality issues or changes in data sources."
            })
            recommendations.append({
                "type": "feature_engineering",
                "priority": "medium",
                "action": "Update feature preprocessing",
                "details": "Consider updating feature scaling or transformation methods to handle new data distribution."
            })
        
        if DriftType.PERFORMANCE_DRIFT in drift_results["drift_types"]:
            recommendations.append({
                "type": "model_retraining",
                "priority": "critical",
                "action": "Immediate model retraining required",
                "details": f"Model performance has degraded significantly. Schedule retraining with recent data."
            })
        
        if DriftType.CONCEPT_DRIFT in drift_results["drift_types"]:
            recommendations.append({
                "type": "model_architecture",
                "priority": "high",
                "action": "Review model architecture",
                "details": "The relationship between features and outcomes has changed. Consider updating model architecture or features."
            })
            recommendations.append({
                "type": "business_validation",
                "priority": "high",
                "action": "Validate business assumptions",
                "details": "Concept drift may indicate changes in business environment or user behavior."
            })
        
        if drift_results["severity"] == DriftSeverity.CRITICAL:
            recommendations.append({
                "type": "fallback",
                "priority": "critical",
                "action": "Enable fallback model",
                "details": "Consider switching to a fallback model or rule-based system until drift is addressed."
            })
        
        # Use AI for additional recommendations
        ai_recommendations = await self.crewai.process_request(
            agent_type="ml_engineer",
            request={
                "action": "analyze_drift",
                "model_name": model_name,
                "drift_results": drift_results
            }
        )
        
        if ai_recommendations.get("recommendations"):
            recommendations.extend(ai_recommendations["recommendations"])
        
        return recommendations
    
    async def _handle_severe_drift(
        self,
        model_name: str,
        drift_results: Dict[str, Any],
        db: Optional[AsyncSession]
    ):
        """Handle severe drift cases"""
        
        # Log critical event
        logger.critical(
            f"Severe drift detected in model {model_name}: "
            f"Severity={drift_results['severity']}, Types={drift_results['drift_types']}"
        )
        
        # Send real-time alert
        await realtime_analytics_service.publish_event(
            "ml_drift_alert",
            {
                "type": "model_drift_detected",
                "model_name": model_name,
                "severity": drift_results["severity"].value,
                "drift_types": [dt.value for dt in drift_results["drift_types"]],
                "timestamp": datetime.utcnow().isoformat()
            }
        )
        
        # Store alert for dashboard
        alert_data = {
            "id": str(uuid.uuid4()),
            "model_name": model_name,
            "severity": drift_results["severity"].value,
            "drift_results": drift_results,
            "created_at": datetime.utcnow().isoformat(),
            "status": "active"
        }
        
        await cache_service.set(
            f"ml_drift_alert:{model_name}:{alert_data['id']}",
            alert_data,
            ttl=86400 * 30  # 30 days
        )
        
        # Trigger automated response if configured
        if drift_results["severity"] == DriftSeverity.CRITICAL:
            await self._trigger_automated_response(model_name, drift_results)
    
    async def _trigger_automated_response(
        self,
        model_name: str,
        drift_results: Dict[str, Any]
    ):
        """Trigger automated response to critical drift"""
        
        # Check if automated retraining is enabled
        if settings.ML_AUTO_RETRAIN_ENABLED:
            # Schedule retraining job
            job_id = str(uuid.uuid4())
            job_data = {
                "job_id": job_id,
                "model_name": model_name,
                "trigger": "drift_detection",
                "drift_results": drift_results,
                "scheduled_at": datetime.utcnow().isoformat(),
                "status": "scheduled"
            }
            
            await cache_service.lpush("ml_retraining_queue", job_data)
            
            logger.info(f"Scheduled automatic retraining for model {model_name}: job_id={job_id}")
    
    # Storage methods
    
    async def _get_baseline_distribution(
        self,
        model_name: str
    ) -> Optional[Dict[str, Any]]:
        """Get baseline data distribution"""
        key = f"ml_baseline:distribution:{model_name}"
        data = await cache_service.get(key)
        return json.loads(data) if data else None
    
    async def _store_baseline_distribution(
        self,
        model_name: str,
        data: pd.DataFrame,
        features: List[str]
    ):
        """Store baseline data distribution"""
        baseline = {}
        for feature in features:
            if feature in data.columns:
                values = data[feature].values
                baseline[feature] = {
                    "values": values.tolist()[:1000],  # Store sample
                    "mean": float(np.mean(values)),
                    "std": float(np.std(values)),
                    "min": float(np.min(values)),
                    "max": float(np.max(values))
                }
        
        key = f"ml_baseline:distribution:{model_name}"
        await cache_service.set(key, baseline, ttl=None)
    
    async def _get_baseline_predictions(
        self,
        model_name: str
    ) -> Optional[List[float]]:
        """Get baseline predictions"""
        key = f"ml_baseline:predictions:{model_name}"
        data = await cache_service.get(key)
        return json.loads(data) if data else None
    
    async def _store_baseline_predictions(
        self,
        model_name: str,
        predictions: np.ndarray
    ):
        """Store baseline predictions"""
        key = f"ml_baseline:predictions:{model_name}"
        # Store sample of predictions
        sample = predictions[:1000].tolist()
        await cache_service.set(key, sample, ttl=None)
    
    async def _get_baseline_performance(
        self,
        model_name: str
    ) -> Optional[Dict[str, float]]:
        """Get baseline performance metrics"""
        key = f"ml_baseline:performance:{model_name}"
        data = await cache_service.get(key)
        return json.loads(data) if data else None
    
    async def _store_baseline_performance(
        self,
        model_name: str,
        metrics: Dict[str, float]
    ):
        """Store baseline performance metrics"""
        key = f"ml_baseline:performance:{model_name}"
        await cache_service.set(key, metrics, ttl=None)
    
    async def _get_baseline_correlations(
        self,
        model_name: str
    ) -> Optional[Dict[str, float]]:
        """Get baseline feature-outcome correlations"""
        key = f"ml_baseline:correlations:{model_name}"
        data = await cache_service.get(key)
        return json.loads(data) if data else None
    
    async def _store_baseline_correlations(
        self,
        model_name: str,
        correlations: Dict[str, float]
    ):
        """Store baseline correlations"""
        key = f"ml_baseline:correlations:{model_name}"
        await cache_service.set(key, correlations, ttl=None)
    
    async def _store_drift_event(
        self,
        model_name: str,
        drift_results: Dict[str, Any]
    ):
        """Store drift detection event"""
        event_id = str(uuid.uuid4())
        event_data = {
            "id": event_id,
            "model_name": model_name,
            "drift_results": drift_results,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Store in time series
        await cache_service.zadd(
            f"ml_drift:timeline:{model_name}",
            {json.dumps(event_data): datetime.utcnow().timestamp()}
        )
        
        # Store individual event
        await cache_service.set(
            f"ml_drift:event:{event_id}",
            event_data,
            ttl=86400 * 90  # 90 days
        )
    
    async def get_drift_history(
        self,
        model_name: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        severity_filter: Optional[DriftSeverity] = None
    ) -> List[Dict[str, Any]]:
        """Get drift detection history"""
        
        if not end_date:
            end_date = datetime.utcnow()
        if not start_date:
            start_date = end_date - timedelta(days=30)
        
        history = []
        
        # Get models to check
        models_to_check = [model_name] if model_name else list(self.monitored_models.keys())
        
        for model in models_to_check:
            # Get events from timeline
            events = await cache_service.zrangebyscore(
                f"ml_drift:timeline:{model}",
                start_date.timestamp(),
                end_date.timestamp()
            )
            
            for event_json in events:
                event = json.loads(event_json)
                
                # Apply severity filter
                if severity_filter and event["drift_results"]["severity"] != severity_filter.value:
                    continue
                
                history.append(event)
        
        # Sort by timestamp
        history.sort(key=lambda x: x["timestamp"], reverse=True)
        
        return history
    
    async def get_model_health_status(
        self,
        model_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get health status of monitored models"""
        
        health_status = {}
        
        models_to_check = [model_name] if model_name else list(self.monitored_models.keys())
        
        for model in models_to_check:
            # Get latest drift event
            latest_events = await cache_service.zrevrange(
                f"ml_drift:timeline:{model}",
                0, 0  # Get only the latest
            )
            
            if latest_events:
                latest_event = json.loads(latest_events[0])
                drift_detected = latest_event["drift_results"]["drift_detected"]
                severity = latest_event["drift_results"]["severity"]
            else:
                drift_detected = False
                severity = DriftSeverity.MINIMAL.value
            
            # Get performance metrics
            performance = await self._get_baseline_performance(model)
            
            health_status[model] = {
                "status": "unhealthy" if drift_detected and severity in ["high", "critical"] else "healthy",
                "last_checked": self.monitored_models[model]["last_checked"].isoformat() if self.monitored_models[model]["last_checked"] else None,
                "drift_detected": drift_detected,
                "drift_severity": severity,
                "performance_metrics": performance,
                "update_frequency": self.monitored_models[model]["update_frequency"]
            }
        
        return health_status
    
    async def update_drift_thresholds(
        self,
        thresholds: Dict[str, float]
    ) -> Dict[str, Any]:
        """Update drift detection thresholds"""
        
        old_thresholds = self.drift_thresholds.copy()
        
        # Validate thresholds
        valid_metrics = ["psi", "kl_divergence", "js_divergence", "wasserstein", "performance_drop"]
        
        for metric, value in thresholds.items():
            if metric in valid_metrics and 0 < value < 1:
                self.drift_thresholds[metric] = value
        
        # Store updated thresholds
        await cache_service.set(
            "ml_drift:thresholds",
            self.drift_thresholds,
            ttl=None
        )
        
        return {
            "status": "updated",
            "old_thresholds": old_thresholds,
            "new_thresholds": self.drift_thresholds
        }


# Global instance
ml_drift_detection_service = MLDriftDetectionService()