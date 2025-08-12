"""
Base Model Classes
Foundation for all ML models in the pipeline
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Tuple, Union
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from datetime import datetime
import joblib
import mlflow
import mlflow.pytorch
from pathlib import Path
from loguru import logger

from ..config import ml_config


class BaseModel(ABC):
    """Abstract base class for all ML models."""
    
    def __init__(
        self,
        model_name: str,
        model_version: str,
        model_type: str = "neural_network"
    ):
        self.model_name = model_name
        self.model_version = model_version
        self.model_type = model_type
        self.model = None
        self.is_trained = False
        self.training_metadata = {}
        self.feature_importance = {}
        
        # MLflow setup
        mlflow.set_tracking_uri(ml_config.MLFLOW_TRACKING_URI)
        mlflow.set_experiment(ml_config.MLFLOW_EXPERIMENT_NAME)
    
    @abstractmethod
    def build_model(self, input_dim: int, **kwargs) -> None:
        """Build the model architecture."""
        pass
    
    @abstractmethod
    def train(
        self,
        X_train: Union[np.ndarray, pd.DataFrame],
        y_train: Union[np.ndarray, pd.Series],
        X_val: Optional[Union[np.ndarray, pd.DataFrame]] = None,
        y_val: Optional[Union[np.ndarray, pd.Series]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Train the model."""
        pass
    
    @abstractmethod
    def predict(
        self,
        X: Union[np.ndarray, pd.DataFrame],
        **kwargs
    ) -> np.ndarray:
        """Make predictions."""
        pass
    
    @abstractmethod
    def evaluate(
        self,
        X_test: Union[np.ndarray, pd.DataFrame],
        y_test: Union[np.ndarray, pd.Series],
        **kwargs
    ) -> Dict[str, float]:
        """Evaluate model performance."""
        pass
    
    def save_model(self, path: Optional[Path] = None) -> Path:
        """Save model to disk."""
        if path is None:
            path = ml_config.MODEL_REGISTRY_PATH / self.model_name / self.model_version
        
        path.mkdir(parents=True, exist_ok=True)
        
        if self.model_type == "neural_network":
            # Save PyTorch model
            torch.save({
                'model_state_dict': self.model.state_dict(),
                'model_architecture': self.model.__class__.__name__,
                'training_metadata': self.training_metadata,
                'feature_importance': self.feature_importance
            }, path / 'model.pt')
        else:
            # Save scikit-learn/XGBoost model
            joblib.dump({
                'model': self.model,
                'training_metadata': self.training_metadata,
                'feature_importance': self.feature_importance
            }, path / 'model.pkl')
        
        logger.info(f"Model saved to {path}")
        return path
    
    def load_model(self, path: Optional[Path] = None) -> None:
        """Load model from disk."""
        if path is None:
            path = ml_config.MODEL_REGISTRY_PATH / self.model_name / self.model_version
        
        if self.model_type == "neural_network":
            checkpoint = torch.load(path / 'model.pt', map_location=ml_config.GPU_DEVICE)
            self.model.load_state_dict(checkpoint['model_state_dict'])
            self.training_metadata = checkpoint['training_metadata']
            self.feature_importance = checkpoint['feature_importance']
        else:
            checkpoint = joblib.load(path / 'model.pkl')
            self.model = checkpoint['model']
            self.training_metadata = checkpoint['training_metadata']
            self.feature_importance = checkpoint['feature_importance']
        
        self.is_trained = True
        logger.info(f"Model loaded from {path}")
    
    def log_to_mlflow(self, metrics: Dict[str, float], params: Dict[str, Any]) -> str:
        """Log model and metrics to MLflow."""
        with mlflow.start_run() as run:
            # Log parameters
            mlflow.log_params(params)
            
            # Log metrics
            mlflow.log_metrics(metrics)
            
            # Log model
            if self.model_type == "neural_network":
                mlflow.pytorch.log_model(self.model, "model")
            else:
                mlflow.sklearn.log_model(self.model, "model")
            
            # Log metadata
            mlflow.set_tags({
                "model_name": self.model_name,
                "model_version": self.model_version,
                "model_type": self.model_type,
                "trained_at": datetime.now().isoformat()
            })
            
            return run.info.run_id
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance scores."""
        return self.feature_importance


class NeuralNetworkBase(nn.Module, BaseModel):
    """Base class for PyTorch neural network models."""
    
    def __init__(self, model_name: str, model_version: str):
        nn.Module.__init__(self)
        BaseModel.__init__(self, model_name, model_version, "neural_network")
        self.device = torch.device(ml_config.GPU_DEVICE)
    
    def train(
        self,
        X_train: Union[np.ndarray, torch.Tensor],
        y_train: Union[np.ndarray, torch.Tensor],
        X_val: Optional[Union[np.ndarray, torch.Tensor]] = None,
        y_val: Optional[Union[np.ndarray, torch.Tensor]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Train neural network model."""
        # Convert to tensors if needed
        if isinstance(X_train, np.ndarray):
            X_train = torch.FloatTensor(X_train)
            y_train = torch.FloatTensor(y_train)
        if X_val is not None and isinstance(X_val, np.ndarray):
            X_val = torch.FloatTensor(X_val)
            y_val = torch.FloatTensor(y_val)
        
        # Move to device
        X_train = X_train.to(self.device)
        y_train = y_train.to(self.device)
        if X_val is not None:
            X_val = X_val.to(self.device)
            y_val = y_val.to(self.device)
        
        self.to(self.device)
        
        # Training setup
        optimizer = torch.optim.Adam(self.parameters(), lr=ml_config.LEARNING_RATE)
        criterion = self._get_loss_function()
        
        # Training loop
        train_losses = []
        val_losses = []
        best_val_loss = float('inf')
        patience_counter = 0
        
        for epoch in range(ml_config.NUM_EPOCHS):
            # Training
            self.train()
            optimizer.zero_grad()
            
            outputs = self(X_train)
            loss = criterion(outputs, y_train)
            loss.backward()
            optimizer.step()
            
            train_losses.append(loss.item())
            
            # Validation
            if X_val is not None:
                self.eval()
                with torch.no_grad():
                    val_outputs = self(X_val)
                    val_loss = criterion(val_outputs, y_val)
                    val_losses.append(val_loss.item())
                
                # Early stopping
                if val_loss < best_val_loss:
                    best_val_loss = val_loss
                    patience_counter = 0
                else:
                    patience_counter += 1
                    if patience_counter >= ml_config.EARLY_STOPPING_PATIENCE:
                        logger.info(f"Early stopping at epoch {epoch}")
                        break
            
            if epoch % 10 == 0:
                logger.info(f"Epoch {epoch}: Train Loss = {loss.item():.4f}")
        
        self.is_trained = True
        self.training_metadata = {
            "epochs_trained": epoch + 1,
            "final_train_loss": train_losses[-1],
            "final_val_loss": val_losses[-1] if val_losses else None,
            "training_time": datetime.now().isoformat()
        }
        
        return {
            "train_losses": train_losses,
            "val_losses": val_losses,
            "epochs_trained": epoch + 1
        }
    
    def predict(
        self,
        X: Union[np.ndarray, torch.Tensor],
        return_proba: bool = False
    ) -> np.ndarray:
        """Make predictions with neural network."""
        self.eval()
        
        if isinstance(X, np.ndarray):
            X = torch.FloatTensor(X)
        
        X = X.to(self.device)
        
        with torch.no_grad():
            outputs = self(X)
            
            if return_proba:
                # Return probabilities for classification
                return torch.sigmoid(outputs).cpu().numpy()
            else:
                # Return raw predictions
                return outputs.cpu().numpy()
    
    @abstractmethod
    def _get_loss_function(self) -> nn.Module:
        """Get the appropriate loss function."""
        pass


