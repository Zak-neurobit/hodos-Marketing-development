"""
Feature Engineering Pipeline
Comprehensive feature engineering for all ML models
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Union, Tuple, Any
from sklearn.preprocessing import StandardScaler, MinMaxScaler, RobustScaler
from sklearn.preprocessing import LabelEncoder, OneHotEncoder
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import PCA
from sklearn.feature_selection import SelectKBest, mutual_info_classif, f_regression
import featuretools as ft
from datetime import datetime, timedelta
from loguru import logger

from .config import ml_config, FEATURE_PIPELINES


class FeatureEngineer:
    """Main feature engineering pipeline."""
    
    def __init__(self, pipeline_type: str = "advanced"):
        self.pipeline_config = FEATURE_PIPELINES.get(pipeline_type, FEATURE_PIPELINES["standard"])
        self.scalers = {}
        self.encoders = {}
        self.vectorizers = {}
        self.feature_names = []
        self.fitted = False
    
    def fit_transform(
        self,
        df: pd.DataFrame,
        target: Optional[Union[pd.Series, np.ndarray]] = None,
        task_type: str = "classification"
    ) -> pd.DataFrame:
        """Fit and transform features."""
        # Create basic features
        df = self._create_basic_features(df)
        
        # Create temporal features
        df = self._create_temporal_features(df)
        
        # Create behavioral features
        df = self._create_behavioral_features(df)
        
        # Create interaction features
        if self.pipeline_config.get("interaction_features", False):
            df = self._create_interaction_features(df)
        
        # Handle numeric features
        numeric_features = self._get_numeric_features(df)
        df = self._transform_numeric_features(df, numeric_features, fit=True)
        
        # Handle categorical features
        categorical_features = self._get_categorical_features(df)
        df = self._transform_categorical_features(df, categorical_features, fit=True)
        
        # Handle text features if present
        text_features = self._get_text_features(df)
        if text_features:
            df = self._transform_text_features(df, text_features, fit=True)
        
        # Feature selection
        if target is not None:
            df = self._select_features(df, target, task_type)
        
        self.fitted = True
        self.feature_names = df.columns.tolist()
        
        return df
    
    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Transform features using fitted pipeline."""
        if not self.fitted:
            raise ValueError("FeatureEngineer must be fitted before transform")
        
        # Apply same transformations
        df = self._create_basic_features(df)
        df = self._create_temporal_features(df)
        df = self._create_behavioral_features(df)
        
        if self.pipeline_config.get("interaction_features", False):
            df = self._create_interaction_features(df)
        
        # Transform using fitted scalers/encoders
        numeric_features = self._get_numeric_features(df)
        df = self._transform_numeric_features(df, numeric_features, fit=False)
        
        categorical_features = self._get_categorical_features(df)
        df = self._transform_categorical_features(df, categorical_features, fit=False)
        
        text_features = self._get_text_features(df)
        if text_features:
            df = self._transform_text_features(df, text_features, fit=False)
        
        # Ensure same features as training
        missing_cols = set(self.feature_names) - set(df.columns)
        for col in missing_cols:
            df[col] = 0
        
        df = df[self.feature_names]
        
        return df
    
    def _create_basic_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create basic engineered features."""
        # Customer lifetime features
        if 'first_purchase_date' in df.columns and 'last_purchase_date' in df.columns:
            df['customer_lifetime_days'] = (
                pd.to_datetime(df['last_purchase_date']) -
                pd.to_datetime(df['first_purchase_date'])
            ).dt.days
        
        # Purchase patterns
        if 'total_purchases' in df.columns and 'total_spend' in df.columns:
            df['avg_order_value'] = df['total_spend'] / (df['total_purchases'] + 1)
            df['purchase_frequency'] = df['total_purchases'] / (df.get('customer_lifetime_days', 365) + 1)
        
        # Engagement metrics
        engagement_cols = ['email_opens', 'email_clicks', 'website_visits', 'app_sessions']
        available_engagement = [col for col in engagement_cols if col in df.columns]
        if available_engagement:
            df['total_engagement'] = df[available_engagement].sum(axis=1)
            df['engagement_rate'] = df['total_engagement'] / (len(available_engagement) * 30)  # Per month
        
        # Channel diversity
        channel_cols = [col for col in df.columns if 'channel_' in col and '_spend' in col]
        if channel_cols:
            df['channels_used'] = (df[channel_cols] > 0).sum(axis=1)
            df['channel_concentration'] = df[channel_cols].max(axis=1) / (df[channel_cols].sum(axis=1) + 1)
        
        # Recency features
        if 'last_activity_date' in df.columns:
            df['days_since_last_activity'] = (
                datetime.now() - pd.to_datetime(df['last_activity_date'])
            ).dt.days
            df['is_recently_active'] = (df['days_since_last_activity'] <= 30).astype(int)
        
        # Monetary segments
        if 'total_spend' in df.columns:
            df['spend_percentile'] = pd.qcut(df['total_spend'], q=10, labels=False, duplicates='drop')
            df['is_high_value'] = (df['spend_percentile'] >= 8).astype(int)
        
        # Seasonality indicators
        if 'last_purchase_date' in df.columns:
            last_purchase = pd.to_datetime(df['last_purchase_date'])
            df['last_purchase_month'] = last_purchase.dt.month
            df['last_purchase_quarter'] = last_purchase.dt.quarter
            df['last_purchase_dayofweek'] = last_purchase.dt.dayofweek
        
        return df
    
    def _create_temporal_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create time-based features."""
        temporal_config = self.pipeline_config.get("temporal_features", [])
        
        # Date columns to process
        date_cols = df.select_dtypes(include=['datetime64']).columns
        
        for col in date_cols:
            if any(feat in temporal_config for feat in ["hour", "day_of_week", "month"]):
                # Extract components
                if "hour" in temporal_config:
                    df[f'{col}_hour'] = pd.to_datetime(df[col]).dt.hour
                    df[f'{col}_is_business_hours'] = df[f'{col}_hour'].between(9, 17).astype(int)
                
                if "day_of_week" in temporal_config:
                    df[f'{col}_dayofweek'] = pd.to_datetime(df[col]).dt.dayofweek
                    df[f'{col}_is_weekend'] = df[f'{col}_dayofweek'].isin([5, 6]).astype(int)
                
                if "month" in temporal_config:
                    df[f'{col}_month'] = pd.to_datetime(df[col]).dt.month
                    df[f'{col}_quarter'] = pd.to_datetime(df[col]).dt.quarter
                
                if "season" in temporal_config:
                    # Northern hemisphere seasons
                    month = pd.to_datetime(df[col]).dt.month
                    df[f'{col}_season'] = pd.cut(
                        month,
                        bins=[0, 3, 6, 9, 12],
                        labels=['winter', 'spring', 'summer', 'fall']
                    )
        
        # Time-based aggregations
        if 'purchase_timestamps' in df.columns:
            # Calculate purchase intervals
            df['avg_days_between_purchases'] = df['purchase_timestamps'].apply(
                lambda x: self._calculate_avg_interval(x) if isinstance(x, list) else None
            )
            
            # Purchase velocity
            df['recent_purchase_velocity'] = df['purchase_timestamps'].apply(
                lambda x: self._calculate_recent_velocity(x) if isinstance(x, list) else 0
            )
        
        return df
    
    def _create_behavioral_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create behavioral and engagement features."""
        # Click patterns
        if 'click_history' in df.columns:
            df['total_clicks'] = df['click_history'].apply(len)
            df['unique_items_clicked'] = df['click_history'].apply(
                lambda x: len(set(x)) if isinstance(x, list) else 0
            )
            df['click_diversity'] = df['unique_items_clicked'] / (df['total_clicks'] + 1)
        
        # Session features
        if 'session_durations' in df.columns:
            df['avg_session_duration'] = df['session_durations'].apply(
                lambda x: np.mean(x) if isinstance(x, list) and len(x) > 0 else 0
            )
            df['max_session_duration'] = df['session_durations'].apply(
                lambda x: np.max(x) if isinstance(x, list) and len(x) > 0 else 0
            )
            df['session_count'] = df['session_durations'].apply(len)
        
        # Email engagement
        if 'email_opens' in df.columns and 'email_sends' in df.columns:
            df['email_open_rate'] = df['email_opens'] / (df['email_sends'] + 1)
            df['email_engagement_score'] = (
                df.get('email_opens', 0) * 1 +
                df.get('email_clicks', 0) * 2 +
                df.get('email_conversions', 0) * 5
            ) / (df.get('email_sends', 1))
        
        # Product preferences
        if 'product_categories_purchased' in df.columns:
            df['category_diversity'] = df['product_categories_purchased'].apply(
                lambda x: len(set(x)) if isinstance(x, list) else 0
            )
            df['has_premium_purchases'] = df['product_categories_purchased'].apply(
                lambda x: 'premium' in x if isinstance(x, list) else False
            ).astype(int)
        
        # Cart behavior
        if 'cart_abandonment_count' in df.columns and 'total_purchases' in df.columns:
            df['cart_abandonment_rate'] = (
                df['cart_abandonment_count'] /
                (df['cart_abandonment_count'] + df['total_purchases'] + 1)
            )
        
        return df
    
    def _create_interaction_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create interaction features between variables."""
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        # Key interactions
        interactions = [
            ('total_spend', 'purchase_frequency'),
            ('email_open_rate', 'purchase_frequency'),
            ('days_since_last_activity', 'total_spend'),
            ('avg_order_value', 'channels_used'),
            ('engagement_rate', 'spend_percentile')
        ]
        
        for col1, col2 in interactions:
            if col1 in numeric_cols and col2 in numeric_cols:
                df[f'{col1}_x_{col2}'] = df[col1] * df[col2]
                df[f'{col1}_div_{col2}'] = df[col1] / (df[col2] + 1)
        
        # Polynomial features for key metrics
        key_metrics = ['total_spend', 'purchase_frequency', 'engagement_rate']
        for metric in key_metrics:
            if metric in numeric_cols:
                df[f'{metric}_squared'] = df[metric] ** 2
                df[f'{metric}_sqrt'] = np.sqrt(np.abs(df[metric]))
                df[f'{metric}_log'] = np.log1p(np.abs(df[metric]))
        
        return df
    
    def _transform_numeric_features(
        self,
        df: pd.DataFrame,
        numeric_features: List[str],
        fit: bool = True
    ) -> pd.DataFrame:
        """Transform numeric features."""
        if not numeric_features:
            return df
        
        scaler_type = self.pipeline_config.get("numeric_scaler", "standardize")
        
        if scaler_type == "standardize":
            scaler = StandardScaler()
        elif scaler_type == "minmax":
            scaler = MinMaxScaler()
        elif scaler_type == "robust":
            scaler = RobustScaler()
        else:
            scaler = StandardScaler()
        
        if fit:
            df[numeric_features] = scaler.fit_transform(df[numeric_features])
            self.scalers['numeric'] = scaler
        else:
            df[numeric_features] = self.scalers['numeric'].transform(df[numeric_features])
        
        # Handle missing values
        missing_strategy = self.pipeline_config.get("missing_strategy", "mean")
        if missing_strategy == "mean":
            df[numeric_features] = df[numeric_features].fillna(df[numeric_features].mean())
        elif missing_strategy == "median":
            df[numeric_features] = df[numeric_features].fillna(df[numeric_features].median())
        elif missing_strategy == "zero":
            df[numeric_features] = df[numeric_features].fillna(0)
        
        return df
    
    def _transform_categorical_features(
        self,
        df: pd.DataFrame,
        categorical_features: List[str],
        fit: bool = True
    ) -> pd.DataFrame:
        """Transform categorical features."""
        if not categorical_features:
            return df
        
        encoder_type = self.pipeline_config.get("categorical_encoder", "one_hot")
        
        for col in categorical_features:
            if encoder_type == "one_hot":
                if fit:
                    # Create dummy variables
                    dummies = pd.get_dummies(df[col], prefix=col)
                    self.encoders[col] = dummies.columns.tolist()
                    df = pd.concat([df, dummies], axis=1)
                else:
                    # Use same encoding
                    dummies = pd.get_dummies(df[col], prefix=col)
                    # Ensure all expected columns exist
                    for expected_col in self.encoders.get(col, []):
                        if expected_col not in dummies.columns:
                            dummies[expected_col] = 0
                    df = pd.concat([df, dummies[self.encoders[col]]], axis=1)
                
                df = df.drop(columns=[col])
            
            elif encoder_type == "label":
                if fit:
                    le = LabelEncoder()
                    df[col] = le.fit_transform(df[col].fillna('missing'))
                    self.encoders[col] = le
                else:
                    df[col] = self.encoders[col].transform(df[col].fillna('missing'))
        
        return df
    
    def _transform_text_features(
        self,
        df: pd.DataFrame,
        text_features: List[str],
        fit: bool = True
    ) -> pd.DataFrame:
        """Transform text features."""
        text_config = self.pipeline_config.get("text_features", ["tfidf"])
        
        for col in text_features:
            if "tfidf" in text_config:
                if fit:
                    vectorizer = TfidfVectorizer(max_features=100, stop_words='english')
                    tfidf_features = vectorizer.fit_transform(df[col].fillna(''))
                    self.vectorizers[col] = vectorizer
                else:
                    tfidf_features = self.vectorizers[col].transform(df[col].fillna(''))
                
                # Convert to DataFrame
                feature_names = [f'{col}_tfidf_{i}' for i in range(tfidf_features.shape[1])]
                tfidf_df = pd.DataFrame(
                    tfidf_features.toarray(),
                    columns=feature_names,
                    index=df.index
                )
                df = pd.concat([df, tfidf_df], axis=1)
                df = df.drop(columns=[col])
        
        return df
    
    def _select_features(
        self,
        df: pd.DataFrame,
        target: Union[pd.Series, np.ndarray],
        task_type: str
    ) -> pd.DataFrame:
        """Select most important features."""
        # Remove any remaining non-numeric columns
        numeric_df = df.select_dtypes(include=[np.number])
        
        # Select scoring function
        if task_type == "classification":
            score_func = mutual_info_classif
        else:
            score_func = f_regression
        
        # Select top features
        k = min(len(numeric_df.columns), 100)  # Top 100 features
        selector = SelectKBest(score_func=score_func, k=k)
        
        # Fit and transform
        selected_features = selector.fit_transform(numeric_df, target)
        selected_indices = selector.get_support(indices=True)
        selected_columns = numeric_df.columns[selected_indices].tolist()
        
        return numeric_df[selected_columns]
    
    def _get_numeric_features(self, df: pd.DataFrame) -> List[str]:
        """Get numeric feature columns."""
        return df.select_dtypes(include=[np.number]).columns.tolist()
    
    def _get_categorical_features(self, df: pd.DataFrame) -> List[str]:
        """Get categorical feature columns."""
        return df.select_dtypes(include=['object', 'category']).columns.tolist()
    
    def _get_text_features(self, df: pd.DataFrame) -> List[str]:
        """Identify text features based on content."""
        text_features = []
        for col in df.select_dtypes(include=['object']).columns:
            # Check if column contains longer text
            avg_length = df[col].fillna('').str.len().mean()
            if avg_length > 50:  # Likely text content
                text_features.append(col)
        return text_features
    
    def _calculate_avg_interval(self, timestamps: List) -> float:
        """Calculate average interval between timestamps."""
        if not isinstance(timestamps, list) or len(timestamps) < 2:
            return None
        
        sorted_times = sorted(timestamps)
        intervals = []
        for i in range(1, len(sorted_times)):
            interval = (sorted_times[i] - sorted_times[i-1]).days
            intervals.append(interval)
        
        return np.mean(intervals) if intervals else None
    
    def _calculate_recent_velocity(self, timestamps: List, days: int = 30) -> float:
        """Calculate recent activity velocity."""
        if not isinstance(timestamps, list) or len(timestamps) == 0:
            return 0
        
        cutoff = datetime.now() - timedelta(days=days)
        recent_count = sum(1 for ts in timestamps if ts >= cutoff)
        
        return recent_count / days


