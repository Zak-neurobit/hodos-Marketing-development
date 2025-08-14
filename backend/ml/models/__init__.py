"""ML Models Module
Deep learning and traditional ML models for marketing predictions.
"""

from .base_model import BaseModel, EnsembleModel, NeuralNetworkBase
from .budget_optimizer import (
    BudgetEnvironment,
    BudgetOptimizer,
    PolicyNetwork,
    ValueNetwork,
)
from .churn_predictor import ChurnPredictor
from .conversion_predictor import ConversionNet, ConversionPredictor, MultiHeadAttention
from .ctr_predictor import CTRPredictor, DeepFM
from .ltv_predictor import LTVNet, LTVPredictor

__all__ = [
    # Base classes
    "BaseModel",
    "NeuralNetworkBase",
    "EnsembleModel",

    # Conversion prediction
    "ConversionPredictor",
    "ConversionNet",
    "MultiHeadAttention",

    # CTR prediction
    "CTRPredictor",
    "DeepFM",

    # LTV prediction
    "LTVPredictor",
    "LTVNet",

    # Churn prediction
    "ChurnPredictor",

    # Budget optimization
    "BudgetOptimizer",
    "BudgetEnvironment",
    "PolicyNetwork",
    "ValueNetwork",
]
