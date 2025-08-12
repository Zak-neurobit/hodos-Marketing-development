"""
Budget Optimization Model
Reinforcement Learning model for optimal budget allocation across channels
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim
from torch.distributions import Categorical, Normal
import numpy as np
from typing import Dict, Any, List, Optional, Tuple, Union
import pandas as pd
from collections import deque
import gym
from gym import spaces
from loguru import logger
from datetime import datetime

from .base_model import NeuralNetworkBase
from ..config import ml_config, MODEL_ARCHITECTURES


class BudgetEnvironment(gym.Env):
    """Custom environment for budget optimization."""
    
    def __init__(
        self,
        channels: List[str],
        historical_data: pd.DataFrame,
        total_budget: float,
        lookback_days: int = 30
    ):
        super().__init__()
        
        self.channels = channels
        self.n_channels = len(channels)
        self.total_budget = total_budget
        self.historical_data = historical_data
        self.lookback_days = lookback_days
        
        # Action space: continuous allocation percentages for each channel
        self.action_space = spaces.Box(
            low=0.0,
            high=1.0,
            shape=(self.n_channels,),
            dtype=np.float32
        )
        
        # State space: historical performance metrics
        state_features = [
            'roi', 'ctr', 'conversion_rate', 'cost_per_acquisition',
            'spend_percentage', 'revenue_share', 'trend_7d', 'trend_30d'
        ]
        self.state_dim = len(state_features) * self.n_channels
        
        self.observation_space = spaces.Box(
            low=-np.inf,
            high=np.inf,
            shape=(self.state_dim,),
            dtype=np.float32
        )
        
        self.current_step = 0
        self.max_steps = 30  # 30 days optimization horizon
        self.state = None
        self.reset()
    
    def reset(self) -> np.ndarray:
        """Reset environment to initial state."""
        self.current_step = 0
        self.state = self._get_initial_state()
        return self.state
    
    def step(self, action: np.ndarray) -> Tuple[np.ndarray, float, bool, Dict]:
        """Execute budget allocation and return results."""
        # Normalize action to ensure sum equals 1
        action = np.clip(action, 0.01, 1.0)  # Minimum 1% per channel
        action = action / action.sum()
        
        # Allocate budget
        channel_budgets = action * self.total_budget
        
        # Simulate performance based on historical data
        performance = self._simulate_performance(channel_budgets)
        
        # Calculate reward
        reward = self._calculate_reward(performance, action)
        
        # Update state
        self.state = self._update_state(performance, action)
        
        # Check if done
        self.current_step += 1
        done = self.current_step >= self.max_steps
        
        info = {
            'channel_budgets': channel_budgets,
            'performance': performance,
            'total_revenue': performance['revenue'].sum(),
            'total_roi': performance['revenue'].sum() / self.total_budget
        }
        
        return self.state, reward, done, info
    
    def _get_initial_state(self) -> np.ndarray:
        """Get initial state from historical data."""
        # Calculate historical metrics for each channel
        state_features = []
        
        for channel in self.channels:
            channel_data = self.historical_data[
                self.historical_data['channel'] == channel
            ].tail(self.lookback_days)
            
            if len(channel_data) > 0:
                features = [
                    channel_data['roi'].mean(),
                    channel_data['ctr'].mean(),
                    channel_data['conversion_rate'].mean(),
                    channel_data['cpa'].mean(),
                    channel_data['spend'].sum() / self.historical_data['spend'].sum(),
                    channel_data['revenue'].sum() / self.historical_data['revenue'].sum(),
                    channel_data.tail(7)['roi'].mean() / channel_data['roi'].mean(),  # 7d trend
                    channel_data['roi'].mean() / channel_data.head(30)['roi'].mean()  # 30d trend
                ]
            else:
                features = [1.0, 0.05, 0.02, 50.0, 1/self.n_channels, 1/self.n_channels, 1.0, 1.0]
            
            state_features.extend(features)
        
        return np.array(state_features, dtype=np.float32)
    
    def _simulate_performance(self, channel_budgets: np.ndarray) -> pd.DataFrame:
        """Simulate channel performance based on budget allocation."""
        performance_data = []
        
        for i, (channel, budget) in enumerate(zip(self.channels, channel_budgets)):
            # Get historical performance curve
            hist_data = self.historical_data[
                self.historical_data['channel'] == channel
            ]
            
            if len(hist_data) > 0:
                # Fit performance curve (diminishing returns)
                avg_roi = hist_data['roi'].mean()
                saturation_point = hist_data['spend'].quantile(0.9)
                
                # Simulate with diminishing returns
                efficiency = 1 / (1 + (budget / saturation_point) ** 2)
                simulated_roi = avg_roi * efficiency * (1 + np.random.normal(0, 0.1))
                
                # Other metrics
                base_ctr = hist_data['ctr'].mean()
                base_cvr = hist_data['conversion_rate'].mean()
                
                impressions = budget / (base_ctr * 0.5)  # Simplified CPM model
                clicks = impressions * base_ctr * efficiency
                conversions = clicks * base_cvr * efficiency
                revenue = conversions * hist_data['avg_order_value'].mean()
                
            else:
                # Default performance for new channels
                impressions = budget / 0.05
                clicks = impressions * 0.05
                conversions = clicks * 0.02
                revenue = conversions * 100
                simulated_roi = revenue / budget if budget > 0 else 0
            
            performance_data.append({
                'channel': channel,
                'budget': budget,
                'impressions': impressions,
                'clicks': clicks,
                'conversions': conversions,
                'revenue': revenue,
                'roi': simulated_roi,
                'ctr': clicks / impressions if impressions > 0 else 0,
                'conversion_rate': conversions / clicks if clicks > 0 else 0,
                'cpa': budget / conversions if conversions > 0 else budget
            })
        
        return pd.DataFrame(performance_data)
    
    def _calculate_reward(self, performance: pd.DataFrame, action: np.ndarray) -> float:
        """Calculate reward based on performance metrics."""
        # Primary objective: maximize total revenue
        total_revenue = performance['revenue'].sum()
        total_roi = total_revenue / self.total_budget
        
        # Secondary objectives
        # Penalize over-concentration
        concentration_penalty = -0.1 * np.sum(action ** 2)
        
        # Reward efficiency (low CPA)
        avg_cpa = performance['budget'].sum() / performance['conversions'].sum()
        efficiency_bonus = 0.05 * (100 / avg_cpa) if avg_cpa > 0 else 0
        
        # Combine rewards
        reward = total_roi + concentration_penalty + efficiency_bonus
        
        return float(reward)
    
    def _update_state(self, performance: pd.DataFrame, action: np.ndarray) -> np.ndarray:
        """Update state based on new performance data."""
        # Similar to initial state but with new performance data
        state_features = []
        
        for i, channel in enumerate(self.channels):
            channel_perf = performance[performance['channel'] == channel].iloc[0]
            
            # Get historical data for trends
            hist_data = self.historical_data[
                self.historical_data['channel'] == channel
            ].tail(self.lookback_days - 1)
            
            # Combine historical with new performance
            combined_roi = np.append(hist_data['roi'].values, channel_perf['roi'])
            
            features = [
                channel_perf['roi'],
                channel_perf['ctr'],
                channel_perf['conversion_rate'],
                channel_perf['cpa'],
                action[i],  # Current spend percentage
                channel_perf['revenue'] / performance['revenue'].sum(),
                np.mean(combined_roi[-7:]) / np.mean(combined_roi),  # 7d trend
                channel_perf['roi'] / np.mean(combined_roi)  # Current vs historical
            ]
            
            state_features.extend(features)
        
        return np.array(state_features, dtype=np.float32)


class PolicyNetwork(nn.Module):
    """Actor network for PPO."""
    
    def __init__(self, state_dim: int, action_dim: int, hidden_dims: List[int]):
        super().__init__()
        
        layers = []
        prev_dim = state_dim
        
        for hidden_dim in hidden_dims:
            layers.extend([
                nn.Linear(prev_dim, hidden_dim),
                nn.LayerNorm(hidden_dim),
                nn.ReLU(),
                nn.Dropout(0.1)
            ])
            prev_dim = hidden_dim
        
        self.shared_layers = nn.Sequential(*layers)
        
        # Mean and std for continuous actions
        self.mean_layer = nn.Linear(hidden_dims[-1], action_dim)
        self.log_std_layer = nn.Linear(hidden_dims[-1], action_dim)
    
    def forward(self, state: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        features = self.shared_layers(state)
        mean = torch.sigmoid(self.mean_layer(features))  # Ensure [0, 1] range
        log_std = self.log_std_layer(features)
        log_std = torch.clamp(log_std, -2, 0)  # Limit std deviation
        
        return mean, log_std.exp()


class ValueNetwork(nn.Module):
    """Critic network for PPO."""
    
    def __init__(self, state_dim: int, hidden_dims: List[int]):
        super().__init__()
        
        layers = []
        prev_dim = state_dim
        
        for hidden_dim in hidden_dims:
            layers.extend([
                nn.Linear(prev_dim, hidden_dim),
                nn.LayerNorm(hidden_dim),
                nn.ReLU(),
                nn.Dropout(0.1)
            ])
            prev_dim = hidden_dim
        
        layers.append(nn.Linear(hidden_dims[-1], 1))
        
        self.network = nn.Sequential(*layers)
    
    def forward(self, state: torch.Tensor) -> torch.Tensor:
        return self.network(state)


class BudgetOptimizer(NeuralNetworkBase):
    """Reinforcement Learning model for budget optimization using PPO."""
    
    def __init__(self):
        super().__init__(
            model_name="budget_optimizer",
            model_version=ml_config.BUDGET_OPTIMIZER_VERSION
        )
        self.policy_net = None
        self.value_net = None
        self.env = None
    
    def build_model(self, state_dim: int, action_dim: int, **kwargs) -> None:
        """Build PPO model architecture."""
        config = MODEL_ARCHITECTURES["budget_optimizer"]
        
        self.policy_net = PolicyNetwork(
            state_dim=state_dim,
            action_dim=action_dim,
            hidden_dims=config["hidden_dims"]
        )
        
        self.value_net = ValueNetwork(
            state_dim=state_dim,
            hidden_dims=config["hidden_dims"]
        )
        
        # Combine for parent class compatibility
        self.model = nn.ModuleDict({
            'policy': self.policy_net,
            'value': self.value_net
        })
    
    def forward(self, state: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """Forward pass through both networks."""
        mean, std = self.policy_net(state)
        value = self.value_net(state)
        return mean, std, value
    
    def _get_loss_function(self) -> nn.Module:
        """PPO doesn't use a single loss function."""
        return nn.MSELoss()  # Placeholder
    
    def train(
        self,
        channels: List[str],
        historical_data: pd.DataFrame,
        total_budget: float,
        n_episodes: int = 1000,
        **kwargs
    ) -> Dict[str, Any]:
        """Train budget optimizer using PPO."""
        # Create environment
        self.env = BudgetEnvironment(channels, historical_data, total_budget)
        
        # Build model if not already built
        if self.model is None:
            self.build_model(
                state_dim=self.env.state_dim,
                action_dim=self.env.n_channels
            )
        
        # Move to device
        self.model = self.model.to(self.device)
        
        # Optimizers
        policy_optimizer = optim.Adam(
            self.policy_net.parameters(),
            lr=MODEL_ARCHITECTURES["budget_optimizer"]["learning_rate"]
        )
        value_optimizer = optim.Adam(
            self.value_net.parameters(),
            lr=MODEL_ARCHITECTURES["budget_optimizer"]["learning_rate"]
        )
        
        # Training parameters
        gamma = MODEL_ARCHITECTURES["budget_optimizer"]["gamma"]
        eps_clip = 0.2
        k_epochs = 4
        
        # Storage for episodes
        memory = []
        episode_rewards = []
        
        for episode in range(n_episodes):
            state = self.env.reset()
            episode_memory = []
            episode_reward = 0
            
            # Collect trajectory
            for t in range(self.env.max_steps):
                state_tensor = torch.FloatTensor(state).unsqueeze(0).to(self.device)
                
                with torch.no_grad():
                    mean, std, value = self.forward(state_tensor)
                    dist = Normal(mean, std)
                    action = dist.sample()
                    action = torch.clamp(action, 0.01, 1.0)  # Ensure valid range
                    action = action / action.sum()  # Normalize
                    log_prob = dist.log_prob(action).sum()
                
                # Execute action
                action_np = action.squeeze().cpu().numpy()
                next_state, reward, done, info = self.env.step(action_np)
                
                episode_memory.append({
                    'state': state,
                    'action': action_np,
                    'reward': reward,
                    'log_prob': log_prob.item(),
                    'value': value.item()
                })
                
                episode_reward += reward
                state = next_state
                
                if done:
                    break
            
            # Calculate returns and advantages
            returns = []
            advantages = []
            G = 0
            
            for t in reversed(range(len(episode_memory))):
                G = episode_memory[t]['reward'] + gamma * G
                returns.insert(0, G)
                
                if t < len(episode_memory) - 1:
                    advantage = (
                        episode_memory[t]['reward'] +
                        gamma * episode_memory[t+1]['value'] -
                        episode_memory[t]['value']
                    )
                else:
                    advantage = episode_memory[t]['reward'] - episode_memory[t]['value']
                
                advantages.insert(0, advantage)
            
            # Add to memory
            for t, (ret, adv) in enumerate(zip(returns, advantages)):
                episode_memory[t]['return'] = ret
                episode_memory[t]['advantage'] = adv
                memory.append(episode_memory[t])
            
            episode_rewards.append(episode_reward)
            
            # Update policy every 10 episodes
            if (episode + 1) % 10 == 0 and len(memory) > 64:
                # Convert to tensors
                states = torch.FloatTensor([m['state'] for m in memory]).to(self.device)
                actions = torch.FloatTensor([m['action'] for m in memory]).to(self.device)
                old_log_probs = torch.FloatTensor([m['log_prob'] for m in memory]).to(self.device)
                returns_tensor = torch.FloatTensor([m['return'] for m in memory]).to(self.device)
                advantages_tensor = torch.FloatTensor([m['advantage'] for m in memory]).to(self.device)
                
                # Normalize advantages
                advantages_tensor = (advantages_tensor - advantages_tensor.mean()) / (advantages_tensor.std() + 1e-8)
                
                # PPO update
                for _ in range(k_epochs):
                    # Get current policy
                    mean, std, values = self.forward(states)
                    dist = Normal(mean, std)
                    log_probs = dist.log_prob(actions).sum(dim=1)
                    
                    # Calculate ratio
                    ratio = torch.exp(log_probs - old_log_probs)
                    
                    # Clipped surrogate loss
                    surr1 = ratio * advantages_tensor
                    surr2 = torch.clamp(ratio, 1 - eps_clip, 1 + eps_clip) * advantages_tensor
                    policy_loss = -torch.min(surr1, surr2).mean()
                    
                    # Value loss
                    value_loss = F.mse_loss(values.squeeze(), returns_tensor)
                    
                    # Update policy
                    policy_optimizer.zero_grad()
                    policy_loss.backward()
                    torch.nn.utils.clip_grad_norm_(self.policy_net.parameters(), 0.5)
                    policy_optimizer.step()
                    
                    # Update value
                    value_optimizer.zero_grad()
                    value_loss.backward()
                    torch.nn.utils.clip_grad_norm_(self.value_net.parameters(), 0.5)
                    value_optimizer.step()
                
                # Clear memory
                memory = memory[-100:]  # Keep last 100 for next update
            
            if episode % 100 == 0:
                avg_reward = np.mean(episode_rewards[-100:])
                logger.info(f"Episode {episode}: Avg Reward = {avg_reward:.4f}")
        
        self.is_trained = True
        self.training_metadata = {
            "n_episodes": n_episodes,
            "final_avg_reward": np.mean(episode_rewards[-100:]),
            "channels": channels,
            "total_budget": total_budget
        }
        
        return {
            "episode_rewards": episode_rewards,
            "final_policy": self.get_optimal_allocation(historical_data, total_budget)
        }
    
    def get_optimal_allocation(
        self,
        historical_data: pd.DataFrame,
        total_budget: float,
        n_simulations: int = 100
    ) -> Dict[str, Any]:
        """Get optimal budget allocation using trained policy."""
        self.model.eval()
        
        # Get initial state
        state = self.env._get_initial_state()
        state_tensor = torch.FloatTensor(state).unsqueeze(0).to(self.device)
        
        # Run multiple simulations to get average policy
        allocations = []
        
        for _ in range(n_simulations):
            with torch.no_grad():
                mean, std, _ = self.forward(state_tensor)
                dist = Normal(mean, std)
                action = dist.sample()
                action = torch.clamp(action, 0.01, 1.0)
                action = action / action.sum()
            
            allocations.append(action.squeeze().cpu().numpy())
        
        # Average allocation
        avg_allocation = np.mean(allocations, axis=0)
        std_allocation = np.std(allocations, axis=0)
        
        # Create allocation dictionary
        allocation_dict = {}
        for i, channel in enumerate(self.env.channels):
            allocation_dict[channel] = {
                'percentage': float(avg_allocation[i]),
                'budget': float(avg_allocation[i] * total_budget),
                'confidence': float(1 - std_allocation[i])  # Lower std = higher confidence
            }
        
        # Simulate expected performance
        channel_budgets = avg_allocation * total_budget
        expected_performance = self.env._simulate_performance(channel_budgets)
        
        return {
            'allocations': allocation_dict,
            'expected_total_revenue': float(expected_performance['revenue'].sum()),
            'expected_total_roi': float(expected_performance['revenue'].sum() / total_budget),
            'expected_total_conversions': int(expected_performance['conversions'].sum())
        }
    
    def predict(
        self,
        current_performance: pd.DataFrame,
        total_budget: float,
        channels: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Predict optimal budget allocation for given performance data."""
        if channels is None:
            channels = current_performance['channel'].unique().tolist()
        
        # Create temporary environment
        temp_env = BudgetEnvironment(channels, current_performance, total_budget)
        state = temp_env._get_initial_state()
        
        return self.get_optimal_allocation(current_performance, total_budget)
    
    def evaluate(
        self,
        test_data: pd.DataFrame,
        budget_history: pd.DataFrame,
        **kwargs
    ) -> Dict[str, float]:
        """Evaluate budget optimizer performance."""
        # Compare optimal allocation vs historical allocation
        metrics = {}
        
        # Get optimal allocation
        optimal = self.get_optimal_allocation(test_data, budget_history['budget'].sum())
        
        # Calculate actual historical performance
        actual_roi = test_data['revenue'].sum() / test_data['spend'].sum()
        
        # Expected performance with optimal allocation
        expected_roi = optimal['expected_total_roi']
        
        metrics['actual_roi'] = float(actual_roi)
        metrics['expected_roi'] = float(expected_roi)
        metrics['roi_improvement'] = float((expected_roi - actual_roi) / actual_roi * 100)
        metrics['expected_revenue_increase'] = float(
            optimal['expected_total_revenue'] - test_data['revenue'].sum()
        )
        
        return metrics