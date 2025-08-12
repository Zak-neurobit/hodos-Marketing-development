"""
LTV (Lifetime Value) Prediction Model
LSTM-based model for predicting customer lifetime value
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Dict, Any, List, Optional, Tuple, Union
import pandas as pd
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from loguru import logger
from datetime import datetime

from .base_model import NeuralNetworkBase
from ..config import ml_config


class LTVNet(nn.Module):
    """LSTM network for LTV prediction with attention mechanism."""
    
    def __init__(
        self,
        input_dim: int,
        hidden_dim: int = 256,
        num_layers: int = 3,
        static_features_dim: int = 0,
        dropout_rate: float = 0.3,
        bidirectional: bool = True
    ):
        super().__init__()
        
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        self.bidirectional = bidirectional
        
        # LSTM for sequential purchase/behavior data
        self.lstm = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout_rate if num_layers > 1 else 0,
            bidirectional=bidirectional
        )
        
        lstm_output_dim = hidden_dim * 2 if bidirectional else hidden_dim
        
        # Attention mechanism
        self.attention = nn.Sequential(
            nn.Linear(lstm_output_dim, hidden_dim),
            nn.Tanh(),
            nn.Linear(hidden_dim, 1)
        )
        
        # Static features processing
        if static_features_dim > 0:
            self.static_processor = nn.Sequential(
                nn.Linear(static_features_dim, hidden_dim),
                nn.BatchNorm1d(hidden_dim),
                nn.ReLU(),
                nn.Dropout(dropout_rate)
            )
            
            # Combine LSTM and static features
            self.combine_layer = nn.Linear(lstm_output_dim + hidden_dim, hidden_dim)
        else:
            self.combine_layer = nn.Linear(lstm_output_dim, hidden_dim)
        
        # Output layers
        self.output_layers = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.BatchNorm1d(hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout_rate),
            nn.Linear(hidden_dim // 2, hidden_dim // 4),
            nn.BatchNorm1d(hidden_dim // 4),
            nn.ReLU(),
            nn.Dropout(dropout_rate),
            nn.Linear(hidden_dim // 4, 1)
        )
        
        # Output activation for positive LTV values
        self.output_activation = nn.Softplus()
    
    def forward(
        self,
        sequence_data: torch.Tensor,
        static_features: Optional[torch.Tensor] = None,
        sequence_lengths: Optional[torch.Tensor] = None
    ) -> torch.Tensor:
        """
        Forward pass through LTV network.
        
        Args:
            sequence_data: [batch_size, seq_len, input_dim] - Sequential behavior data
            static_features: [batch_size, static_dim] - Static customer features
            sequence_lengths: [batch_size] - Actual sequence lengths for padding
        """
        batch_size = sequence_data.size(0)
        
        # Pack sequences if lengths provided (for variable length sequences)
        if sequence_lengths is not None:
            packed_sequence = nn.utils.rnn.pack_padded_sequence(
                sequence_data, sequence_lengths, batch_first=True, enforce_sorted=False
            )
            lstm_out, (hidden, cell) = self.lstm(packed_sequence)
            lstm_out, _ = nn.utils.rnn.pad_packed_sequence(lstm_out, batch_first=True)
        else:
            lstm_out, (hidden, cell) = self.lstm(sequence_data)
        
        # Apply attention to LSTM outputs
        attention_weights = F.softmax(self.attention(lstm_out).squeeze(-1), dim=1)
        attended_output = torch.sum(lstm_out * attention_weights.unsqueeze(-1), dim=1)
        
        # Process static features if provided
        if static_features is not None:
            static_processed = self.static_processor(static_features)
            combined = torch.cat([attended_output, static_processed], dim=1)
            features = self.combine_layer(combined)
        else:
            features = self.combine_layer(attended_output)
        
        # Generate LTV prediction
        output = self.output_layers(features)
        
        # Ensure positive LTV values
        return self.output_activation(output)


class LTVPredictor(NeuralNetworkBase):
    """Customer Lifetime Value prediction model."""
    
    def __init__(self):
        super().__init__(
            model_name="ltv_predictor",
            model_version=ml_config.LTV_MODEL_VERSION
        )
        self.scaler = None
        self.value_scaler = None
    
    def build_model(
        self,
        sequence_dim: int,
        static_dim: int = 0,
        **kwargs
    ) -> None:
        """Build LTV prediction model."""
        config = MODEL_ARCHITECTURES.get("ltv_predictor", {})
        
        self.model = LTVNet(
            input_dim=sequence_dim,
            hidden_dim=config.get("hidden_dim", 256),
            num_layers=config.get("num_layers", 3),
            static_features_dim=static_dim,
            dropout_rate=ml_config.DROPOUT_RATE,
            bidirectional=config.get("bidirectional", True)
        )
    
    def forward(
        self,
        sequence_data: torch.Tensor,
        static_features: Optional[torch.Tensor] = None,
        sequence_lengths: Optional[torch.Tensor] = None
    ) -> torch.Tensor:
        """Forward pass through the model."""
        return self.model(sequence_data, static_features, sequence_lengths)
    
    def _get_loss_function(self) -> nn.Module:
        """Get loss function for LTV prediction."""
        # Use Huber loss for robustness to outliers
        return nn.SmoothL1Loss()
    
    def preprocess_sequences(
        self,
        purchase_sequences: List[np.ndarray],
        behavior_sequences: Optional[List[np.ndarray]] = None
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Preprocess variable-length sequences."""
        # Find max sequence length
        max_length = min(
            max(len(seq) for seq in purchase_sequences),
            ml_config.MAX_SEQUENCE_LENGTH
        )
        
        # Pad sequences
        padded_sequences = []
        sequence_lengths = []
        
        for seq in purchase_sequences:
            if len(seq) > max_length:
                seq = seq[-max_length:]  # Keep most recent
            
            seq_len = len(seq)
            if seq_len < max_length:
                # Pad with zeros
                padding = np.zeros((max_length - seq_len, seq.shape[1]))
                seq = np.vstack([padding, seq])
            
            padded_sequences.append(seq)
            sequence_lengths.append(seq_len)
        
        padded_sequences = np.array(padded_sequences)
        sequence_lengths = np.array(sequence_lengths)
        
        # Combine with behavior sequences if provided
        if behavior_sequences is not None:
            behavior_padded = []
            for i, seq in enumerate(behavior_sequences):
                if len(seq) > max_length:
                    seq = seq[-max_length:]
                
                seq_len = sequence_lengths[i]
                if len(seq) < max_length:
                    padding = np.zeros((max_length - len(seq), seq.shape[1]))
                    seq = np.vstack([padding, seq])
                
                behavior_padded.append(seq)
            
            behavior_padded = np.array(behavior_padded)
            # Concatenate purchase and behavior data
            padded_sequences = np.concatenate([padded_sequences, behavior_padded], axis=2)
        
        return padded_sequences, sequence_lengths
    
    def train(
        self,
        purchase_sequences: List[np.ndarray],
        ltv_values: np.ndarray,
        static_features: Optional[np.ndarray] = None,
        behavior_sequences: Optional[List[np.ndarray]] = None,
        val_purchase_sequences: Optional[List[np.ndarray]] = None,
        val_ltv_values: Optional[np.ndarray] = None,
        val_static_features: Optional[np.ndarray] = None,
        val_behavior_sequences: Optional[List[np.ndarray]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Train LTV prediction model."""
        # Preprocess sequences
        X_sequences, seq_lengths = self.preprocess_sequences(
            purchase_sequences, behavior_sequences
        )
        
        # Scale LTV values
        from sklearn.preprocessing import StandardScaler
        if self.value_scaler is None:
            self.value_scaler = StandardScaler()
            ltv_scaled = self.value_scaler.fit_transform(ltv_values.reshape(-1, 1))
        else:
            ltv_scaled = self.value_scaler.transform(ltv_values.reshape(-1, 1))
        
        # Scale static features if provided
        if static_features is not None:
            if self.scaler is None:
                self.scaler = StandardScaler()
                static_scaled = self.scaler.fit_transform(static_features)
            else:
                static_scaled = self.scaler.transform(static_features)
        else:
            static_scaled = None
        
        # Process validation data
        if val_purchase_sequences is not None:
            X_val_sequences, val_seq_lengths = self.preprocess_sequences(
                val_purchase_sequences, val_behavior_sequences
            )
            val_ltv_scaled = self.value_scaler.transform(val_ltv_values.reshape(-1, 1))
            
            if val_static_features is not None:
                val_static_scaled = self.scaler.transform(val_static_features)
            else:
                val_static_scaled = None
        
        # Build model if not already built
        if self.model is None:
            sequence_dim = X_sequences.shape[2]
            static_dim = static_scaled.shape[1] if static_scaled is not None else 0
            self.build_model(sequence_dim, static_dim)
        
        # Convert to tensors
        X_seq_tensor = torch.FloatTensor(X_sequences).to(self.device)
        seq_len_tensor = torch.LongTensor(seq_lengths).to(self.device)
        y_tensor = torch.FloatTensor(ltv_scaled).to(self.device)
        
        if static_scaled is not None:
            static_tensor = torch.FloatTensor(static_scaled).to(self.device)
        else:
            static_tensor = None
        
        # Move model to device
        self.model = self.model.to(self.device)
        
        # Training setup
        optimizer = torch.optim.Adam(self.model.parameters(), lr=ml_config.LEARNING_RATE)
        criterion = self._get_loss_function()
        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
            optimizer, mode='min', patience=5, factor=0.5
        )
        
        # Create data loader
        from torch.utils.data import TensorDataset, DataLoader
        
        if static_tensor is not None:
            dataset = TensorDataset(X_seq_tensor, seq_len_tensor, static_tensor, y_tensor)
        else:
            dataset = TensorDataset(X_seq_tensor, seq_len_tensor, y_tensor)
        
        train_loader = DataLoader(
            dataset,
            batch_size=ml_config.BATCH_SIZE,
            shuffle=True
        )
        
        # Training loop
        train_losses = []
        val_losses = []
        val_maes = []
        best_val_mae = float('inf')
        
        for epoch in range(ml_config.NUM_EPOCHS):
            # Training
            self.model.train()
            epoch_loss = 0
            
            for batch in train_loader:
                if static_tensor is not None:
                    batch_seq, batch_len, batch_static, batch_y = batch
                else:
                    batch_seq, batch_len, batch_y = batch
                    batch_static = None
                
                optimizer.zero_grad()
                outputs = self.model(batch_seq, batch_static, batch_len)
                loss = criterion(outputs, batch_y)
                loss.backward()
                
                # Gradient clipping
                torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
                
                optimizer.step()
                epoch_loss += loss.item()
            
            avg_train_loss = epoch_loss / len(train_loader)
            train_losses.append(avg_train_loss)
            
            # Validation
            if val_purchase_sequences is not None:
                self.model.eval()
                with torch.no_grad():
                    val_seq_tensor = torch.FloatTensor(X_val_sequences).to(self.device)
                    val_len_tensor = torch.LongTensor(val_seq_lengths).to(self.device)
                    val_y_tensor = torch.FloatTensor(val_ltv_scaled).to(self.device)
                    
                    if val_static_scaled is not None:
                        val_static_tensor = torch.FloatTensor(val_static_scaled).to(self.device)
                    else:
                        val_static_tensor = None
                    
                    val_outputs = self.model(val_seq_tensor, val_static_tensor, val_len_tensor)
                    val_loss = criterion(val_outputs, val_y_tensor)
                    val_losses.append(val_loss.item())
                    
                    # Calculate MAE in original scale
                    val_pred_original = self.value_scaler.inverse_transform(
                        val_outputs.cpu().numpy()
                    )
                    val_mae = mean_absolute_error(val_ltv_values, val_pred_original)
                    val_maes.append(val_mae)
                
                scheduler.step(val_loss)
                
                # Save best model
                if val_mae < best_val_mae:
                    best_val_mae = val_mae
                    self.save_checkpoint(epoch, optimizer, best_val_mae)
            
            if epoch % 10 == 0:
                log_msg = f"Epoch {epoch}: Train Loss = {avg_train_loss:.4f}"
                if val_purchase_sequences is not None:
                    log_msg += f", Val Loss = {val_loss.item():.4f}, Val MAE = ${val_mae:.2f}"
                logger.info(log_msg)
        
        self.is_trained = True
        self.training_metadata = {
            "epochs_trained": ml_config.NUM_EPOCHS,
            "final_train_loss": train_losses[-1],
            "final_val_loss": val_losses[-1] if val_losses else None,
            "best_val_mae": best_val_mae,
            "value_scale_mean": self.value_scaler.mean_[0],
            "value_scale_std": self.value_scaler.scale_[0]
        }
        
        return {
            "train_losses": train_losses,
            "val_losses": val_losses,
            "val_maes": val_maes,
            "best_val_mae": best_val_mae
        }
    
    def predict(
        self,
        purchase_sequences: List[np.ndarray],
        static_features: Optional[np.ndarray] = None,
        behavior_sequences: Optional[List[np.ndarray]] = None,
        return_confidence: bool = False
    ) -> Union[np.ndarray, Tuple[np.ndarray, np.ndarray]]:
        """Predict customer lifetime values."""
        self.model.eval()
        
        # Preprocess sequences
        X_sequences, seq_lengths = self.preprocess_sequences(
            purchase_sequences, behavior_sequences
        )
        
        # Scale static features
        if static_features is not None:
            static_scaled = self.scaler.transform(static_features)
            static_tensor = torch.FloatTensor(static_scaled).to(self.device)
        else:
            static_tensor = None
        
        # Convert to tensors
        X_seq_tensor = torch.FloatTensor(X_sequences).to(self.device)
        seq_len_tensor = torch.LongTensor(seq_lengths).to(self.device)
        
        # Make predictions
        with torch.no_grad():
            outputs = self.model(X_seq_tensor, static_tensor, seq_len_tensor)
            
            # Inverse transform to get actual LTV values
            ltv_predictions = self.value_scaler.inverse_transform(
                outputs.cpu().numpy()
            ).squeeze()
        
        if return_confidence:
            # Use dropout for uncertainty estimation
            self.model.train()
            predictions = []
            
            for _ in range(10):  # Multiple forward passes
                with torch.no_grad():
                    outputs = self.model(X_seq_tensor, static_tensor, seq_len_tensor)
                    pred = self.value_scaler.inverse_transform(outputs.cpu().numpy())
                    predictions.append(pred)
            
            predictions = np.array(predictions)
            confidence = np.std(predictions, axis=0).squeeze()
            
            return ltv_predictions, confidence
        
        return ltv_predictions
    
    def evaluate(
        self,
        purchase_sequences: List[np.ndarray],
        ltv_values: np.ndarray,
        static_features: Optional[np.ndarray] = None,
        behavior_sequences: Optional[List[np.ndarray]] = None,
        **kwargs
    ) -> Dict[str, float]:
        """Evaluate LTV model performance."""
        # Get predictions
        predictions = self.predict(
            purchase_sequences, static_features, behavior_sequences
        )
        
        # Calculate regression metrics
        metrics = {
            "mae": mean_absolute_error(ltv_values, predictions),
            "rmse": np.sqrt(mean_squared_error(ltv_values, predictions)),
            "r2": r2_score(ltv_values, predictions),
            "mape": np.mean(np.abs((ltv_values - predictions) / ltv_values)) * 100
        }
        
        # Business metrics
        metrics["median_absolute_error"] = np.median(np.abs(ltv_values - predictions))
        metrics["percentile_90_error"] = np.percentile(np.abs(ltv_values - predictions), 90)
        
        # Accuracy within thresholds
        for threshold in [10, 20, 50]:
            within_threshold = np.mean(np.abs(ltv_values - predictions) <= threshold)
            metrics[f"accuracy_within_${threshold}"] = within_threshold
        
        return metrics
    
    def save_checkpoint(self, epoch: int, optimizer: torch.optim.Optimizer, best_metric: float) -> None:
        """Save training checkpoint."""
        checkpoint_path = ml_config.CHECKPOINT_PATH / self.model_name / f"checkpoint_epoch_{epoch}.pt"
        checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        
        torch.save({
            'epoch': epoch,
            'model_state_dict': self.model.state_dict(),
            'optimizer_state_dict': optimizer.state_dict(),
            'best_metric': best_metric,
            'scaler': self.scaler,
            'value_scaler': self.value_scaler
        }, checkpoint_path)