"""
CTR (Click-Through Rate) Prediction Model
Deep & Cross Network for CTR prediction in advertising
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Dict, Any, List, Optional, Tuple, Union
import pandas as pd
from sklearn.metrics import roc_auc_score, log_loss
from loguru import logger

from .base_model import NeuralNetworkBase
from ..config import ml_config


class DeepFM(nn.Module):
    """Deep Factorization Machine for CTR prediction."""
    
    def __init__(
        self,
        field_dims: List[int],
        embed_dim: int = 10,
        mlp_dims: List[int] = [256, 128, 64],
        dropout_rate: float = 0.3,
        use_fm: bool = True,
        use_deep: bool = True
    ):
        super().__init__()
        self.field_dims = field_dims
        self.num_fields = len(field_dims)
        self.use_fm = use_fm
        self.use_deep = use_deep
        
        # Embedding layers for categorical features
        self.embeddings = nn.ModuleList([
            nn.Embedding(field_dim, embed_dim) for field_dim in field_dims
        ])
        
        # Linear part (first-order interactions)
        self.linear = nn.Embedding(sum(field_dims), 1)
        self.bias = nn.Parameter(torch.zeros(1))
        
        # FM part (second-order interactions)
        if use_fm:
            self.fm_embeddings = nn.ModuleList([
                nn.Embedding(field_dim, embed_dim) for field_dim in field_dims
            ])
        
        # Deep part (high-order interactions)
        if use_deep:
            input_dim = embed_dim * self.num_fields
            mlp_layers = []
            
            for i, dim in enumerate(mlp_dims):
                mlp_layers.append(nn.Linear(input_dim, dim))
                mlp_layers.append(nn.BatchNorm1d(dim))
                mlp_layers.append(nn.ReLU())
                mlp_layers.append(nn.Dropout(dropout_rate))
                input_dim = dim
            
            mlp_layers.append(nn.Linear(mlp_dims[-1], 1))
            self.mlp = nn.Sequential(*mlp_layers)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Forward pass through DeepFM.
        x: [batch_size, num_fields] - categorical feature indices
        """
        batch_size = x.shape[0]
        
        # Linear part
        linear_values = []
        for i in range(self.num_fields):
            linear_values.append(self.linear(x[:, i]))
        linear_output = sum(linear_values) + self.bias
        
        # FM part - pairwise interactions
        fm_output = 0
        if self.use_fm:
            fm_embeddings = []
            for i in range(self.num_fields):
                fm_embeddings.append(self.fm_embeddings[i](x[:, i]))
            
            # Calculate pairwise interactions efficiently
            fm_sum = torch.stack(fm_embeddings, dim=1).sum(dim=1)  # [batch_size, embed_dim]
            fm_sum_square = fm_sum ** 2
            
            fm_square = torch.stack([emb ** 2 for emb in fm_embeddings], dim=1)
            fm_square_sum = fm_square.sum(dim=1)
            
            fm_output = 0.5 * (fm_sum_square - fm_square_sum).sum(dim=1, keepdim=True)
        
        # Deep part
        deep_output = 0
        if self.use_deep:
            deep_embeddings = []
            for i in range(self.num_fields):
                deep_embeddings.append(self.embeddings[i](x[:, i]))
            
            deep_input = torch.cat(deep_embeddings, dim=1)
            deep_output = self.mlp(deep_input)
        
        # Combine all parts
        output = linear_output + fm_output + deep_output
        return output