class EnsembleModel(BaseModel):
    """Base class for ensemble models."""
    
    def __init__(
        self,
        model_name: str,
        model_version: str,
        base_models: List[BaseModel]
    ):
        super().__init__(model_name, model_version, "ensemble")
        self.base_models = base_models
        self.weights = None
    
    def build_model(self, input_dim: int, **kwargs) -> None:
        """Build ensemble model."""
        # Initialize equal weights
        self.weights = np.ones(len(self.base_models)) / len(self.base_models)
    
    def train(
        self,
        X_train: Union[np.ndarray, pd.DataFrame],
        y_train: Union[np.ndarray, pd.Series],
        X_val: Optional[Union[np.ndarray, pd.DataFrame]] = None,
        y_val: Optional[Union[np.ndarray, pd.Series]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Train ensemble model."""
        # Train each base model
        for i, model in enumerate(self.base_models):
            logger.info(f"Training base model {i+1}/{len(self.base_models)}: {model.model_name}")
            model.train(X_train, y_train, X_val, y_val, **kwargs)
        
        # Optimize ensemble weights if validation set provided
        if X_val is not None:
            self._optimize_weights(X_val, y_val)
        
        self.is_trained = True
        return {"ensemble_weights": self.weights.tolist()}
    
    def predict(
        self,
        X: Union[np.ndarray, pd.DataFrame],
        **kwargs
    ) -> np.ndarray:
        """Make ensemble predictions."""
        predictions = []
        
        for model in self.base_models:
            pred = model.predict(X, **kwargs)
            predictions.append(pred)
        
        # Weighted average
        predictions = np.array(predictions)
        ensemble_pred = np.average(predictions, axis=0, weights=self.weights)
        
        return ensemble_pred
    
    def evaluate(
        self,
        X_test: Union[np.ndarray, pd.DataFrame],
        y_test: Union[np.ndarray, pd.Series],
        **kwargs
    ) -> Dict[str, float]:
        """Evaluate ensemble model."""
        predictions = self.predict(X_test)
        
        # Calculate metrics based on task type
        metrics = {}
        
        # Add specific metric calculations here
        return metrics
    
    def _optimize_weights(
        self,
        X_val: Union[np.ndarray, pd.DataFrame],
        y_val: Union[np.ndarray, pd.Series]
    ) -> None:
        """Optimize ensemble weights using validation set."""
        # Simple optimization - could use more sophisticated methods
        best_weights = self.weights.copy()
        best_score = float('-inf')
        
        # Grid search over weight combinations
        for w1 in np.arange(0, 1.1, 0.1):
            remaining = 1 - w1
            for w2 in np.arange(0, remaining + 0.01, 0.1):
                w3 = 1 - w1 - w2
                if len(self.base_models) == 3 and w3 >= 0:
                    self.weights = np.array([w1, w2, w3])
                    score = self.evaluate(X_val, y_val).get('accuracy', 0)
                    if score > best_score:
                        best_score = score
                        best_weights = self.weights.copy()
        
        self.weights = best_weights