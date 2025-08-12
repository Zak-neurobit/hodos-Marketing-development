"""
Conversion Prediction Model
Predicts likelihood of user conversion using deep learning
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
import pandas as pd
from sklearn.metrics import roc_auc_score, precision_recall_curve, average_precision_score

from .base_model import NeuralNetworkBase
from ..config import ml_config, MODEL_ARCHITECTURES


class MultiHeadAttention(nn.Module):
    """Multi-head attention layer for sequence processing."""
    
    def __init__(self, embed_dim: int, num_heads: int):
        super().__init__()
        self.embed_dim = embed_dim
        self.num_heads = num_heads
        self.head_dim = embed_dim // num_heads
        
        self.q_linear = nn.Linear(embed_dim, embed_dim)
        self.k_linear = nn.Linear(embed_dim, embed_dim)
        self.v_linear = nn.Linear(embed_dim, embed_dim)
        self.out_linear = nn.Linear(embed_dim, embed_dim)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        batch_size, seq_len, _ = x.size()
        
        # Linear transformations
        Q = self.q_linear(x).view(batch_size, seq_len, self.num_heads, self.head_dim)
        K = self.k_linear(x).view(batch_size, seq_len, self.num_heads, self.head_dim)
        V = self.v_linear(x).view(batch_size, seq_len, self.num_heads, self.head_dim)
        
        # Transpose for attention computation
        Q = Q.transpose(1, 2)
        K = K.transpose(1, 2)
        V = V.transpose(1, 2)
        
        # Attention scores
        scores = torch.matmul(Q, K.transpose(-2, -1)) / np.sqrt(self.head_dim)
        attention_weights = F.softmax(scores, dim=-1)
        
        # Apply attention to values
        attention_output = torch.matmul(attention_weights, V)
        attention_output = attention_output.transpose(1, 2).contiguous().view(
            batch_size, seq_len, self.embed_dim
        )
        
        return self.out_linear(attention_output)


class ConversionPredictor(NeuralNetworkBase):
    """Deep learning model for conversion prediction."""
    
    def __init__(self):
        super().__init__(
            model_name="conversion_predictor",
            model_version=ml_config.CONVERSION_MODEL_VERSION
        )
        self.model = None
    
    def build_model(self, input_dim: int, sequence_dim: int = 0, **kwargs) -> None:
        """Build conversion prediction model architecture."""
        config = MODEL_ARCHITECTURES["conversion_predictor"]
        
        self.model = ConversionNet(
            input_dim=input_dim,
            sequence_dim=sequence_dim,
            hidden_dims=config["hidden_dims"],
            num_heads=config["num_heads"],
            dropout_rate=ml_config.DROPOUT_RATE
        )
    
    def forward(self, x: torch.Tensor, seq_x: Optional[torch.Tensor] = None) -> torch.Tensor:
        """Forward pass through the model."""
        return self.model(x, seq_x)
    
    def _get_loss_function(self) -> nn.Module:
        """Get binary cross-entropy loss for conversion prediction."""
        return nn.BCEWithLogitsLoss()
    
    def train(
        self,
        X_train: Union[np.ndarray, pd.DataFrame],
        y_train: Union[np.ndarray, pd.Series],
        X_val: Optional[Union[np.ndarray, pd.DataFrame]] = None,
        y_val: Optional[Union[np.ndarray, pd.Series]] = None,
        seq_train: Optional[np.ndarray] = None,
        seq_val: Optional[np.ndarray] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Train conversion prediction model."""
        # Build model if not already built
        if self.model is None:
            input_dim = X_train.shape[1]
            sequence_dim = seq_train.shape[2] if seq_train is not None else 0
            self.build_model(input_dim, sequence_dim)
        
        # Convert to tensors
        if isinstance(X_train, pd.DataFrame):
            X_train = X_train.values
        if isinstance(y_train, pd.Series):
            y_train = y_train.values
        
        X_train_tensor = torch.FloatTensor(X_train).to(self.device)
        y_train_tensor = torch.FloatTensor(y_train).unsqueeze(1).to(self.device)
        
        if seq_train is not None:
            seq_train_tensor = torch.FloatTensor(seq_train).to(self.device)
        else:
            seq_train_tensor = None
        
        # Validation data
        if X_val is not None:
            if isinstance(X_val, pd.DataFrame):
                X_val = X_val.values
            if isinstance(y_val, pd.Series):
                y_val = y_val.values
            
            X_val_tensor = torch.FloatTensor(X_val).to(self.device)
            y_val_tensor = torch.FloatTensor(y_val).unsqueeze(1).to(self.device)
            
            if seq_val is not None:
                seq_val_tensor = torch.FloatTensor(seq_val).to(self.device)
            else:
                seq_val_tensor = None
        
        # Move model to device
        self.model = self.model.to(self.device)
        
        # Training setup
        optimizer = torch.optim.Adam(self.model.parameters(), lr=ml_config.LEARNING_RATE)
        criterion = self._get_loss_function()
        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
            optimizer, mode='min', patience=5, factor=0.5
        )
        
        # Training loop
        train_losses = []
        val_losses = []
        val_aucs = []
        best_val_auc = 0
        patience_counter = 0
        
        for epoch in range(ml_config.NUM_EPOCHS):
            # Training
            self.model.train()
            optimizer.zero_grad()
            
            outputs = self.model(X_train_tensor, seq_train_tensor)
            loss = criterion(outputs, y_train_tensor)
            loss.backward()
            optimizer.step()
            
            train_losses.append(loss.item())
            
            # Validation
            if X_val is not None:
                self.model.eval()
                with torch.no_grad():
                    val_outputs = self.model(X_val_tensor, seq_val_tensor)
                    val_loss = criterion(val_outputs, y_val_tensor)
                    val_losses.append(val_loss.item())
                    
                    # Calculate AUC
                    val_probs = torch.sigmoid(val_outputs).cpu().numpy()
                    val_auc = roc_auc_score(y_val, val_probs)
                    val_aucs.append(val_auc)
                
                scheduler.step(val_loss)
                
                # Early stopping based on AUC
                if val_auc > best_val_auc:
                    best_val_auc = val_auc
                    patience_counter = 0
                    # Save best model
                    self.save_checkpoint(epoch, optimizer, best_val_auc)
                else:
                    patience_counter += 1
                    if patience_counter >= ml_config.EARLY_STOPPING_PATIENCE:
                        logger.info(f"Early stopping at epoch {epoch}")
                        break
            
            if epoch % 10 == 0:
                log_msg = f"Epoch {epoch}: Train Loss = {loss.item():.4f}"
                if X_val is not None:
                    log_msg += f", Val Loss = {val_loss.item():.4f}, Val AUC = {val_auc:.4f}"
                logger.info(log_msg)
        
        self.is_trained = True
        self.training_metadata = {
            "epochs_trained": epoch + 1,
            "final_train_loss": train_losses[-1],
            "final_val_loss": val_losses[-1] if val_losses else None,
            "best_val_auc": best_val_auc,
            "training_time": datetime.now().isoformat()
        }
        
        # Calculate feature importance
        self._calculate_feature_importance(X_train_tensor, y_train_tensor)
        
        return {
            "train_losses": train_losses,
            "val_losses": val_losses,
            "val_aucs": val_aucs,
            "best_val_auc": best_val_auc,
            "epochs_trained": epoch + 1
        }
    
    def predict(
        self,
        X: Union[np.ndarray, pd.DataFrame],
        seq_X: Optional[np.ndarray] = None,
        return_proba: bool = True
    ) -> np.ndarray:
        """Make conversion predictions."""
        self.model.eval()
        
        if isinstance(X, pd.DataFrame):
            X = X.values
        
        X_tensor = torch.FloatTensor(X).to(self.device)
        
        if seq_X is not None:
            seq_tensor = torch.FloatTensor(seq_X).to(self.device)
        else:
            seq_tensor = None
        
        with torch.no_grad():
            outputs = self.model(X_tensor, seq_tensor)
            
            if return_proba:
                # Return conversion probability
                return torch.sigmoid(outputs).cpu().numpy().squeeze()
            else:
                # Return binary predictions
                return (torch.sigmoid(outputs) > ml_config.CONVERSION_THRESHOLD).cpu().numpy().squeeze()
    
    def evaluate(
        self,
        X_test: Union[np.ndarray, pd.DataFrame],
        y_test: Union[np.ndarray, pd.Series],
        seq_test: Optional[np.ndarray] = None,
        **kwargs
    ) -> Dict[str, float]:
        """Evaluate model performance."""
        # Get predictions
        y_proba = self.predict(X_test, seq_test, return_proba=True)
        y_pred = (y_proba > ml_config.CONVERSION_THRESHOLD).astype(int)
        
        if isinstance(y_test, pd.Series):
            y_test = y_test.values
        
        # Calculate metrics
        metrics = {
            "auc": roc_auc_score(y_test, y_proba),
            "average_precision": average_precision_score(y_test, y_proba),
            "accuracy": np.mean(y_pred == y_test),
            "precision": np.sum((y_pred == 1) & (y_test == 1)) / np.sum(y_pred == 1) if np.sum(y_pred == 1) > 0 else 0,
            "recall": np.sum((y_pred == 1) & (y_test == 1)) / np.sum(y_test == 1) if np.sum(y_test == 1) > 0 else 0
        }
        
        # F1 score
        if metrics["precision"] + metrics["recall"] > 0:
            metrics["f1"] = 2 * metrics["precision"] * metrics["recall"] / (metrics["precision"] + metrics["recall"])
        else:
            metrics["f1"] = 0
        
        return metrics
    
    def _calculate_feature_importance(
        self,
        X: torch.Tensor,
        y: torch.Tensor,
        num_samples: int = 1000
    ) -> None:
        """Calculate feature importance using permutation importance."""
        self.model.eval()
        
        # Baseline prediction
        with torch.no_grad():
            baseline_output = self.model(X[:num_samples])
            baseline_loss = F.binary_cross_entropy_with_logits(baseline_output, y[:num_samples])
        
        feature_importance = {}
        
        for i in range(X.shape[1]):
            # Permute feature i
            X_permuted = X[:num_samples].clone()
            X_permuted[:, i] = X_permuted[torch.randperm(num_samples), i]
            
            with torch.no_grad():
                permuted_output = self.model(X_permuted)
                permuted_loss = F.binary_cross_entropy_with_logits(permuted_output, y[:num_samples])
            
            # Importance is the increase in loss
            importance = (permuted_loss - baseline_loss).item()
            feature_importance[f"feature_{i}"] = max(0, importance)
        
        # Normalize
        total_importance = sum(feature_importance.values())
        if total_importance > 0:
            self.feature_importance = {
                k: v / total_importance for k, v in feature_importance.items()
            }
        else:
            self.feature_importance = feature_importance
    
    def save_checkpoint(self, epoch: int, optimizer: torch.optim.Optimizer, best_metric: float) -> None:
        """Save training checkpoint."""
        checkpoint_path = ml_config.CHECKPOINT_PATH / self.model_name / f"checkpoint_epoch_{epoch}.pt"
        checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        
        torch.save({
            'epoch': epoch,
            'model_state_dict': self.model.state_dict(),
            'optimizer_state_dict': optimizer.state_dict(),
            'best_metric': best_metric,
            'training_metadata': self.training_metadata
        }, checkpoint_path)