class CTRPredictor(NeuralNetworkBase):
    """Click-Through Rate prediction model using DeepFM."""
    
    def __init__(self):
        super().__init__(
            model_name="ctr_predictor",
            model_version=ml_config.CTR_MODEL_VERSION
        )
        self.field_dims = None
        self.feature_encoder = None
    
    def build_model(
        self,
        field_dims: List[int],
        numeric_features: Optional[int] = 0,
        **kwargs
    ) -> None:
        """Build CTR prediction model."""
        self.field_dims = field_dims
        
        # Add numeric features as additional fields if present
        if numeric_features > 0:
            # Discretize numeric features into buckets
            self.numeric_buckets = 10
            field_dims.extend([self.numeric_buckets] * numeric_features)
        
        self.model = DeepFM(
            field_dims=field_dims,
            embed_dim=kwargs.get('embed_dim', 32),
            mlp_dims=kwargs.get('mlp_dims', [512, 256, 128]),
            dropout_rate=ml_config.DROPOUT_RATE,
            use_fm=kwargs.get('use_fm', True),
            use_deep=kwargs.get('use_deep', True)
        )
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Forward pass through the model."""
        return self.model(x)
    
    def _get_loss_function(self) -> nn.Module:
        """Get binary cross-entropy loss for CTR prediction."""
        return nn.BCEWithLogitsLoss()
    
    def preprocess_features(
        self,
        categorical_features: pd.DataFrame,
        numeric_features: Optional[pd.DataFrame] = None
    ) -> np.ndarray:
        """Preprocess features for CTR model."""
        # Encode categorical features
        if self.feature_encoder is None:
            from sklearn.preprocessing import LabelEncoder
            self.feature_encoder = {}
            
            for col in categorical_features.columns:
                le = LabelEncoder()
                categorical_features[col] = le.fit_transform(categorical_features[col].fillna('missing'))
                self.feature_encoder[col] = le
        else:
            for col in categorical_features.columns:
                categorical_features[col] = self.feature_encoder[col].transform(
                    categorical_features[col].fillna('missing')
                )
        
        features = categorical_features.values
        
        # Discretize numeric features
        if numeric_features is not None:
            from sklearn.preprocessing import KBinsDiscretizer
            
            if not hasattr(self, 'numeric_discretizer'):
                self.numeric_discretizer = KBinsDiscretizer(
                    n_bins=self.numeric_buckets,
                    encode='ordinal',
                    strategy='quantile'
                )
                numeric_discrete = self.numeric_discretizer.fit_transform(numeric_features)
            else:
                numeric_discrete = self.numeric_discretizer.transform(numeric_features)
            
            features = np.hstack([features, numeric_discrete])
        
        return features.astype(np.int64)
    
    def train(
        self,
        X_categorical: pd.DataFrame,
        y_train: Union[np.ndarray, pd.Series],
        X_numeric: Optional[pd.DataFrame] = None,
        X_val_categorical: Optional[pd.DataFrame] = None,
        y_val: Optional[Union[np.ndarray, pd.Series]] = None,
        X_val_numeric: Optional[pd.DataFrame] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Train CTR prediction model."""
        # Preprocess features
        X_train = self.preprocess_features(X_categorical, X_numeric)
        
        if X_val_categorical is not None:
            X_val = self.preprocess_features(X_val_categorical, X_val_numeric)
        else:
            X_val = None
        
        # Build model if not already built
        if self.model is None:
            # Calculate field dimensions from encoded features
            field_dims = []
            for i in range(X_categorical.shape[1]):
                field_dims.append(int(X_train[:, i].max()) + 1)
            
            numeric_features = X_numeric.shape[1] if X_numeric is not None else 0
            self.build_model(field_dims, numeric_features)
        
        # Convert to tensors
        X_train_tensor = torch.LongTensor(X_train).to(self.device)
        y_train_tensor = torch.FloatTensor(y_train.values if hasattr(y_train, 'values') else y_train).unsqueeze(1).to(self.device)
        
        if X_val is not None:
            X_val_tensor = torch.LongTensor(X_val).to(self.device)
            y_val_tensor = torch.FloatTensor(y_val.values if hasattr(y_val, 'values') else y_val).unsqueeze(1).to(self.device)
        
        # Move model to device
        self.model = self.model.to(self.device)
        
        # Training setup
        optimizer = torch.optim.Adam(self.model.parameters(), lr=ml_config.LEARNING_RATE)
        criterion = self._get_loss_function()
        scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
            optimizer, T_max=ml_config.NUM_EPOCHS
        )
        
        # Create data loader for mini-batch training
        from torch.utils.data import TensorDataset, DataLoader
        
        train_dataset = TensorDataset(X_train_tensor, y_train_tensor)
        train_loader = DataLoader(
            train_dataset,
            batch_size=ml_config.BATCH_SIZE,
            shuffle=True
        )
        
        # Training loop
        train_losses = []
        val_losses = []
        val_aucs = []
        best_val_auc = 0
        
        for epoch in range(ml_config.NUM_EPOCHS):
            # Training
            self.model.train()
            epoch_loss = 0
            
            for batch_x, batch_y in train_loader:
                optimizer.zero_grad()
                outputs = self.model(batch_x)
                loss = criterion(outputs, batch_y)
                loss.backward()
                optimizer.step()
                epoch_loss += loss.item()
            
            avg_train_loss = epoch_loss / len(train_loader)
            train_losses.append(avg_train_loss)
            scheduler.step()
            
            # Validation
            if X_val is not None:
                self.model.eval()
                with torch.no_grad():
                    val_outputs = self.model(X_val_tensor)
                    val_loss = criterion(val_outputs, y_val_tensor)
                    val_losses.append(val_loss.item())
                    
                    # Calculate AUC
                    val_probs = torch.sigmoid(val_outputs).cpu().numpy()
                    val_auc = roc_auc_score(y_val, val_probs)
                    val_aucs.append(val_auc)
                
                # Save best model
                if val_auc > best_val_auc:
                    best_val_auc = val_auc
                    self.save_checkpoint(epoch, optimizer, best_val_auc)
            
            if epoch % 10 == 0:
                log_msg = f"Epoch {epoch}: Train Loss = {avg_train_loss:.4f}"
                if X_val is not None:
                    log_msg += f", Val Loss = {val_loss.item():.4f}, Val AUC = {val_auc:.4f}"
                logger.info(log_msg)
        
        self.is_trained = True
        self.training_metadata = {
            "epochs_trained": ml_config.NUM_EPOCHS,
            "final_train_loss": train_losses[-1],
            "final_val_loss": val_losses[-1] if val_losses else None,
            "best_val_auc": best_val_auc,
            "field_dims": self.field_dims
        }
        
        return {
            "train_losses": train_losses,
            "val_losses": val_losses,
            "val_aucs": val_aucs,
            "best_val_auc": best_val_auc
        }
    
    def predict(
        self,
        X_categorical: pd.DataFrame,
        X_numeric: Optional[pd.DataFrame] = None,
        return_proba: bool = True
    ) -> np.ndarray:
        """Make CTR predictions."""
        self.model.eval()
        
        # Preprocess features
        X = self.preprocess_features(X_categorical, X_numeric)
        X_tensor = torch.LongTensor(X).to(self.device)
        
        with torch.no_grad():
            outputs = self.model(X_tensor)
            
            if return_proba:
                # Return click probability
                return torch.sigmoid(outputs).cpu().numpy().squeeze()
            else:
                # Return binary predictions
                return (torch.sigmoid(outputs) > 0.5).cpu().numpy().squeeze()
    
    def evaluate(
        self,
        X_categorical: pd.DataFrame,
        y_test: Union[np.ndarray, pd.Series],
        X_numeric: Optional[pd.DataFrame] = None,
        **kwargs
    ) -> Dict[str, float]:
        """Evaluate CTR model performance."""
        # Get predictions
        y_proba = self.predict(X_categorical, X_numeric, return_proba=True)
        y_pred = (y_proba > 0.5).astype(int)
        
        if isinstance(y_test, pd.Series):
            y_test = y_test.values
        
        # Calculate metrics
        metrics = {
            "auc": roc_auc_score(y_test, y_proba),
            "log_loss": log_loss(y_test, y_proba),
            "accuracy": np.mean(y_pred == y_test),
            "ctr_prediction_mae": np.mean(np.abs(y_proba - y_test))
        }
        
        # Business metrics
        predicted_ctr = np.mean(y_proba)
        actual_ctr = np.mean(y_test)
        metrics["predicted_ctr"] = predicted_ctr
        metrics["actual_ctr"] = actual_ctr
        metrics["ctr_relative_error"] = abs(predicted_ctr - actual_ctr) / actual_ctr if actual_ctr > 0 else 0
        
        return metrics
    
    def get_feature_interactions(self, top_k: int = 10) -> List[Tuple[str, str, float]]:
        """Get top feature interactions from FM component."""
        if not hasattr(self.model, 'fm_embeddings'):
            return []
        
        interactions = []
        
        # Calculate interaction strengths between all feature pairs
        with torch.no_grad():
            for i in range(len(self.field_dims)):
                for j in range(i+1, len(self.field_dims)):
                    # Get embeddings for features i and j
                    emb_i = self.model.fm_embeddings[i].weight.mean(dim=0)
                    emb_j = self.model.fm_embeddings[j].weight.mean(dim=0)
                    
                    # Interaction strength is the dot product
                    interaction_strength = torch.dot(emb_i, emb_j).item()
                    interactions.append((f"field_{i}", f"field_{j}", abs(interaction_strength)))
        
        # Sort by interaction strength
        interactions.sort(key=lambda x: x[2], reverse=True)
        
        return interactions[:top_k]
    
    def save_checkpoint(self, epoch: int, optimizer: torch.optim.Optimizer, best_metric: float) -> None:
        """Save training checkpoint."""
        checkpoint_path = ml_config.CHECKPOINT_PATH / self.model_name / f"checkpoint_epoch_{epoch}.pt"
        checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        
        torch.save({
            'epoch': epoch,
            'model_state_dict': self.model.state_dict(),
            'optimizer_state_dict': optimizer.state_dict(),
            'best_metric': best_metric,
            'field_dims': self.field_dims,
            'feature_encoder': self.feature_encoder,
            'numeric_discretizer': getattr(self, 'numeric_discretizer', None)
        }, checkpoint_path)