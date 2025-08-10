"""
Campaign Optimization Engine
Automated optimization for marketing campaigns across platforms
"""

from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, date, timedelta
from decimal import Decimal
from enum import Enum
import asyncio
import numpy as np
from loguru import logger

from services.platform_connectors import (
    PlatformConnector,
    Campaign,
    CampaignStatus,
    CampaignMetrics,
    PlatformType
)
from services.campaign_manager import CampaignManager, PlatformManager


class OptimizationStrategy(str, Enum):
    """Optimization strategies"""
    MAXIMIZE_ROAS = "maximize_roas"
    MINIMIZE_CPA = "minimize_cpa"
    MAXIMIZE_CONVERSIONS = "maximize_conversions"
    MAXIMIZE_REACH = "maximize_reach"
    BALANCED = "balanced"


class OptimizationRule:
    """Rule for campaign optimization"""
    
    def __init__(
        self,
        name: str,
        condition: str,
        action: str,
        parameters: Dict[str, Any]
    ):
        self.name = name
        self.condition = condition  # e.g., "roas < 2.0"
        self.action = action  # e.g., "pause", "scale_budget", "adjust_bid"
        self.parameters = parameters
        self.last_applied = None
        self.applications_count = 0


class OptimizationEngine:
    """AI-powered campaign optimization engine"""
    
    def __init__(self, campaign_manager: CampaignManager):
        self.campaign_manager = campaign_manager
        self.rules: List[OptimizationRule] = []
        self._initialize_default_rules()
    
    def _initialize_default_rules(self):
        """Initialize default optimization rules"""
        self.rules.extend([
            # Poor performance rules
            OptimizationRule(
                name="Pause Low ROAS",
                condition="roas < 1.5 and spend > 100",
                action="pause",
                parameters={"reason": "ROAS below threshold"}
            ),
            OptimizationRule(
                name="Reduce Budget Low CTR",
                condition="ctr < 0.5 and impressions > 10000",
                action="scale_budget",
                parameters={"factor": 0.5, "reason": "Low engagement"}
            ),
            
            # High performance rules
            OptimizationRule(
                name="Scale High ROAS",
                condition="roas > 4.0 and spend > 50",
                action="scale_budget",
                parameters={"factor": 1.5, "max_increase": 500}
            ),
            OptimizationRule(
                name="Increase Budget High CTR",
                condition="ctr > 2.0 and conversions > 10",
                action="scale_budget",
                parameters={"factor": 1.25, "max_increase": 300}
            ),
            
            # Cost control rules
            OptimizationRule(
                name="Cap High CPA",
                condition="cpa > target_cpa * 1.5",
                action="reduce_bid",
                parameters={"factor": 0.8}
            ),
            OptimizationRule(
                name="Pause Zero Conversions",
                condition="conversions = 0 and spend > 200",
                action="pause",
                parameters={"reason": "No conversions after significant spend"}
            )
        ])
    
    async def analyze_campaign_performance(
        self,
        platform: PlatformType,
        campaign_id: str,
        lookback_days: int = 7
    ) -> Dict[str, Any]:
        """Analyze campaign performance and provide insights"""
        
        date_end = date.today()
        date_start = date_end - timedelta(days=lookback_days)
        
        try:
            # Get campaign metrics
            metrics = await self.campaign_manager.get_campaign_metrics(
                platform,
                campaign_id,
                date_start,
                date_end
            )
            
            # Calculate performance indicators
            analysis = {
                "campaign_id": campaign_id,
                "platform": platform.value,
                "date_range": {
                    "start": date_start.isoformat(),
                    "end": date_end.isoformat()
                },
                "metrics": {
                    "impressions": metrics.impressions,
                    "clicks": metrics.clicks,
                    "conversions": metrics.conversions,
                    "spend": float(metrics.spend),
                    "roas": float(metrics.roas) if metrics.roas else 0,
                    "ctr": float(metrics.ctr) if metrics.ctr else 0,
                    "conversion_rate": float(metrics.conversion_rate) if metrics.conversion_rate else 0,
                    "cpc": float(metrics.cpc) if metrics.cpc else 0,
                    "cpm": float(metrics.cpm) if metrics.cpm else 0
                },
                "performance_score": self._calculate_performance_score(metrics),
                "recommendations": []
            }
            
            # Generate recommendations
            if metrics.roas and metrics.roas < 2.0:
                analysis["recommendations"].append({
                    "type": "warning",
                    "message": "Low ROAS detected",
                    "action": "Consider pausing or optimizing targeting"
                })
            
            if metrics.ctr and metrics.ctr < 1.0:
                analysis["recommendations"].append({
                    "type": "improvement",
                    "message": "Low CTR - creative may need refresh",
                    "action": "Test new ad creatives or copy"
                })
            
            if metrics.conversions == 0 and metrics.clicks > 100:
                analysis["recommendations"].append({
                    "type": "critical",
                    "message": "No conversions despite clicks",
                    "action": "Review landing page and conversion tracking"
                })
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing campaign {campaign_id}: {e}")
            raise
    
    def _calculate_performance_score(self, metrics: CampaignMetrics) -> float:
        """Calculate overall performance score (0-100)"""
        score = 0.0
        weights = {
            "roas": 0.4,
            "ctr": 0.2,
            "conversion_rate": 0.3,
            "efficiency": 0.1
        }
        
        # ROAS component (0-40)
        if metrics.roas:
            roas_score = min(float(metrics.roas) / 4.0, 1.0) * 100 * weights["roas"]
            score += roas_score
        
        # CTR component (0-20)
        if metrics.ctr:
            ctr_score = min(float(metrics.ctr) / 2.0, 1.0) * 100 * weights["ctr"]
            score += ctr_score
        
        # Conversion rate component (0-30)
        if metrics.conversion_rate:
            conv_score = min(float(metrics.conversion_rate) / 5.0, 1.0) * 100 * weights["conversion_rate"]
            score += conv_score
        
        # Efficiency component (0-10)
        if metrics.cpc and metrics.spend > 0:
            # Lower CPC is better
            efficiency = 1.0 / (1.0 + float(metrics.cpc))
            score += efficiency * 100 * weights["efficiency"]
        
        return round(score, 2)
    
    async def optimize_budget_allocation(
        self,
        campaigns: List[Dict[str, Any]],
        total_budget: float,
        strategy: OptimizationStrategy = OptimizationStrategy.MAXIMIZE_ROAS,
        constraints: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Optimize budget allocation across campaigns using AI"""
        
        # Get performance data for all campaigns
        date_end = date.today()
        date_start = date_end - timedelta(days=7)  # Last 7 days
        
        metrics = await self.campaign_manager.get_multi_platform_metrics(
            campaigns,
            date_start,
            date_end
        )
        
        # Calculate allocation based on strategy
        if strategy == OptimizationStrategy.MAXIMIZE_ROAS:
            allocation = self._allocate_by_roas(campaigns, metrics, total_budget)
        elif strategy == OptimizationStrategy.MINIMIZE_CPA:
            allocation = self._allocate_by_cpa(campaigns, metrics, total_budget)
        elif strategy == OptimizationStrategy.MAXIMIZE_CONVERSIONS:
            allocation = self._allocate_by_conversions(campaigns, metrics, total_budget)
        elif strategy == OptimizationStrategy.MAXIMIZE_REACH:
            allocation = self._allocate_by_reach(campaigns, metrics, total_budget)
        else:  # BALANCED
            allocation = self._allocate_balanced(campaigns, metrics, total_budget)
        
        # Apply constraints if provided
        if constraints:
            allocation = self._apply_constraints(allocation, constraints)
        
        # Calculate expected improvements
        improvements = self._calculate_expected_improvements(
            campaigns, metrics, allocation, strategy
        )
        
        return {
            "strategy": strategy.value,
            "total_budget": total_budget,
            "allocations": allocation,
            "expected_improvements": improvements,
            "recommendations": self._generate_allocation_recommendations(
                campaigns, metrics, allocation
            )
        }
    
    def _allocate_by_roas(
        self,
        campaigns: List[Dict[str, Any]],
        metrics: Dict[str, CampaignMetrics],
        total_budget: float
    ) -> Dict[str, float]:
        """Allocate budget to maximize ROAS"""
        scores = {}
        total_score = 0
        
        for campaign in campaigns:
            key = f"{campaign['platform']}:{campaign['campaign_id']}"
            campaign_metrics = metrics.get(key)
            
            if campaign_metrics and campaign_metrics.roas:
                # Use ROAS as score, with diminishing returns
                score = float(campaign_metrics.roas) ** 0.7
                scores[key] = max(score, 0.1)
                total_score += scores[key]
            else:
                scores[key] = 0.1
                total_score += 0.1
        
        # Allocate proportionally
        allocation = {}
        for key, score in scores.items():
            allocation[key] = (score / total_score) * total_budget
        
        return allocation
    
    def _allocate_by_cpa(
        self,
        campaigns: List[Dict[str, Any]],
        metrics: Dict[str, CampaignMetrics],
        total_budget: float
    ) -> Dict[str, float]:
        """Allocate budget to minimize CPA"""
        scores = {}
        total_score = 0
        
        for campaign in campaigns:
            key = f"{campaign['platform']}:{campaign['campaign_id']}"
            campaign_metrics = metrics.get(key)
            
            if campaign_metrics and campaign_metrics.conversions > 0:
                cpa = float(campaign_metrics.spend / campaign_metrics.conversions)
                # Lower CPA gets higher score
                score = 1.0 / (1.0 + cpa / 100)  # Normalize by $100 CPA
                scores[key] = max(score, 0.1)
                total_score += scores[key]
            else:
                scores[key] = 0.05  # Minimal allocation for no conversions
                total_score += 0.05
        
        # Allocate proportionally
        allocation = {}
        for key, score in scores.items():
            allocation[key] = (score / total_score) * total_budget
        
        return allocation
    
    def _allocate_by_conversions(
        self,
        campaigns: List[Dict[str, Any]],
        metrics: Dict[str, CampaignMetrics],
        total_budget: float
    ) -> Dict[str, float]:
        """Allocate budget to maximize conversions"""
        scores = {}
        total_score = 0
        
        for campaign in campaigns:
            key = f"{campaign['platform']}:{campaign['campaign_id']}"
            campaign_metrics = metrics.get(key)
            
            if campaign_metrics:
                # Score based on conversion rate and volume
                conv_rate = float(campaign_metrics.conversion_rate) if campaign_metrics.conversion_rate else 0
                conv_volume = campaign_metrics.conversions
                
                # Combine rate and volume (both important)
                score = (conv_rate * 0.6 + min(conv_volume / 100, 1.0) * 0.4)
                scores[key] = max(score, 0.1)
                total_score += scores[key]
            else:
                scores[key] = 0.1
                total_score += 0.1
        
        # Allocate proportionally
        allocation = {}
        for key, score in scores.items():
            allocation[key] = (score / total_score) * total_budget
        
        return allocation
    
    def _allocate_by_reach(
        self,
        campaigns: List[Dict[str, Any]],
        metrics: Dict[str, CampaignMetrics],
        total_budget: float
    ) -> Dict[str, float]:
        """Allocate budget to maximize reach"""
        scores = {}
        total_score = 0
        
        for campaign in campaigns:
            key = f"{campaign['platform']}:{campaign['campaign_id']}"
            campaign_metrics = metrics.get(key)
            
            if campaign_metrics and campaign_metrics.impressions > 0:
                # Score based on CPM efficiency
                cpm = float(campaign_metrics.cpm) if campaign_metrics.cpm else float('inf')
                score = 1.0 / (1.0 + cpm / 10)  # Normalize by $10 CPM
                scores[key] = max(score, 0.1)
                total_score += scores[key]
            else:
                scores[key] = 0.1
                total_score += 0.1
        
        # Allocate proportionally
        allocation = {}
        for key, score in scores.items():
            allocation[key] = (score / total_score) * total_budget
        
        return allocation
    
    def _allocate_balanced(
        self,
        campaigns: List[Dict[str, Any]],
        metrics: Dict[str, CampaignMetrics],
        total_budget: float
    ) -> Dict[str, float]:
        """Balanced allocation considering multiple factors"""
        # Get allocations from different strategies
        roas_alloc = self._allocate_by_roas(campaigns, metrics, total_budget)
        conv_alloc = self._allocate_by_conversions(campaigns, metrics, total_budget)
        reach_alloc = self._allocate_by_reach(campaigns, metrics, total_budget)
        
        # Weighted average
        allocation = {}
        weights = {"roas": 0.4, "conversions": 0.4, "reach": 0.2}
        
        for campaign in campaigns:
            key = f"{campaign['platform']}:{campaign['campaign_id']}"
            allocation[key] = (
                roas_alloc.get(key, 0) * weights["roas"] +
                conv_alloc.get(key, 0) * weights["conversions"] +
                reach_alloc.get(key, 0) * weights["reach"]
            )
        
        return allocation
    
    def _apply_constraints(
        self,
        allocation: Dict[str, float],
        constraints: Dict[str, Any]
    ) -> Dict[str, float]:
        """Apply budget constraints"""
        constrained = allocation.copy()
        
        # Min/max per campaign
        min_budget = constraints.get("min_per_campaign", 10)
        max_budget = constraints.get("max_per_campaign", float('inf'))
        
        for key in constrained:
            constrained[key] = max(min_budget, min(constrained[key], max_budget))
        
        # Platform caps
        platform_caps = constraints.get("platform_caps", {})
        for platform, cap in platform_caps.items():
            platform_total = sum(
                budget for key, budget in constrained.items()
                if key.startswith(f"{platform}:")
            )
            
            if platform_total > cap:
                # Scale down proportionally
                scale = cap / platform_total
                for key in constrained:
                    if key.startswith(f"{platform}:"):
                        constrained[key] *= scale
        
        return constrained
    
    def _calculate_expected_improvements(
        self,
        campaigns: List[Dict[str, Any]],
        current_metrics: Dict[str, CampaignMetrics],
        new_allocation: Dict[str, float],
        strategy: OptimizationStrategy
    ) -> Dict[str, Any]:
        """Calculate expected improvements from new allocation"""
        current_total_spend = sum(
            m.spend for m in current_metrics.values() if m.spend
        )
        current_total_conversions = sum(
            m.conversions for m in current_metrics.values()
        )
        current_total_revenue = sum(
            float(m.spend * m.roas) for m in current_metrics.values() 
            if m.spend and m.roas
        )
        
        # Estimate improvements (simplified model)
        expected_conversions = 0
        expected_revenue = 0
        
        for campaign in campaigns:
            key = f"{campaign['platform']}:{campaign['campaign_id']}"
            metrics = current_metrics.get(key)
            new_budget = new_allocation.get(key, 0)
            
            if metrics and metrics.spend > 0:
                # Assume diminishing returns
                budget_ratio = new_budget / float(metrics.spend)
                efficiency_factor = budget_ratio ** 0.8
                
                if metrics.conversions > 0:
                    expected_conversions += metrics.conversions * efficiency_factor
                
                if metrics.roas:
                    expected_revenue += new_budget * float(metrics.roas) * (efficiency_factor ** 0.9)
        
        improvements = {
            "expected_conversions": round(expected_conversions),
            "expected_revenue": round(expected_revenue, 2),
            "expected_roas": round(expected_revenue / sum(new_allocation.values()), 2) if sum(new_allocation.values()) > 0 else 0,
            "conversion_lift": round((expected_conversions - current_total_conversions) / current_total_conversions * 100, 1) if current_total_conversions > 0 else 0,
            "revenue_lift": round((expected_revenue - current_total_revenue) / current_total_revenue * 100, 1) if current_total_revenue > 0 else 0
        }
        
        return improvements
    
    def _generate_allocation_recommendations(
        self,
        campaigns: List[Dict[str, Any]],
        metrics: Dict[str, CampaignMetrics],
        allocation: Dict[str, float]
    ) -> List[Dict[str, str]]:
        """Generate recommendations based on allocation"""
        recommendations = []
        
        for campaign in campaigns:
            key = f"{campaign['platform']}:{campaign['campaign_id']}"
            campaign_metrics = metrics.get(key)
            new_budget = allocation.get(key, 0)
            
            if campaign_metrics:
                old_budget = float(campaign_metrics.spend)
                
                if new_budget < old_budget * 0.5:
                    recommendations.append({
                        "campaign": key,
                        "type": "budget_decrease",
                        "message": f"Significant budget reduction recommended due to poor performance",
                        "action": "Review targeting and creatives before reducing budget"
                    })
                elif new_budget > old_budget * 1.5:
                    recommendations.append({
                        "campaign": key,
                        "type": "budget_increase",
                        "message": f"Budget increase recommended due to strong performance",
                        "action": "Monitor closely for sustained performance at higher spend"
                    })
                
                if campaign_metrics.roas and campaign_metrics.roas < 1.0:
                    recommendations.append({
                        "campaign": key,
                        "type": "performance_warning",
                        "message": "Campaign is not profitable (ROAS < 1.0)",
                        "action": "Consider pausing if performance doesn't improve"
                    })
        
        return recommendations
    
    async def run_ab_test(
        self,
        platform: PlatformType,
        account_id: str,
        base_campaign_id: str,
        test_variations: List[Dict[str, Any]],
        traffic_split: Optional[List[float]] = None,
        duration_days: int = 14
    ) -> Dict[str, Any]:
        """Set up and run A/B test for campaigns"""
        
        if not traffic_split:
            # Equal split by default
            traffic_split = [1.0 / (len(test_variations) + 1)] * (len(test_variations) + 1)
        
        # Get base campaign
        connector = self.campaign_manager.platform_manager.get_connector(platform)
        if not connector:
            raise ValueError(f"No connector available for {platform}")
        
        base_campaign = await connector.get_campaign(base_campaign_id)
        
        # Create test variations
        test_campaigns = []
        test_campaign_ids = []
        
        for i, variation in enumerate(test_variations):
            # Clone base campaign
            test_campaign = base_campaign.model_copy()
            test_campaign.id = None
            test_campaign.name = f"{base_campaign.name} - Test Variant {i+1}"
            test_campaign.status = CampaignStatus.DRAFT
            
            # Apply variations
            for key, value in variation.items():
                if hasattr(test_campaign, key):
                    setattr(test_campaign, key, value)
            
            # Adjust budget based on traffic split
            if test_campaign.budget_daily:
                test_campaign.budget_daily = test_campaign.budget_daily * Decimal(str(traffic_split[i+1]))
            
            # Create test campaign
            created = await connector.create_campaign(account_id, test_campaign)
            test_campaigns.append(created)
            test_campaign_ids.append(created.id)
        
        # Adjust base campaign budget
        base_budget_factor = traffic_split[0]
        if base_campaign.budget_daily:
            await connector.update_campaign(
                base_campaign_id,
                {"budget_daily": float(base_campaign.budget_daily) * base_budget_factor}
            )
        
        # Set up test tracking
        test_config = {
            "test_id": f"ab_test_{datetime.now().timestamp()}",
            "platform": platform.value,
            "base_campaign": {
                "id": base_campaign_id,
                "name": base_campaign.name,
                "traffic_split": traffic_split[0]
            },
            "variants": [
                {
                    "id": campaign.id,
                    "name": campaign.name,
                    "traffic_split": traffic_split[i+1],
                    "variations": test_variations[i]
                }
                for i, campaign in enumerate(test_campaigns)
            ],
            "start_date": datetime.now().isoformat(),
            "end_date": (datetime.now() + timedelta(days=duration_days)).isoformat(),
            "status": "running"
        }
        
        return test_config
    
    async def analyze_ab_test_results(
        self,
        test_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze A/B test results and declare winner"""
        
        platform = PlatformType(test_config["platform"])
        all_campaigns = [test_config["base_campaign"]] + test_config["variants"]
        
        # Get metrics for all campaigns
        date_end = date.today()
        date_start = datetime.fromisoformat(test_config["start_date"]).date()
        
        results = {}
        
        for campaign in all_campaigns:
            metrics = await self.campaign_manager.get_campaign_metrics(
                platform,
                campaign["id"],
                date_start,
                date_end
            )
            
            results[campaign["id"]] = {
                "name": campaign["name"],
                "metrics": {
                    "impressions": metrics.impressions,
                    "clicks": metrics.clicks,
                    "conversions": metrics.conversions,
                    "spend": float(metrics.spend),
                    "roas": float(metrics.roas) if metrics.roas else 0,
                    "ctr": float(metrics.ctr) if metrics.ctr else 0,
                    "conversion_rate": float(metrics.conversion_rate) if metrics.conversion_rate else 0
                },
                "performance_score": self._calculate_performance_score(metrics)
            }
        
        # Determine winner
        winner_id = max(results.keys(), key=lambda k: results[k]["performance_score"])
        
        # Statistical significance (simplified)
        confidence = self._calculate_test_confidence(results)
        
        analysis = {
            "test_id": test_config["test_id"],
            "duration_days": (date_end - date_start).days,
            "results": results,
            "winner": {
                "campaign_id": winner_id,
                "name": results[winner_id]["name"],
                "performance_lift": self._calculate_performance_lift(
                    results[winner_id],
                    results[test_config["base_campaign"]["id"]]
                )
            },
            "confidence_level": confidence,
            "recommendation": self._generate_test_recommendation(results, winner_id, confidence)
        }
        
        return analysis
    
    def _calculate_test_confidence(self, results: Dict[str, Any]) -> float:
        """Calculate statistical confidence (simplified)"""
        # In a real implementation, use proper statistical tests
        scores = [r["performance_score"] for r in results.values()]
        
        if len(scores) < 2:
            return 0.0
        
        # Simple confidence based on score separation
        max_score = max(scores)
        second_score = sorted(scores, reverse=True)[1]
        
        separation = (max_score - second_score) / max_score if max_score > 0 else 0
        
        # Map to confidence percentage
        if separation > 0.3:
            return 0.99
        elif separation > 0.2:
            return 0.95
        elif separation > 0.1:
            return 0.90
        elif separation > 0.05:
            return 0.80
        else:
            return 0.70
    
    def _calculate_performance_lift(
        self,
        winner_results: Dict[str, Any],
        baseline_results: Dict[str, Any]
    ) -> Dict[str, float]:
        """Calculate performance lift vs baseline"""
        lift = {}
        
        for metric in ["roas", "ctr", "conversion_rate"]:
            baseline_value = baseline_results["metrics"].get(metric, 0)
            winner_value = winner_results["metrics"].get(metric, 0)
            
            if baseline_value > 0:
                lift[f"{metric}_lift"] = round(
                    (winner_value - baseline_value) / baseline_value * 100, 1
                )
            else:
                lift[f"{metric}_lift"] = 0.0
        
        return lift
    
    def _generate_test_recommendation(
        self,
        results: Dict[str, Any],
        winner_id: str,
        confidence: float
    ) -> str:
        """Generate recommendation based on test results"""
        if confidence >= 0.95:
            return f"Implement winner immediately - {results[winner_id]['name']} shows significant improvement"
        elif confidence >= 0.90:
            return f"Strong evidence for {results[winner_id]['name']} - recommend implementation"
        elif confidence >= 0.80:
            return f"Good indication that {results[winner_id]['name']} performs better - consider extending test"
        else:
            return "Results not conclusive - extend test duration or increase sample size"
    
    async def apply_optimization_rules(
        self,
        campaigns: List[Dict[str, Any]],
        custom_rules: Optional[List[OptimizationRule]] = None
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Apply optimization rules to campaigns"""
        
        # Use custom rules if provided, otherwise use defaults
        rules_to_apply = custom_rules or self.rules
        
        # Get metrics for all campaigns
        date_end = date.today()
        date_start = date_end - timedelta(days=7)
        
        metrics = await self.campaign_manager.get_multi_platform_metrics(
            campaigns,
            date_start,
            date_end
        )
        
        actions_taken = {}
        
        for campaign in campaigns:
            key = f"{campaign['platform']}:{campaign['campaign_id']}"
            campaign_metrics = metrics.get(key)
            
            if not campaign_metrics:
                continue
            
            campaign_actions = []
            
            # Evaluate each rule
            for rule in rules_to_apply:
                if self._evaluate_rule_condition(rule.condition, campaign_metrics, campaign):
                    # Apply action
                    action_result = await self._apply_rule_action(
                        rule,
                        campaign,
                        campaign_metrics
                    )
                    
                    campaign_actions.append({
                        "rule": rule.name,
                        "action": rule.action,
                        "parameters": rule.parameters,
                        "result": action_result,
                        "timestamp": datetime.now().isoformat()
                    })
                    
                    # Update rule metadata
                    rule.last_applied = datetime.now()
                    rule.applications_count += 1
            
            if campaign_actions:
                actions_taken[key] = campaign_actions
        
        return actions_taken
    
    def _evaluate_rule_condition(
        self,
        condition: str,
        metrics: CampaignMetrics,
        campaign: Dict[str, Any]
    ) -> bool:
        """Evaluate rule condition"""
        # Create evaluation context
        context = {
            "roas": float(metrics.roas) if metrics.roas else 0,
            "ctr": float(metrics.ctr) if metrics.ctr else 0,
            "cpc": float(metrics.cpc) if metrics.cpc else 0,
            "cpm": float(metrics.cpm) if metrics.cpm else 0,
            "spend": float(metrics.spend) if metrics.spend else 0,
            "impressions": metrics.impressions,
            "clicks": metrics.clicks,
            "conversions": metrics.conversions,
            "conversion_rate": float(metrics.conversion_rate) if metrics.conversion_rate else 0
        }
        
        # Add campaign context
        context.update({
            "target_cpa": campaign.get("target_cpa", 50),
            "platform": campaign["platform"]
        })
        
        # Safely evaluate condition
        try:
            return eval(condition, {"__builtins__": {}}, context)
        except Exception as e:
            logger.error(f"Error evaluating condition '{condition}': {e}")
            return False
    
    async def _apply_rule_action(
        self,
        rule: OptimizationRule,
        campaign: Dict[str, Any],
        metrics: CampaignMetrics
    ) -> Dict[str, Any]:
        """Apply rule action to campaign"""
        platform = PlatformType(campaign["platform"])
        campaign_id = campaign["campaign_id"]
        
        try:
            if rule.action == "pause":
                success = await self._pause_campaign(platform, campaign_id)
                return {"success": success, "message": rule.parameters.get("reason", "Rule triggered")}
            
            elif rule.action == "scale_budget":
                factor = rule.parameters.get("factor", 1.0)
                max_increase = rule.parameters.get("max_increase", float('inf'))
                
                current_budget = float(metrics.spend) / 7  # Daily average
                new_budget = min(current_budget * factor, current_budget + max_increase)
                
                success = await self._update_campaign_budget(platform, campaign_id, new_budget)
                return {
                    "success": success,
                    "old_budget": current_budget,
                    "new_budget": new_budget,
                    "message": rule.parameters.get("reason", "Budget adjusted")
                }
            
            elif rule.action == "reduce_bid":
                factor = rule.parameters.get("factor", 0.9)
                # Bid adjustment would be platform-specific
                return {
                    "success": False,
                    "message": "Bid adjustment not yet implemented"
                }
            
            else:
                return {"success": False, "message": f"Unknown action: {rule.action}"}
                
        except Exception as e:
            logger.error(f"Error applying rule action: {e}")
            return {"success": False, "error": str(e)}
    
    async def _pause_campaign(self, platform: PlatformType, campaign_id: str) -> bool:
        """Pause a campaign"""
        connector = self.campaign_manager.platform_manager.get_connector(platform)
        if connector:
            return await connector.pause_campaign(campaign_id)
        return False
    
    async def _update_campaign_budget(
        self,
        platform: PlatformType,
        campaign_id: str,
        new_budget: float
    ) -> bool:
        """Update campaign budget"""
        connector = self.campaign_manager.platform_manager.get_connector(platform)
        if connector:
            try:
                await connector.update_campaign(
                    campaign_id,
                    {"budget_daily": new_budget}
                )
                return True
            except Exception as e:
                logger.error(f"Error updating budget: {e}")
                return False
        return False