class AutoMLFeatureEngineer:
    """Automated feature engineering using Featuretools."""
    
    def __init__(self):
        self.entityset = None
        self.feature_defs = None
    
    def create_entityset(
        self,
        customers_df: pd.DataFrame,
        transactions_df: Optional[pd.DataFrame] = None,
        products_df: Optional[pd.DataFrame] = None,
        sessions_df: Optional[pd.DataFrame] = None
    ) -> ft.EntitySet:
        """Create entity set for automated feature engineering."""
        es = ft.EntitySet(id="marketing_data")
        
        # Add customers entity
        es = es.add_dataframe(
            dataframe=customers_df,
            dataframe_name="customers",
            index="customer_id"
        )
        
        # Add transactions if available
        if transactions_df is not None:
            es = es.add_dataframe(
                dataframe=transactions_df,
                dataframe_name="transactions",
                index="transaction_id",
                time_index="transaction_date"
            )
            
            es = es.add_relationship(
                parent_dataframe_name="customers",
                parent_column_name="customer_id",
                child_dataframe_name="transactions",
                child_column_name="customer_id"
            )
        
        # Add products if available
        if products_df is not None:
            es = es.add_dataframe(
                dataframe=products_df,
                dataframe_name="products",
                index="product_id"
            )
            
            if transactions_df is not None and "product_id" in transactions_df.columns:
                es = es.add_relationship(
                    parent_dataframe_name="products",
                    parent_column_name="product_id",
                    child_dataframe_name="transactions",
                    child_column_name="product_id"
                )
        
        # Add sessions if available
        if sessions_df is not None:
            es = es.add_dataframe(
                dataframe=sessions_df,
                dataframe_name="sessions",
                index="session_id",
                time_index="session_start"
            )
            
            es = es.add_relationship(
                parent_dataframe_name="customers",
                parent_column_name="customer_id",
                child_dataframe_name="sessions",
                child_column_name="customer_id"
            )
        
        self.entityset = es
        return es
    
    def generate_features(
        self,
        target_dataframe_name: str = "customers",
        max_depth: int = 2,
        agg_primitives: Optional[List[str]] = None,
        trans_primitives: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """Generate features using deep feature synthesis."""
        if self.entityset is None:
            raise ValueError("EntitySet must be created first")
        
        # Default primitives
        if agg_primitives is None:
            agg_primitives = [
                "sum", "mean", "max", "min", "std",
                "count", "percent_true", "num_unique",
                "mode", "time_since_last", "avg_time_between"
            ]
        
        if trans_primitives is None:
            trans_primitives = [
                "day", "month", "year", "weekday",
                "is_weekend", "percentile", "time_since"
            ]
        
        # Generate features
        feature_matrix, feature_defs = ft.dfs(
            entityset=self.entityset,
            target_dataframe_name=target_dataframe_name,
            agg_primitives=agg_primitives,
            trans_primitives=trans_primitives,
            max_depth=max_depth,
            verbose=True
        )
        
        self.feature_defs = feature_defs
        
        # Clean feature names
        feature_matrix.columns = [
            col.replace(" ", "_").replace("(", "").replace(")", "")
            for col in feature_matrix.columns
        ]
        
        return feature_matrix