"""
Advanced Agent Analytics and Performance Scoring System
Provides deep insights into agent performance and optimization opportunities
"""

from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, UTC, timedelta
from enum import Enum
import numpy as np
import pandas as pd
from collections import defaultdict, deque
import logging
import json
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
import asyncio

logger = logging.getLogger(__name__)


class PerformanceMetric(Enum):
    """Performance metrics we track"""
    RESPONSE_TIME = "response_time"
    ACCURACY = "accuracy"
    COST_EFFICIENCY = "cost_efficiency"
    CUSTOMER_SATISFACTION = "customer_satisfaction"
    REVENUE_IMPACT = "revenue_impact"
    ERROR_RATE = "error_rate"
    UTILIZATION = "utilization"
    LEARNING_RATE = "learning_rate"


@dataclass
class AgentPerformanceProfile:
    """Comprehensive performance profile for an agent"""
    agent_id: str
    agent_type: str
    capabilities: List[str]
    
    # Performance metrics
    avg_response_time_ms: float = 0.0
    accuracy_score: float = 100.0
    cost_per_task: float = 0.0
    revenue_per_task: float = 0.0
    error_rate: float = 0.0
    utilization_rate: float = 0.0
    
    # Historical data
    performance_history: deque = field(default_factory=lambda: deque(maxlen=1000))
    task_history: deque = field(default_factory=lambda: deque(maxlen=1000))
    
    # Learning metrics
    improvement_rate: float = 0.0
    adaptation_speed: float = 0.0
    
    # Comparative metrics
    percentile_rank: float = 50.0
    competitive_advantage: float = 0.0
    
    # Predictions
    predicted_performance_30d: float = 0.0
    optimization_potential: float = 0.0
    
    def calculate_overall_score(self) -> float:
        """Calculate overall performance score"""
        weights = {
            "accuracy": 0.25,
            "speed": 0.20,
            "cost": 0.20,
            "revenue": 0.20,
            "reliability": 0.15
        }
        
        # Normalize metrics to 0-100 scale
        speed_score = max(0, 100 - (self.avg_response_time_ms / 100))  # 100ms = 100 score
        cost_score = max(0, 100 - self.cost_per_task)  # Lower cost = higher score
        revenue_score = min(100, self.revenue_per_task * 10)  # $10 = 100 score
        reliability_score = max(0, 100 - self.error_rate)
        
        overall = (
            self.accuracy_score * weights["accuracy"] +
            speed_score * weights["speed"] +
            cost_score * weights["cost"] +
            revenue_score * weights["revenue"] +
            reliability_score * weights["reliability"]
        )
        
        return min(100, overall)


