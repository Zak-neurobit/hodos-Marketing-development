"""
ML Pipeline Module
Machine Learning models and services for HODOS Marketing Platform
"""

from .config import ml_config, MLConfig
from .feature_engineering import FeatureEngineer, AutoMLFeatureEngineer
from .training_service import ModelTrainingService
from .inference_service import MLInferenceService

# Models
from .models.base_model import BaseModel, NeuralNetworkBase, EnsembleModel
from .models.conversion_predictor import ConversionPredictor
from .models.ctr_predictor import CTRPredictor
from .models.ltv_predictor import LTVPredictor
from .models.churn_predictor import ChurnPredictor
from .models.budget_optimizer import BudgetOptimizer

__all__ = [
    # Config
    "ml_config",
    "MLConfig",
    
    # Feature Engineering
    "FeatureEngineer",
    "AutoMLFeatureEngineer",
    
    # Services
    "ModelTrainingService",
    "MLInferenceService",
    
    # Base Models
    "BaseModel",
    "NeuralNetworkBase",
    "EnsembleModel",
    
    # Prediction Models
    "ConversionPredictor",
    "CTRPredictor",
    "LTVPredictor",
    "ChurnPredictor",
    "BudgetOptimizer"
]

# Version
__version__ = "1.0.0"