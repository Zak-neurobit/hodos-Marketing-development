"""
Model Training Service
Orchestrates training of all ML models with MLflow tracking
"""

import asyncio
from typing import Dict, Any, List, Optional, Union
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
import mlflow
import mlflow.pytorch
import mlflow.sklearn
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from loguru import logger

from ..database import Campaign, Customer, AdPerformance, EmailCampaign
from ..config import Settings
from .config import ml_config
from .feature_engineering import FeatureEngineer, AutoMLFeatureEngineer
from .models.conversion_predictor import ConversionPredictor
from .models.ctr_predictor import CTRPredictor
from .models.ltv_predictor import LTVPredictor
from .models.churn_predictor import ChurnPredictor
from .models.budget_optimizer import BudgetOptimizer


class ModelTrainingService:
    """Service for training and managing ML models."""
    
    def __init__(self, db: AsyncSession, settings: Settings):
        self.db = db
        self.settings = settings
        self.feature_engineer = FeatureEngineer(pipeline_type="advanced")
        self.auto_feature_engineer = AutoMLFeatureEngineer()
        self.models = {
            "conversion": ConversionPredictor(),
            "ctr": CTRPredictor(),
            "ltv": LTVPredictor(),
            "churn": ChurnPredictor(),
            "budget": BudgetOptimizer()
        }
        
        # MLflow setup
        mlflow.set_tracking_uri(ml_config.MLFLOW_TRACKING_URI)
        mlflow.set_experiment(ml_config.MLFLOW_EXPERIMENT_NAME)
    
    async def prepare_training_data(
        self,
        model_type: str,
        lookback_days: int = 90
    ) -> Dict[str, Any]:
        """Prepare training data for specific model type."""
        cutoff_date = datetime.now() - timedelta(days=lookback_days)
        
        if model_type == "conversion":
            return await self._prepare_conversion_data(cutoff_date)
        elif model_type == "ctr":
            return await self._prepare_ctr_data(cutoff_date)
        elif model_type == "ltv":
            return await self._prepare_ltv_data(cutoff_date)
        elif model_type == "churn":
            return await self._prepare_churn_data(cutoff_date)
        elif model_type == "budget":
            return await self._prepare_budget_data(cutoff_date)
        else:
            raise ValueError(f"Unknown model type: {model_type}")
    
    async def _prepare_conversion_data(self, cutoff_date: datetime) -> Dict[str, Any]:
        """Prepare data for conversion prediction model."""
        # Get customer interactions
        query = select(
            Customer.id.label('customer_id'),
            Customer.email,
            Customer.created_at,
            Customer.industry,
            Customer.company_size,
            Customer.total_spend,
            AdPerformance.impressions,
            AdPerformance.clicks,
            AdPerformance.conversions,
            AdPerformance.spend,
            Campaign.campaign_type,
            Campaign.channel
        ).join(
            Campaign, Campaign.customer_id == Customer.id
        ).join(
            AdPerformance, AdPerformance.campaign_id == Campaign.id
        ).where(
            AdPerformance.date >= cutoff_date
        )
        
        result = await self.db.execute(query)
        data = pd.DataFrame(result.fetchall())
        
        # Aggregate by customer
        customer_features = data.groupby('customer_id').agg({
            'impressions': 'sum',
            'clicks': 'sum',
            'conversions': 'sum',
            'spend': 'sum',
            'campaign_type': lambda x: x.mode()[0] if len(x) > 0 else 'unknown',
            'channel': lambda x: list(x.unique()),
            'industry': 'first',
            'company_size': 'first',
            'total_spend': 'first'
        }).reset_index()
        
        # Calculate derived features
        customer_features['ctr'] = customer_features['clicks'] / (customer_features['impressions'] + 1)
        customer_features['conversion_rate'] = customer_features['conversions'] / (customer_features['clicks'] + 1)
        customer_features['cpa'] = customer_features['spend'] / (customer_features['conversions'] + 1)
        customer_features['channel_count'] = customer_features['channel'].apply(len)
        
        # Create target variable (1 if customer converted)
        customer_features['converted'] = (customer_features['conversions'] > 0).astype(int)
        
        # Engineer features
        X = self.feature_engineer.fit_transform(
            customer_features.drop(columns=['converted', 'customer_id']),
            customer_features['converted'],
            task_type="classification"
        )
        
        y = customer_features['converted']
        
        return {
            "X": X,
            "y": y,
            "customer_ids": customer_features['customer_id'],
            "feature_names": X.columns.tolist()
        }
    
    async def _prepare_ctr_data(self, cutoff_date: datetime) -> Dict[str, Any]:
        """Prepare data for CTR prediction model."""
        # Get ad performance data
        query = select(
            AdPerformance.id,
            AdPerformance.impressions,
            AdPerformance.clicks,
            AdPerformance.platform,
            AdPerformance.ad_format,
            AdPerformance.date,
            Campaign.campaign_type,
            Campaign.channel,
            Campaign.target_audience,
            Customer.industry,
            Customer.company_size
        ).join(
            Campaign, Campaign.id == AdPerformance.campaign_id
        ).join(
            Customer, Customer.id == Campaign.customer_id
        ).where(
            and_(
                AdPerformance.date >= cutoff_date,
                AdPerformance.impressions > 0
            )
        )
        
        result = await self.db.execute(query)
        data = pd.DataFrame(result.fetchall())
        
        # Calculate CTR
        data['ctr'] = data['clicks'] / data['impressions']
        data['clicked'] = (data['clicks'] > 0).astype(int)
        
        # Extract temporal features
        data['hour'] = pd.to_datetime(data['date']).dt.hour
        data['dayofweek'] = pd.to_datetime(data['date']).dt.dayofweek
        data['is_weekend'] = data['dayofweek'].isin([5, 6]).astype(int)
        
        # Categorical features
        categorical_features = [
            'platform', 'ad_format', 'campaign_type',
            'channel', 'industry', 'company_size'
        ]
        
        # Numeric features
        numeric_features = ['hour', 'dayofweek', 'is_weekend']
        
        X_categorical = data[categorical_features]
        X_numeric = data[numeric_features]
        
        y = data['clicked']
        
        return {
            "X_categorical": X_categorical,
            "X_numeric": X_numeric,
            "y": y,
            "feature_names": categorical_features + numeric_features
        }
    
    async def _prepare_ltv_data(self, cutoff_date: datetime) -> Dict[str, Any]:
        """Prepare data for LTV prediction model."""
        # Get customer purchase history
        query = select(
            Customer.id.label('customer_id'),
            Customer.created_at,
            Customer.total_spend,
            Customer.industry,
            Customer.company_size,
            Campaign.id.label('campaign_id'),
            Campaign.created_at.label('campaign_date'),
            AdPerformance.spend,
            AdPerformance.revenue,
            AdPerformance.conversions,
            AdPerformance.date
        ).join(
            Campaign, Campaign.customer_id == Customer.id
        ).join(
            AdPerformance, AdPerformance.campaign_id == Campaign.id
        ).where(
            Customer.created_at >= cutoff_date
        ).order_by(
            Customer.id, AdPerformance.date
        )
        
        result = await self.db.execute(query)
        data = pd.DataFrame(result.fetchall())
        
        # Create purchase sequences
        purchase_sequences = []
        ltv_values = []
        static_features = []
        customer_ids = []
        
        for customer_id, customer_data in data.groupby('customer_id'):
            # Sort by date
            customer_data = customer_data.sort_values('date')
            
            # Create sequence of purchases
            sequence = customer_data[['spend', 'revenue', 'conversions']].values
            
            # Only use customers with enough history
            if len(sequence) >= 3:
                purchase_sequences.append(sequence)
                ltv_values.append(customer_data['revenue'].sum())
                
                # Static features
                static = [
                    len(customer_data['industry'].iloc[0]) if pd.notna(customer_data['industry'].iloc[0]) else 0,
                    {'small': 1, 'medium': 2, 'large': 3}.get(customer_data['company_size'].iloc[0], 0),
                    (datetime.now() - customer_data['created_at'].iloc[0]).days
                ]
                static_features.append(static)
                customer_ids.append(customer_id)
        
        return {
            "purchase_sequences": purchase_sequences,
            "ltv_values": np.array(ltv_values),
            "static_features": np.array(static_features) if static_features else None,
            "customer_ids": customer_ids
        }
    
    async def _prepare_churn_data(self, cutoff_date: datetime) -> Dict[str, Any]:
        """Prepare data for churn prediction model."""
        # Get customer activity data
        query = select(
            Customer.id.label('customer_id'),
            Customer.email,
            Customer.created_at,
            Customer.total_spend,
            Customer.industry,
            Customer.company_size,
            Customer.last_login
        ).where(
            Customer.created_at <= cutoff_date
        )
        
        result = await self.db.execute(query)
        customers = pd.DataFrame(result.fetchall())
        
        # Get campaign activity
        campaign_query = select(
            Campaign.customer_id,
            Campaign.created_at.label('campaign_date'),
            Campaign.status
        ).where(
            Campaign.created_at >= cutoff_date - timedelta(days=180)
        )
        
        campaign_result = await self.db.execute(campaign_query)
        campaigns = pd.DataFrame(campaign_result.fetchall())
        
        # Calculate churn (no activity in last 60 days)
        if not campaigns.empty:
            last_activity = campaigns.groupby('customer_id')['campaign_date'].max()
            customers['last_activity_date'] = customers['customer_id'].map(last_activity)
            customers['days_since_last_activity'] = (
                datetime.now() - pd.to_datetime(customers['last_activity_date'])
            ).dt.days
            customers['churned'] = (customers['days_since_last_activity'] > 60).astype(int)
        else:
            customers['churned'] = 1  # All churned if no campaigns
        
        # Add more features
        customers['account_age_days'] = (
            datetime.now() - pd.to_datetime(customers['created_at'])
        ).dt.days
        customers['days_since_last_login'] = (
            datetime.now() - pd.to_datetime(customers['last_login'])
        ).dt.days.fillna(999)
        
        # Campaign statistics
        if not campaigns.empty:
            campaign_stats = campaigns.groupby('customer_id').agg({
                'campaign_date': 'count',
                'status': lambda x: (x == 'active').sum()
            }).rename(columns={'campaign_date': 'total_campaigns', 'status': 'active_campaigns'})
            
            customers = customers.merge(campaign_stats, on='customer_id', how='left')
            customers[['total_campaigns', 'active_campaigns']] = customers[['total_campaigns', 'active_campaigns']].fillna(0)
        
        # Prepare features
        feature_cols = [
            'account_age_days', 'days_since_last_activity', 'days_since_last_login',
            'total_spend', 'total_campaigns', 'active_campaigns',
            'industry', 'company_size'
        ]
        
        X = customers[feature_cols].copy()
        y = customers['churned']
        
        return {
            "X": X,
            "y": y,
            "customer_ids": customers['customer_id'],
            "feature_names": feature_cols
        }
    
    async def _prepare_budget_data(self, cutoff_date: datetime) -> Dict[str, Any]:
        """Prepare data for budget optimization model."""
        # Get channel performance data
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
            AdPerformance.date >= cutoff_date
        ).order_by(
            Campaign.channel, AdPerformance.date
        )
        
        result = await self.db.execute(query)
        data = pd.DataFrame(result.fetchall())
        
        # Aggregate by channel and date
        channel_performance = data.groupby(['channel', 'date']).agg({
            'spend': 'sum',
            'revenue': 'sum',
            'impressions': 'sum',
            'clicks': 'sum',
            'conversions': 'sum'
        }).reset_index()
        
        # Calculate metrics
        channel_performance['roi'] = channel_performance['revenue'] / (channel_performance['spend'] + 1)
        channel_performance['ctr'] = channel_performance['clicks'] / (channel_performance['impressions'] + 1)
        channel_performance['conversion_rate'] = channel_performance['conversions'] / (channel_performance['clicks'] + 1)
        channel_performance['cpa'] = channel_performance['spend'] / (channel_performance['conversions'] + 1)
        channel_performance['avg_order_value'] = channel_performance['revenue'] / (channel_performance['conversions'] + 1)
        
        # Get unique channels
        channels = channel_performance['channel'].unique().tolist()
        
        # Calculate total budget
        total_budget = channel_performance['spend'].sum() / len(channel_performance['date'].unique())
        
        return {
            "channels": channels,
            "historical_data": channel_performance,
            "total_budget": total_budget
        }
    
    async def train_model(
        self,
        model_type: str,
        hyperparameters: Optional[Dict[str, Any]] = None,
        validation_split: float = 0.2
    ) -> Dict[str, Any]:
        """Train a specific model with MLflow tracking."""
        logger.info(f"Starting training for {model_type} model")
        
        # Prepare data
        data = await self.prepare_training_data(model_type)
        
        # Start MLflow run
        with mlflow.start_run(run_name=f"{model_type}_training_{datetime.now().strftime('%Y%m%d_%H%M%S')}"):
            # Log parameters
            mlflow.log_params({
                "model_type": model_type,
                "validation_split": validation_split,
                "lookback_days": 90,
                **(hyperparameters or {})
            })
            
            # Get model
            model = self.models[model_type]
            
            # Split data for validation
            if model_type in ["conversion", "ctr", "churn"]:
                # Classification models
                from sklearn.model_selection import train_test_split
                
                if model_type == "ctr":
                    # CTR has separate categorical and numeric features
                    X_cat_train, X_cat_val, X_num_train, X_num_val, y_train, y_val = train_test_split(
                        data["X_categorical"], data["X_numeric"], data["y"],
                        test_size=validation_split, random_state=42, stratify=data["y"]
                    )
                    
                    # Train model
                    results = model.train(
                        X_categorical=X_cat_train,
                        y_train=y_train,
                        X_numeric=X_num_train,
                        X_val_categorical=X_cat_val,
                        y_val=y_val,
                        X_val_numeric=X_num_val
                    )
                else:
                    # Regular classification
                    X_train, X_val, y_train, y_val = train_test_split(
                        data["X"], data["y"],
                        test_size=validation_split, random_state=42, stratify=data["y"]
                    )
                    
                    # Train model
                    results = model.train(X_train, y_train, X_val, y_val)
                
                # Log metrics
                mlflow.log_metrics({
                    "train_accuracy": results.get("train_accuracy", 0),
                    "val_accuracy": results.get("val_accuracy", 0),
                    "val_auc": results.get("best_val_auc", results.get("val_auc", 0)),
                    "val_precision": results.get("val_precision", 0),
                    "val_recall": results.get("val_recall", 0)
                })
                
            elif model_type == "ltv":
                # LTV model with sequences
                n_samples = len(data["purchase_sequences"])
                n_train = int(n_samples * (1 - validation_split))
                
                train_sequences = data["purchase_sequences"][:n_train]
                val_sequences = data["purchase_sequences"][n_train:]
                train_ltv = data["ltv_values"][:n_train]
                val_ltv = data["ltv_values"][n_train:]
                
                train_static = data["static_features"][:n_train] if data["static_features"] is not None else None
                val_static = data["static_features"][n_train:] if data["static_features"] is not None else None
                
                # Train model
                results = model.train(
                    purchase_sequences=train_sequences,
                    ltv_values=train_ltv,
                    static_features=train_static,
                    val_purchase_sequences=val_sequences,
                    val_ltv_values=val_ltv,
                    val_static_features=val_static
                )
                
                # Log metrics
                mlflow.log_metrics({
                    "train_loss": results["train_losses"][-1],
                    "val_loss": results["val_losses"][-1] if results["val_losses"] else 0,
                    "best_val_mae": results["best_val_mae"]
                })
                
            elif model_type == "budget":
                # Budget optimizer
                results = model.train(
                    channels=data["channels"],
                    historical_data=data["historical_data"],
                    total_budget=data["total_budget"],
                    n_episodes=hyperparameters.get("n_episodes", 1000)
                )
                
                # Log metrics
                mlflow.log_metrics({
                    "final_avg_reward": results["episode_rewards"][-1] if results["episode_rewards"] else 0,
                    "expected_roi": results["final_policy"]["expected_total_roi"],
                    "expected_revenue": results["final_policy"]["expected_total_revenue"]
                })
                
                # Log optimal allocation
                mlflow.log_dict(results["final_policy"]["allocations"], "optimal_allocation.json")
            
            # Save model
            model_path = model.save_model()
            mlflow.log_artifact(str(model_path))
            
            # Log model with MLflow
            if model_type in ["conversion", "ctr", "ltv"]:
                mlflow.pytorch.log_model(model.model, f"{model_type}_model")
            else:
                mlflow.sklearn.log_model(model.model, f"{model_type}_model")
            
            # Log feature importance if available
            if hasattr(model, 'feature_importance') and model.feature_importance:
                mlflow.log_dict(model.feature_importance, "feature_importance.json")
            
            logger.info(f"Completed training for {model_type} model")
            
            return {
                "model_type": model_type,
                "run_id": mlflow.active_run().info.run_id,
                "metrics": results,
                "model_path": str(model_path)
            }
    
    async def train_all_models(self) -> Dict[str, Any]:
        """Train all models in the pipeline."""
        results = {}
        
        for model_type in self.models.keys():
            try:
                result = await self.train_model(model_type)
                results[model_type] = result
            except Exception as e:
                logger.error(f"Failed to train {model_type} model: {str(e)}")
                results[model_type] = {"status": "failed", "error": str(e)}
        
        return results
    
    async def evaluate_models(self) -> Dict[str, Any]:
        """Evaluate all trained models on test data."""
        evaluation_results = {}
        
        for model_type, model in self.models.items():
            if not model.is_trained:
                continue
            
            try:
                # Prepare test data
                test_data = await self.prepare_training_data(model_type, lookback_days=30)
                
                # Evaluate based on model type
                if model_type == "ctr":
                    metrics = model.evaluate(
                        X_categorical=test_data["X_categorical"],
                        y_test=test_data["y"],
                        X_numeric=test_data["X_numeric"]
                    )
                elif model_type == "ltv":
                    metrics = model.evaluate(
                        purchase_sequences=test_data["purchase_sequences"],
                        ltv_values=test_data["ltv_values"],
                        static_features=test_data["static_features"]
                    )
                elif model_type == "budget":
                    # Budget optimizer evaluation is different
                    recent_data = test_data["historical_data"][
                        test_data["historical_data"]["date"] >= datetime.now() - timedelta(days=7)
                    ]
                    metrics = model.evaluate(
                        test_data=recent_data,
                        budget_history=test_data["historical_data"]
                    )
                else:
                    metrics = model.evaluate(
                        X_test=test_data["X"],
                        y_test=test_data["y"]
                    )
                
                evaluation_results[model_type] = {
                    "status": "success",
                    "metrics": metrics
                }
                
            except Exception as e:
                logger.error(f"Failed to evaluate {model_type} model: {str(e)}")
                evaluation_results[model_type] = {
                    "status": "failed",
                    "error": str(e)
                }
        
        return evaluation_results
    
    def get_model_status(self) -> Dict[str, Any]:
        """Get status of all models."""
        status = {}
        
        for model_type, model in self.models.items():
            status[model_type] = {
                "trained": model.is_trained,
                "version": model.model_version,
                "training_metadata": model.training_metadata if model.is_trained else {}
            }
        
        return status