class AgentAnalytics:
    """
    Advanced analytics system for agent performance
    Uses machine learning to predict and optimize agent performance
    """
    
    def __init__(self):
        self.agent_profiles: Dict[str, AgentPerformanceProfile] = {}
        self.performance_model = self._initialize_ml_model()
        self.benchmark_data = self._load_benchmarks()
        self.optimization_queue = asyncio.Queue()
        self.analytics_cache = {}
        self._running = False
    
    def _initialize_ml_model(self) -> RandomForestRegressor:
        """Initialize ML model for performance prediction"""
        return RandomForestRegressor(
            n_estimators=100,
            max_depth=10,
            random_state=42
        )
    
    def _load_benchmarks(self) -> Dict[str, float]:
        """Load industry benchmark data"""
        return {
            "avg_response_time": 500,  # ms
            "min_accuracy": 85,  # percentage
            "max_cost_per_task": 1.0,  # dollars
            "min_revenue_per_task": 5.0,  # dollars
            "max_error_rate": 5,  # percentage
        }
    
    async def track_agent_performance(
        self,
        agent_id: str,
        agent_type: str,
        task_type: str,
        metrics: Dict[str, Any]
    ):
        """Track agent performance for a task"""
        # Get or create profile
        if agent_id not in self.agent_profiles:
            self.agent_profiles[agent_id] = AgentPerformanceProfile(
                agent_id=agent_id,
                agent_type=agent_type,
                capabilities=self._determine_capabilities(agent_type)
            )
        
        profile = self.agent_profiles[agent_id]
        
        # Update metrics
        self._update_profile_metrics(profile, metrics)
        
        # Store in history
        profile.performance_history.append({
            "timestamp": datetime.now(UTC).isoformat(),
            "task_type": task_type,
            "metrics": metrics
        })
        
        profile.task_history.append({
            "timestamp": datetime.now(UTC).isoformat(),
            "task_type": task_type,
            "success": metrics.get("success", False)
        })
        
        # Calculate advanced metrics
        profile.improvement_rate = self._calculate_improvement_rate(profile)
        profile.adaptation_speed = self._calculate_adaptation_speed(profile)
        profile.percentile_rank = self._calculate_percentile_rank(profile)
        profile.competitive_advantage = self._calculate_competitive_advantage(profile)
        
        # Predict future performance
        if len(profile.performance_history) >= 10:
            profile.predicted_performance_30d = await self._predict_performance(profile)
            profile.optimization_potential = self._calculate_optimization_potential(profile)
        
        # Queue for optimization if needed
        if profile.optimization_potential > 20:
            await self.optimization_queue.put({
                "agent_id": agent_id,
                "optimization_potential": profile.optimization_potential
            })
    
    def _update_profile_metrics(
        self,
        profile: AgentPerformanceProfile,
        metrics: Dict[str, Any]
    ):
        """Update profile with new metrics"""
        # Update response time
        new_response_time = metrics.get("response_time_ms", 0)
        profile.avg_response_time_ms = (
            profile.avg_response_time_ms * 0.9 + new_response_time * 0.1
        )
        
        # Update accuracy
        if "accuracy" in metrics:
            profile.accuracy_score = (
                profile.accuracy_score * 0.9 + metrics["accuracy"] * 0.1
            )
        
        # Update costs and revenue
        profile.cost_per_task = (
            profile.cost_per_task * 0.9 + metrics.get("cost", 0) * 0.1
        )
        profile.revenue_per_task = (
            profile.revenue_per_task * 0.9 + metrics.get("revenue", 0) * 0.1
        )
        
        # Update error rate
        if metrics.get("error"):
            profile.error_rate = min(100, profile.error_rate + 0.1)
        else:
            profile.error_rate = max(0, profile.error_rate * 0.99)
        
        # Update utilization
        profile.utilization_rate = metrics.get("utilization", 50)
    
    def _calculate_improvement_rate(self, profile: AgentPerformanceProfile) -> float:
        """Calculate rate of improvement over time"""
        if len(profile.performance_history) < 20:
            return 0.0
        
        # Get scores over time
        scores = []
        for entry in list(profile.performance_history)[-20:]:
            metrics = entry["metrics"]
            score = self._calculate_task_score(metrics)
            scores.append(score)
        
        # Calculate trend
        if len(scores) >= 2:
            x = np.arange(len(scores))
            slope = np.polyfit(x, scores, 1)[0]
            return min(100, max(-100, slope * 100))
        
        return 0.0
    
    def _calculate_adaptation_speed(self, profile: AgentPerformanceProfile) -> float:
        """Calculate how quickly agent adapts to new tasks"""
        if len(profile.task_history) < 10:
            return 50.0
        
        # Check task variety
        recent_tasks = list(profile.task_history)[-10:]
        task_types = set(t["task_type"] for t in recent_tasks)
        
        # More variety = better adaptation
        variety_score = len(task_types) / 10 * 100
        
        # Check success rate on new tasks
        success_rate = sum(1 for t in recent_tasks if t["success"]) / len(recent_tasks) * 100
        
        return (variety_score + success_rate) / 2
    
    def _calculate_percentile_rank(self, profile: AgentPerformanceProfile) -> float:
        """Calculate percentile rank among all agents"""
        if len(self.agent_profiles) <= 1:
            return 50.0
        
        # Get all scores
        all_scores = []
        for p in self.agent_profiles.values():
            all_scores.append(p.calculate_overall_score())
        
        # Calculate percentile
        profile_score = profile.calculate_overall_score()
        below = sum(1 for s in all_scores if s < profile_score)
        percentile = (below / len(all_scores)) * 100
        
        return percentile
    
    def _calculate_competitive_advantage(self, profile: AgentPerformanceProfile) -> float:
        """Calculate competitive advantage vs benchmarks"""
        advantages = []
        
        # Response time advantage
        if profile.avg_response_time_ms < self.benchmark_data["avg_response_time"]:
            time_advantage = (
                (self.benchmark_data["avg_response_time"] - profile.avg_response_time_ms)
                / self.benchmark_data["avg_response_time"] * 100
            )
            advantages.append(time_advantage)
        
        # Accuracy advantage
        if profile.accuracy_score > self.benchmark_data["min_accuracy"]:
            accuracy_advantage = profile.accuracy_score - self.benchmark_data["min_accuracy"]
            advantages.append(accuracy_advantage)
        
        # Cost advantage
        if profile.cost_per_task < self.benchmark_data["max_cost_per_task"]:
            cost_advantage = (
                (self.benchmark_data["max_cost_per_task"] - profile.cost_per_task)
                / self.benchmark_data["max_cost_per_task"] * 100
            )
            advantages.append(cost_advantage)
        
        # Revenue advantage
        if profile.revenue_per_task > self.benchmark_data["min_revenue_per_task"]:
            revenue_advantage = (
                (profile.revenue_per_task - self.benchmark_data["min_revenue_per_task"])
                / self.benchmark_data["min_revenue_per_task"] * 100
            )
            advantages.append(revenue_advantage)
        
        return np.mean(advantages) if advantages else 0.0
    
    async def _predict_performance(self, profile: AgentPerformanceProfile) -> float:
        """Predict performance 30 days into the future"""
        # Prepare features
        features = []
        for entry in list(profile.performance_history)[-50:]:
            metrics = entry["metrics"]
            features.append([
                metrics.get("response_time_ms", 0),
                metrics.get("accuracy", 0),
                metrics.get("cost", 0),
                metrics.get("revenue", 0),
                1 if metrics.get("error") else 0
            ])
        
        if len(features) < 10:
            return profile.calculate_overall_score()
        
        # Create training data
        X = np.array(features[:-1])
        y = [self._calculate_task_score(entry["metrics"]) 
             for entry in list(profile.performance_history)[-49:]]
        
        # Train model
        try:
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)
            self.performance_model.fit(X_scaled, y)
            
            # Predict next 30 days (simplified: use last known features)
            last_features = features[-1]
            last_scaled = scaler.transform([last_features])
            predicted_score = self.performance_model.predict(last_scaled)[0]
            
            return min(100, max(0, predicted_score))
            
        except Exception as e:
            logger.error(f"Prediction failed: {e}")
            return profile.calculate_overall_score()
    
    def _calculate_optimization_potential(self, profile: AgentPerformanceProfile) -> float:
        """Calculate potential for optimization"""
        current_score = profile.calculate_overall_score()
        
        # Check against theoretical maximum
        max_possible = 100.0
        
        # Check against best performing agent
        best_score = max(
            (p.calculate_overall_score() for p in self.agent_profiles.values()),
            default=current_score
        )
        
        # Calculate potential
        potential_vs_max = max_possible - current_score
        potential_vs_best = max(0, best_score - current_score)
        
        # Weight both factors
        optimization_potential = (potential_vs_max * 0.4 + potential_vs_best * 0.6)
        
        return min(100, optimization_potential)
    
    def _calculate_task_score(self, metrics: Dict[str, Any]) -> float:
        """Calculate score for a single task"""
        score = 50.0
        
        # Response time impact
        response_time = metrics.get("response_time_ms", 500)
        if response_time < 100:
            score += 20
        elif response_time < 500:
            score += 10
        elif response_time > 1000:
            score -= 10
        
        # Accuracy impact
        accuracy = metrics.get("accuracy", 50)
        score += (accuracy - 50) * 0.5
        
        # Revenue impact
        revenue = metrics.get("revenue", 0)
        cost = metrics.get("cost", 0)
        if cost > 0:
            roi = (revenue - cost) / cost
            score += min(20, roi * 10)
        
        # Error impact
        if metrics.get("error"):
            score -= 20
        
        return max(0, min(100, score))
    
    def _determine_capabilities(self, agent_type: str) -> List[str]:
        """Determine agent capabilities from type"""
        capability_map = {
            "marketing": ["campaign_management", "content_creation", "analytics"],
            "sales": ["lead_generation", "pipeline_management", "closing"],
            "support": ["customer_service", "issue_resolution", "retention"],
            "analytics": ["data_analysis", "reporting", "insights"],
            "automation": ["workflow", "integration", "optimization"]
        }
        
        for key, capabilities in capability_map.items():
            if key in agent_type.lower():
                return capabilities
        
        return ["general"]
    
    async def get_analytics_dashboard(self) -> Dict[str, Any]:
        """Get comprehensive analytics dashboard data"""
        if not self.agent_profiles:
            return {"status": "no_data"}
        
        # Calculate system-wide metrics
        total_agents = len(self.agent_profiles)
        avg_score = np.mean([p.calculate_overall_score() for p in self.agent_profiles.values()])
        
        # Find top performers
        top_agents = sorted(
            self.agent_profiles.values(),
            key=lambda p: p.calculate_overall_score(),
            reverse=True
        )[:5]
        
        # Find agents needing attention
        bottom_agents = sorted(
            self.agent_profiles.values(),
            key=lambda p: p.calculate_overall_score()
        )[:5]
        
        # Calculate trends
        improving_agents = [
            p for p in self.agent_profiles.values()
            if p.improvement_rate > 5
        ]
        
        declining_agents = [
            p for p in self.agent_profiles.values()
            if p.improvement_rate < -5
        ]
        
        return {
            "timestamp": datetime.now(UTC).isoformat(),
            "system_metrics": {
                "total_agents": total_agents,
                "average_score": avg_score,
                "system_health": self._determine_system_health(avg_score),
                "total_tasks_processed": sum(
                    len(p.task_history) for p in self.agent_profiles.values()
                ),
                "total_revenue": sum(
                    p.revenue_per_task * len(p.task_history)
                    for p in self.agent_profiles.values()
                ),
                "total_cost": sum(
                    p.cost_per_task * len(p.task_history)
                    for p in self.agent_profiles.values()
                )
            },
            "top_performers": [
                {
                    "agent_id": p.agent_id,
                    "agent_type": p.agent_type,
                    "score": p.calculate_overall_score(),
                    "competitive_advantage": p.competitive_advantage
                }
                for p in top_agents
            ],
            "needs_attention": [
                {
                    "agent_id": p.agent_id,
                    "agent_type": p.agent_type,
                    "score": p.calculate_overall_score(),
                    "optimization_potential": p.optimization_potential
                }
                for p in bottom_agents
            ],
            "trends": {
                "improving_count": len(improving_agents),
                "declining_count": len(declining_agents),
                "stable_count": total_agents - len(improving_agents) - len(declining_agents)
            },
            "predictions": {
                "avg_performance_30d": np.mean([
                    p.predicted_performance_30d
                    for p in self.agent_profiles.values()
                    if p.predicted_performance_30d > 0
                ]),
                "optimization_opportunities": len([
                    p for p in self.agent_profiles.values()
                    if p.optimization_potential > 20
                ])
            }
        }
    
    def _determine_system_health(self, avg_score: float) -> str:
        """Determine overall system health"""
        if avg_score >= 90:
            return "excellent"
        elif avg_score >= 80:
            return "good"
        elif avg_score >= 70:
            return "fair"
        elif avg_score >= 60:
            return "poor"
        else:
            return "critical"
    
    async def get_agent_recommendations(self, agent_id: str) -> Dict[str, Any]:
        """Get optimization recommendations for an agent"""
        if agent_id not in self.agent_profiles:
            return {"error": "Agent not found"}
        
        profile = self.agent_profiles[agent_id]
        recommendations = []
        
        # Response time recommendations
        if profile.avg_response_time_ms > self.benchmark_data["avg_response_time"]:
            recommendations.append({
                "type": "performance",
                "priority": "high",
                "recommendation": "Optimize response time",
                "details": f"Current: {profile.avg_response_time_ms:.0f}ms, Target: {self.benchmark_data['avg_response_time']}ms",
                "expected_impact": "+15% performance"
            })
        
        # Accuracy recommendations
        if profile.accuracy_score < self.benchmark_data["min_accuracy"]:
            recommendations.append({
                "type": "quality",
                "priority": "critical",
                "recommendation": "Improve accuracy",
                "details": f"Current: {profile.accuracy_score:.1f}%, Target: {self.benchmark_data['min_accuracy']}%",
                "expected_impact": "+20% customer satisfaction"
            })
        
        # Cost optimization
        if profile.cost_per_task > self.benchmark_data["max_cost_per_task"]:
            recommendations.append({
                "type": "cost",
                "priority": "medium",
                "recommendation": "Reduce operational costs",
                "details": f"Current: ${profile.cost_per_task:.2f}, Target: ${self.benchmark_data['max_cost_per_task']:.2f}",
                "expected_impact": f"${(profile.cost_per_task - self.benchmark_data['max_cost_per_task']) * 1000:.0f}/month savings"
            })
        
        # Revenue optimization
        if profile.revenue_per_task < self.benchmark_data["min_revenue_per_task"]:
            recommendations.append({
                "type": "revenue",
                "priority": "high",
                "recommendation": "Increase revenue generation",
                "details": f"Current: ${profile.revenue_per_task:.2f}, Target: ${self.benchmark_data['min_revenue_per_task']:.2f}",
                "expected_impact": f"${(self.benchmark_data['min_revenue_per_task'] - profile.revenue_per_task) * 1000:.0f}/month additional revenue"
            })
        
        # Learning recommendations
        if profile.improvement_rate < 0:
            recommendations.append({
                "type": "learning",
                "priority": "medium",
                "recommendation": "Enable continuous learning",
                "details": "Agent performance is declining, enable adaptive learning",
                "expected_impact": "+10% monthly improvement"
            })
        
        return {
            "agent_id": agent_id,
            "current_score": profile.calculate_overall_score(),
            "optimization_potential": profile.optimization_potential,
            "recommendations": recommendations,
            "predicted_impact": sum(
                float(r["expected_impact"].split("%")[0].replace("+", ""))
                for r in recommendations
                if "%" in r["expected_impact"]
            )
        }
    
    async def export_analytics_report(self) -> Dict[str, Any]:
        """Export comprehensive analytics report"""
        report = {
            "generated_at": datetime.now(UTC).isoformat(),
            "executive_summary": await self._generate_executive_summary(),
            "agent_profiles": [
                {
                    "agent_id": p.agent_id,
                    "agent_type": p.agent_type,
                    "overall_score": p.calculate_overall_score(),
                    "metrics": {
                        "response_time_ms": p.avg_response_time_ms,
                        "accuracy": p.accuracy_score,
                        "cost_per_task": p.cost_per_task,
                        "revenue_per_task": p.revenue_per_task,
                        "error_rate": p.error_rate,
                        "utilization": p.utilization_rate
                    },
                    "trends": {
                        "improvement_rate": p.improvement_rate,
                        "adaptation_speed": p.adaptation_speed
                    },
                    "competitive_position": {
                        "percentile_rank": p.percentile_rank,
                        "competitive_advantage": p.competitive_advantage
                    },
                    "predictions": {
                        "performance_30d": p.predicted_performance_30d,
                        "optimization_potential": p.optimization_potential
                    }
                }
                for p in self.agent_profiles.values()
            ],
            "system_analytics": await self.get_analytics_dashboard(),
            "optimization_opportunities": await self._identify_optimization_opportunities()
        }
        
        return report
    
    async def _generate_executive_summary(self) -> Dict[str, Any]:
        """Generate executive summary of analytics"""
        total_agents = len(self.agent_profiles)
        if total_agents == 0:
            return {"status": "no_data"}
        
        avg_score = np.mean([p.calculate_overall_score() for p in self.agent_profiles.values()])
        total_revenue = sum(
            p.revenue_per_task * len(p.task_history)
            for p in self.agent_profiles.values()
        )
        total_cost = sum(
            p.cost_per_task * len(p.task_history)
            for p in self.agent_profiles.values()
        )
        
        return {
            "key_metrics": {
                "total_agents": total_agents,
                "average_performance": f"{avg_score:.1f}/100",
                "total_revenue": f"${total_revenue:,.2f}",
                "total_cost": f"${total_cost:,.2f}",
                "roi": f"{((total_revenue - total_cost) / max(total_cost, 1) * 100):.1f}%"
            },
            "highlights": [
                f"{len([p for p in self.agent_profiles.values() if p.calculate_overall_score() > 80])} high-performing agents",
                f"{len([p for p in self.agent_profiles.values() if p.improvement_rate > 5])} agents showing improvement",
                f"${sum(p.optimization_potential * 100 for p in self.agent_profiles.values()):,.0f} optimization opportunity"
            ],
            "recommendations": [
                "Focus on top 20% optimization opportunities",
                "Implement continuous learning for declining agents",
                "Scale successful agent patterns across the system"
            ]
        }
    
    async def _identify_optimization_opportunities(self) -> List[Dict[str, Any]]:
        """Identify top optimization opportunities"""
        opportunities = []
        
        for profile in self.agent_profiles.values():
            if profile.optimization_potential > 20:
                opportunity_value = profile.optimization_potential * 100  # Simplified value calculation
                
                opportunities.append({
                    "agent_id": profile.agent_id,
                    "agent_type": profile.agent_type,
                    "current_score": profile.calculate_overall_score(),
                    "potential_score": min(100, profile.calculate_overall_score() + profile.optimization_potential),
                    "estimated_value": f"${opportunity_value:.0f}/month",
                    "effort_required": self._estimate_effort(profile.optimization_potential),
                    "priority": self._calculate_priority(profile)
                })
        
        # Sort by priority
        opportunities.sort(key=lambda x: x["priority"], reverse=True)
        
        return opportunities[:10]  # Top 10 opportunities
    
    def _estimate_effort(self, optimization_potential: float) -> str:
        """Estimate effort required for optimization"""
        if optimization_potential < 10:
            return "low"
        elif optimization_potential < 30:
            return "medium"
        else:
            return "high"
    
    def _calculate_priority(self, profile: AgentPerformanceProfile) -> float:
        """Calculate optimization priority"""
        # Consider potential, current performance, and utilization
        priority = (
            profile.optimization_potential * 0.4 +
            (100 - profile.calculate_overall_score()) * 0.3 +
            profile.utilization_rate * 0.3
        )
        
        return priority