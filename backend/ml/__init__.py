"""ML Pipeline Module
Machine Learning models and services for HODOS Marketing Platform.
"""

from .config import MLConfig, ml_config
from .feature_engineering import AutoMLFeatureEngineer, FeatureEngineer
from .inference_service import MLInferenceService

# Models
from .models.base_model import BaseModel, EnsembleModel, NeuralNetworkBase
from .models.budget_optimizer import BudgetOptimizer
from .models.churn_predictor import ChurnPredictor
from .models.conversion_predictor import ConversionPredictor
from .models.ctr_predictor import CTRPredictor
from .models.ltv_predictor import LTVPredictor
from .training_service import ModelTrainingService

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
    "BudgetOptimizer",
]

# Version
__version__ = "1.0.0"