class ConversionNet(nn.Module):
    """Neural network architecture for conversion prediction."""
    
    def __init__(
        self,
        input_dim: int,
        sequence_dim: int,
        hidden_dims: List[int],
        num_heads: int = 8,
        dropout_rate: float = 0.3
    ):
        super().__init__()
        
        # Feature processing layers
        self.feature_layers = nn.ModuleList()
        prev_dim = input_dim
        
        for hidden_dim in hidden_dims:
            self.feature_layers.append(nn.Sequential(
                nn.Linear(prev_dim, hidden_dim),
                nn.BatchNorm1d(hidden_dim),
                nn.ReLU(),
                nn.Dropout(dropout_rate)
            ))
            prev_dim = hidden_dim
        
        # Sequence processing with attention
        if sequence_dim > 0:
            self.sequence_embedding = nn.Linear(sequence_dim, hidden_dims[0])
            self.attention = MultiHeadAttention(hidden_dims[0], num_heads)
            self.sequence_pool = nn.AdaptiveAvgPool1d(1)
            
            # Combine features and sequence
            self.combine_layer = nn.Linear(hidden_dims[-1] + hidden_dims[0], hidden_dims[-1])
        
        # Output layer
        self.output_layer = nn.Linear(hidden_dims[-1], 1)
    
    def forward(self, x: torch.Tensor, seq_x: Optional[torch.Tensor] = None) -> torch.Tensor:
        # Process features
        for layer in self.feature_layers:
            x = layer(x)
        
        # Process sequence if provided
        if seq_x is not None and hasattr(self, 'sequence_embedding'):
            # Embed sequence
            seq_embedded = self.sequence_embedding(seq_x)
            
            # Apply attention
            seq_attended = self.attention(seq_embedded)
            
            # Pool sequence
            seq_pooled = self.sequence_pool(seq_attended.transpose(1, 2)).squeeze(-1)
            
            # Combine with features
            x = torch.cat([x, seq_pooled], dim=1)
            x = self.combine_layer(x)
        
        # Output
        return self.output_layer(x)