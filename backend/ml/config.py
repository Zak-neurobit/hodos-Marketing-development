"""
ML Pipeline Configuration
Central configuration for all ML models and pipelines
"""

from typing import Dict, Any, List
from pathlib import Path
from pydantic import BaseSettings
import torch


class MLConfig(BaseSettings):
    """Machine Learning configuration settings."""
    
    # Model paths
    MODEL_REGISTRY_PATH: Path = Path("ml/models")
    CHECKPOINT_PATH: Path = Path("ml/checkpoints")
    DATA_PATH: Path = Path("ml/data")
    
    # Model versions
    CONVERSION_MODEL_VERSION: str = "v1.0"
    CTR_MODEL_VERSION: str = "v1.0"
    LTV_MODEL_VERSION: str = "v1.0"
    CHURN_MODEL_VERSION: str = "v1.0"
    BUDGET_OPTIMIZER_VERSION: str = "v1.0"
    
    # Training configuration
    BATCH_SIZE: int = 32
    LEARNING_RATE: float = 0.001
    NUM_EPOCHS: int = 100
    EARLY_STOPPING_PATIENCE: int = 10
    VALIDATION_SPLIT: float = 0.2
    
    # Model parameters
    EMBEDDING_DIM: int = 128
    HIDDEN_DIM: int = 256
    NUM_LAYERS: int = 3
    DROPOUT_RATE: float = 0.3
    
    # Feature engineering
    NUMERIC_FEATURES: List[str] = [
        "age", "income", "days_since_signup", "total_spend",
        "avg_order_value", "purchase_frequency", "engagement_score"
    ]
    
    CATEGORICAL_FEATURES: List[str] = [
        "device_type", "channel", "campaign_type", "industry",
        "geo_region", "customer_segment", "product_category"
    ]
    
    SEQUENCE_FEATURES: List[str] = [
        "page_views", "ad_interactions", "email_opens",
        "purchase_history", "search_queries"
    ]
    
    # Model thresholds
    CONVERSION_THRESHOLD: float = 0.5
    CHURN_THRESHOLD: float = 0.7
    HIGH_LTV_THRESHOLD: float = 1000.0
    
    # Real-time inference
    INFERENCE_BATCH_SIZE: int = 1
    MAX_INFERENCE_LATENCY_MS: int = 100
    MODEL_CACHE_TTL: int = 3600  # 1 hour
    
    # MLflow tracking
    MLFLOW_TRACKING_URI: str = "http://localhost:5000"
    MLFLOW_EXPERIMENT_NAME: str = "hodos_marketing_models"
    
    # GPU settings
    USE_GPU: bool = torch.cuda.is_available()
    GPU_DEVICE: str = "cuda:0" if torch.cuda.is_available() else "cpu"
    
    # Data processing
    MAX_SEQUENCE_LENGTH: int = 100
    MIN_SAMPLES_FOR_TRAINING: int = 1000
    FEATURE_IMPORTANCE_THRESHOLD: float = 0.01
    
    # Model monitoring
    DRIFT_DETECTION_WINDOW: int = 7  # days
    PERFORMANCE_ALERT_THRESHOLD: float = 0.1  # 10% drop
    RETRAINING_TRIGGER_THRESHOLD: float = 0.15  # 15% performance drop
    
    class Config:
        env_prefix = "ML_"


ml_config = MLConfig()


# Model architectures configuration
MODEL_ARCHITECTURES = {
    "conversion_predictor": {
        "type": "transformer",
        "input_dim": len(ml_config.NUMERIC_FEATURES) + len(ml_config.CATEGORICAL_FEATURES) * ml_config.EMBEDDING_DIM,
        "hidden_dims": [512, 256, 128],
        "output_dim": 1,
        "activation": "relu",
        "use_attention": True,
        "num_heads": 8
    },
    "ctr_predictor": {
        "type": "deep_fm",
        "embedding_dim": 32,
        "hidden_dims": [256, 128, 64],
        "use_linear": True,
        "use_fm": True,
        "use_deep": True
    },
    "ltv_predictor": {
        "type": "lstm",
        "input_dim": 50,
        "hidden_dim": 256,
        "num_layers": 3,
        "bidirectional": True,
        "output_dim": 1
    },
    "churn_predictor": {
        "type": "gradient_boosting",
        "n_estimators": 1000,
        "max_depth": 7,
        "learning_rate": 0.01,
        "subsample": 0.8,
        "feature_importance": True
    },
    "budget_optimizer": {
        "type": "reinforcement_learning",
        "algorithm": "ppo",
        "state_dim": 100,
        "action_dim": 10,
        "hidden_dims": [512, 256],
        "learning_rate": 0.0003,
        "gamma": 0.99
    }
}


# Feature engineering pipelines
FEATURE_PIPELINES = {
    "standard": {
        "numeric_scaler": "standardize",
        "categorical_encoder": "one_hot",
        "missing_strategy": "mean",
        "outlier_detection": "isolation_forest"
    },
    "advanced": {
        "numeric_transforms": ["log", "sqrt", "polynomial"],
        "interaction_features": True,
        "temporal_features": ["hour", "day_of_week", "month", "season"],
        "text_features": ["tfidf", "word2vec", "bert_embeddings"]
    }
}


# Model evaluation metrics
EVALUATION_METRICS = {
    "classification": ["auc", "precision", "recall", "f1", "accuracy"],
    "regression": ["rmse", "mae", "r2", "mape"],
    "ranking": ["ndcg", "map", "mrr"],
    "business": ["revenue_lift", "cost_per_acquisition", "ltv_cac_ratio"]
}