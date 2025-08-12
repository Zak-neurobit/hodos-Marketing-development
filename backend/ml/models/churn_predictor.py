"""
Churn Prediction Model
Gradient Boosting model for predicting customer churn
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional, Union, Tuple
import xgboost as xgb
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import roc_auc_score, precision_recall_curve, classification_report
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import cross_val_score
import shap
from loguru import logger
from datetime import datetime

from .base_model import BaseModel
from ..config import ml_config, MODEL_ARCHITECTURES


class ChurnPredictor(BaseModel):
    """Customer churn prediction using gradient boosting."""
    
    def __init__(self):
        super().__init__(
            model_name="churn_predictor",
            model_version=ml_config.CHURN_MODEL_VERSION,
            model_type="gradient_boosting"
        )
        self.scaler = None
        self.feature_names = None
        self.explainer = None
    
    def build_model(self, input_dim: int, **kwargs) -> None:
        """Build churn prediction model."""
        config = MODEL_ARCHITECTURES["churn_predictor"]
        
        # Use XGBoost for better performance
        self.model = xgb.XGBClassifier(
            n_estimators=config["n_estimators"],
            max_depth=config["max_depth"],
            learning_rate=config["learning_rate"],
            subsample=config["subsample"],
            colsample_bytree=0.8,
            min_child_weight=1,
            gamma=0,
            reg_alpha=0,
            reg_lambda=1,
            objective='binary:logistic',
            eval_metric='auc',
            use_label_encoder=False,
            random_state=42
        )
        
        # Also create ensemble with RandomForest
        self.rf_model = RandomForestClassifier(
            n_estimators=300,
            max_depth=config["max_depth"],
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42
        )
    
    def engineer_features(
        self,
        df: pd.DataFrame,
        is_training: bool = True
    ) -> pd.DataFrame:
        """Engineer features for churn prediction."""
        # Recency features
        if 'last_purchase_date' in df.columns:
            df['days_since_last_purchase'] = (
                datetime.now() - pd.to_datetime(df['last_purchase_date'])
            ).dt.days
        
        # Frequency features
        if 'purchase_count' in df.columns and 'account_age_days' in df.columns:
            df['purchase_frequency'] = df['purchase_count'] / (df['account_age_days'] + 1)
        
        # Monetary features
        if 'total_spend' in df.columns and 'purchase_count' in df.columns:
            df['avg_order_value'] = df['total_spend'] / (df['purchase_count'] + 1)
        
        # Engagement features
        engagement_cols = ['email_opens', 'email_clicks', 'app_sessions', 'support_tickets']
        for col in engagement_cols:
            if col in df.columns:
                df[f'{col}_per_month'] = df[col] / (df.get('account_age_days', 30) / 30)
        
        # Trend features
        if 'monthly_spend_trend' in df.columns:
            df['spend_declining'] = (df['monthly_spend_trend'] < -0.1).astype(int)
        
        # Customer segment features
        if 'customer_segment' in df.columns:
            segment_dummies = pd.get_dummies(df['customer_segment'], prefix='segment')
            df = pd.concat([df, segment_dummies], axis=1)
        
        # Product diversity
        if 'unique_products_purchased' in df.columns and 'purchase_count' in df.columns:
            df['product_diversity'] = df['unique_products_purchased'] / (df['purchase_count'] + 1)
        
        # Support interaction features
        if 'support_tickets' in df.columns:
            df['has_support_issues'] = (df['support_tickets'] > 0).astype(int)
            df['high_support_usage'] = (df['support_tickets'] > 5).astype(int)
        
        # Satisfaction indicators
        if 'nps_score' in df.columns:
            df['is_promoter'] = (df['nps_score'] >= 9).astype(int)
            df['is_detractor'] = (df['nps_score'] <= 6).astype(int)
        
        # Drop non-numeric columns for modeling
        drop_cols = ['customer_id', 'last_purchase_date', 'signup_date', 'customer_segment']
        df = df.drop(columns=[col for col in drop_cols if col in df.columns])
        
        # Store feature names
        if is_training:
            self.feature_names = df.columns.tolist()
        
        return df
    
    def train(
        self,
        X_train: Union[pd.DataFrame, np.ndarray],
        y_train: Union[pd.Series, np.ndarray],
        X_val: Optional[Union[pd.DataFrame, np.ndarray]] = None,
        y_val: Optional[Union[pd.Series, np.ndarray]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Train churn prediction model."""
        # Engineer features if DataFrame
        if isinstance(X_train, pd.DataFrame):
            X_train = self.engineer_features(X_train, is_training=True)
        
        if X_val is not None and isinstance(X_val, pd.DataFrame):
            X_val = self.engineer_features(X_val, is_training=False)
        
        # Scale features
        if self.scaler is None:
            self.scaler = StandardScaler()
            X_train_scaled = self.scaler.fit_transform(X_train)
        else:
            X_train_scaled = self.scaler.transform(X_train)
        
        if X_val is not None:
            X_val_scaled = self.scaler.transform(X_val)
        
        # Convert to proper format
        if isinstance(y_train, pd.Series):
            y_train = y_train.values
        if y_val is not None and isinstance(y_val, pd.Series):
            y_val = y_val.values
        
        # Train XGBoost model
        eval_set = [(X_train_scaled, y_train)]
        if X_val is not None:
            eval_set.append((X_val_scaled, y_val))
        
        self.model.fit(
            X_train_scaled, y_train,
            eval_set=eval_set,
            early_stopping_rounds=20,
            verbose=False
        )
        
        # Train Random Forest for ensemble
        self.rf_model.fit(X_train_scaled, y_train)
        
        # Calculate feature importance
        self._calculate_feature_importance()
        
        # Cross-validation scores
        cv_scores = cross_val_score(
            self.model, X_train_scaled, y_train,
            cv=5, scoring='roc_auc'
        )
        
        # Validation metrics
        val_metrics = {}
        if X_val is not None:
            # XGBoost predictions
            xgb_pred_proba = self.model.predict_proba(X_val_scaled)[:, 1]
            rf_pred_proba = self.rf_model.predict_proba(X_val_scaled)[:, 1]
            
            # Ensemble predictions (weighted average)
            ensemble_pred_proba = 0.7 * xgb_pred_proba + 0.3 * rf_pred_proba
            
            val_metrics = {
                "val_auc_xgboost": roc_auc_score(y_val, xgb_pred_proba),
                "val_auc_rf": roc_auc_score(y_val, rf_pred_proba),
                "val_auc_ensemble": roc_auc_score(y_val, ensemble_pred_proba)
            }
        
        # Create SHAP explainer for interpretability
        self.explainer = shap.TreeExplainer(self.model)
        
        self.is_trained = True
        self.training_metadata = {
            "n_samples": len(y_train),
            "n_features": X_train_scaled.shape[1],
            "cv_auc_mean": cv_scores.mean(),
            "cv_auc_std": cv_scores.std(),
            "best_iteration": self.model.best_iteration if hasattr(self.model, 'best_iteration') else None,
            **val_metrics
        }
        
        return {
            "cv_scores": cv_scores.tolist(),
            "feature_importance": self.get_feature_importance(),
            **val_metrics
        }
    
    def predict(
        self,
        X: Union[pd.DataFrame, np.ndarray],
        return_proba: bool = True,
        use_ensemble: bool = True,
        return_shap_values: bool = False
    ) -> Union[np.ndarray, Tuple[np.ndarray, np.ndarray]]:
        """Make churn predictions."""
        # Engineer features if DataFrame
        if isinstance(X, pd.DataFrame):
            X = self.engineer_features(X, is_training=False)
        
        # Scale features
        X_scaled = self.scaler.transform(X)
        
        if use_ensemble:
            # Ensemble predictions
            xgb_proba = self.model.predict_proba(X_scaled)[:, 1]
            rf_proba = self.rf_model.predict_proba(X_scaled)[:, 1]
            proba = 0.7 * xgb_proba + 0.3 * rf_proba
        else:
            # XGBoost only
            proba = self.model.predict_proba(X_scaled)[:, 1]
        
        if return_shap_values:
            shap_values = self.explainer.shap_values(X_scaled)
            return proba, shap_values
        
        if return_proba:
            return proba
        else:
            return (proba >= ml_config.CHURN_THRESHOLD).astype(int)
    
    def evaluate(
        self,
        X_test: Union[pd.DataFrame, np.ndarray],
        y_test: Union[pd.Series, np.ndarray],
        **kwargs
    ) -> Dict[str, float]:
        """Evaluate churn model performance."""
        # Get predictions
        y_proba = self.predict(X_test, return_proba=True)
        y_pred = (y_proba >= ml_config.CHURN_THRESHOLD).astype(int)
        
        if isinstance(y_test, pd.Series):
            y_test = y_test.values
        
        # Calculate metrics
        metrics = {
            "auc": roc_auc_score(y_test, y_proba),
            "accuracy": np.mean(y_pred == y_test),
            "churn_rate_predicted": np.mean(y_pred),
            "churn_rate_actual": np.mean(y_test)
        }
        
        # Precision-recall for different thresholds
        precision, recall, thresholds = precision_recall_curve(y_test, y_proba)
        
        # Find threshold for 80% recall
        recall_80_idx = np.argmax(recall <= 0.8)
        metrics["precision_at_80_recall"] = precision[recall_80_idx]
        metrics["threshold_at_80_recall"] = thresholds[recall_80_idx] if recall_80_idx < len(thresholds) else 0.5
        
        # Business metrics
        # Assuming average customer value for business impact
        avg_customer_value = kwargs.get('avg_customer_value', 500)
        retention_cost = kwargs.get('retention_cost', 50)
        
        # Calculate potential savings from preventing churn
        true_positives = np.sum((y_pred == 1) & (y_test == 1))
        false_positives = np.sum((y_pred == 1) & (y_test == 0))
        
        saved_revenue = true_positives * avg_customer_value
        wasted_cost = false_positives * retention_cost
        net_impact = saved_revenue - wasted_cost
        
        metrics["saved_revenue"] = saved_revenue
        metrics["retention_cost"] = wasted_cost
        metrics["net_impact"] = net_impact
        metrics["roi"] = (net_impact / (wasted_cost + 1)) * 100  # ROI percentage
        
        return metrics
    
    def _calculate_feature_importance(self) -> None:
        """Calculate and store feature importance."""
        # XGBoost importance
        xgb_importance = self.model.feature_importances_
        
        # Random Forest importance
        rf_importance = self.rf_model.feature_importances_
        
        # Combined importance (weighted average)
        combined_importance = 0.7 * xgb_importance + 0.3 * rf_importance
        
        # Create importance dictionary
        if self.feature_names:
            self.feature_importance = {
                self.feature_names[i]: float(combined_importance[i])
                for i in range(len(self.feature_names))
            }
        else:
            self.feature_importance = {
                f"feature_{i}": float(combined_importance[i])
                for i in range(len(combined_importance))
            }
        
        # Sort by importance
        self.feature_importance = dict(
            sorted(self.feature_importance.items(), key=lambda x: x[1], reverse=True)
        )
    
    def get_churn_risk_segments(
        self,
        X: pd.DataFrame,
        n_segments: int = 5
    ) -> pd.DataFrame:
        """Segment customers by churn risk."""
        # Get churn probabilities
        churn_proba = self.predict(X, return_proba=True)
        
        # Create risk segments
        risk_bins = np.linspace(0, 1, n_segments + 1)
        risk_labels = ['Very Low', 'Low', 'Medium', 'High', 'Very High'][:n_segments]
        
        X_copy = X.copy()
        X_copy['churn_probability'] = churn_proba
        X_copy['risk_segment'] = pd.cut(
            churn_proba,
            bins=risk_bins,
            labels=risk_labels,
            include_lowest=True
        )
        
        # Calculate segment statistics
        segment_stats = X_copy.groupby('risk_segment').agg({
            'churn_probability': ['mean', 'count'],
            'total_spend': 'mean' if 'total_spend' in X_copy.columns else lambda x: 0,
            'purchase_count': 'mean' if 'purchase_count' in X_copy.columns else lambda x: 0
        })
        
        return X_copy, segment_stats
    
    def get_retention_recommendations(
        self,
        customer_data: pd.DataFrame,
        top_n: int = 5
    ) -> List[Dict[str, Any]]:
        """Get personalized retention recommendations for customers."""
        # Get predictions and SHAP values
        churn_proba, shap_values = self.predict(
            customer_data,
            return_proba=True,
            return_shap_values=True
        )
        
        recommendations = []
        
        for idx in range(len(customer_data)):
            if churn_proba[idx] >= ml_config.CHURN_THRESHOLD:
                # Get top factors contributing to churn
                customer_shap = shap_values[idx]
                feature_impact = list(zip(self.feature_names, customer_shap))
                feature_impact.sort(key=lambda x: x[1], reverse=True)
                
                # Generate recommendations based on top risk factors
                risk_factors = []
                actions = []
                
                for feature, impact in feature_impact[:top_n]:
                    if impact > 0:  # Contributing to churn
                        risk_factors.append(feature)
                        
                        # Map features to actionable recommendations
                        if 'days_since_last_purchase' in feature:
                            actions.append("Send targeted re-engagement campaign")
                        elif 'support_tickets' in feature:
                            actions.append("Proactive customer support outreach")
                        elif 'spend_declining' in feature:
                            actions.append("Offer personalized discount or incentive")
                        elif 'product_diversity' in feature:
                            actions.append("Recommend complementary products")
                        elif 'engagement' in feature:
                            actions.append("Improve content relevance and timing")
                
                recommendations.append({
                    'customer_idx': idx,
                    'churn_probability': float(churn_proba[idx]),
                    'risk_factors': risk_factors[:top_n],
                    'recommended_actions': list(set(actions)),  # Remove duplicates
                    'estimated_impact': float(np.sum([impact for _, impact in feature_impact[:top_n] if impact > 0]))
                })
        
        return recommendations