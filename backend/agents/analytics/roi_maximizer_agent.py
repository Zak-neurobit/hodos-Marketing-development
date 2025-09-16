"""ROI Maximizer Agent - Production-Ready ROI Optimization and Maximization

INCREDIBLY POWERFUL ROI Optimization Expert Agent:
- Advanced ROI calculation and channel performance analysis
- Intelligent spend allocation optimization for maximum ROI
- Data-driven opportunity identification and growth targeting
- Automated elimination of low-performing activities and budget waste
- Predictive ROI improvement forecasting with scenario modeling

This agent is the ultimate ROI maximization specialist with deep expertise in:
- Multi-channel ROI analysis and performance optimization
- Budget allocation strategies based on ROI efficiency
- Conversion-based revenue estimation and profitability analysis
- Performance anomaly detection and waste elimination
- Predictive analytics for ROI improvement forecasting
"""

import asyncio
import json
from datetime import UTC, datetime, timedelta
from typing import Any, Dict, List, Optional, Union, Tuple
from enum import Enum
from decimal import Decimal, ROUND_HALF_UP

from langchain_core.tools import tool
from langchain_core.messages import AIMessage, HumanMessage
from loguru import logger
from sqlalchemy import func, and_, or_, desc, asc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.langgraph_base import BaseAgent, MarketingAgent, AgentState
from core.config import settings
from core.ai_service import AIService
from core.database import get_db
from models.campaign import Campaign, Platform, CampaignStatus
from models.user import User
from models.workspace import Workspace


class ROIStrategy(Enum):
    """ROI optimization strategies"""
    MAXIMIZE_EFFICIENCY = "maximize_efficiency"
    MAXIMIZE_SCALE = "maximize_scale" 
    MINIMIZE_WASTE = "minimize_waste"
    BALANCE_RISK_REWARD = "balance_risk_reward"
    AGGRESSIVE_GROWTH = "aggressive_growth"


class ROIOpportunityType(Enum):
    """Types of ROI opportunities"""
    BUDGET_REALLOCATION = "budget_reallocation"
    SCALING_HIGH_PERFORMERS = "scaling_high_performers"
    AUDIENCE_OPTIMIZATION = "audience_optimization"
    BIDDING_OPTIMIZATION = "bidding_optimization"
    CREATIVE_REFRESH = "creative_refresh"
    PLATFORM_EXPANSION = "platform_expansion"


class ROIMaximizerAgent(MarketingAgent):
    """Advanced ROI maximization agent with AI-powered optimization"""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.ai_service = AIService()
        
        # Default conversion values for revenue estimation (configurable per workspace)
        self.default_conversion_values = {
            Platform.GOOGLE: 150.0,  # Average e-commerce conversion value
            Platform.FACEBOOK: 120.0,
            Platform.INSTAGRAM: 110.0,
            Platform.LINKEDIN: 300.0,  # Higher B2B conversion value
            Platform.TIKTOK: 80.0,
            Platform.TWITTER: 90.0,
            Platform.BING: 140.0,
            Platform.REDDIT: 100.0,
            Platform.PINTEREST: 95.0,
            Platform.SNAPCHAT: 75.0
        }
        
        # Initialize with ROI maximization tools
        tools = [
            self.calculate_channel_roi,
            self.optimize_spend_allocation,
            self.identify_roi_opportunities,
            self.eliminate_low_roi_activities,
            self.project_roi_improvements
        ]
        
        super().__init__(
            name="ROIMaximizer",
            tools=tools,
            temperature=0.2  # Lower temperature for more consistent ROI calculations
        )
        logger.info("ROIMaximizerAgent initialized with production-ready ROI optimization tools")

    @tool
    async def calculate_channel_roi(
        self,
        workspace_id: str,
        date_range: Optional[str] = "30d",
        include_ltv_multiplier: bool = True,
        custom_conversion_values: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """
        Calculate comprehensive ROI for each marketing channel with advanced metrics.
        
        Args:
            workspace_id: Target workspace ID
            date_range: Analysis period (7d, 30d, 90d, 1y)
            include_ltv_multiplier: Apply lifetime value multiplier (1.5x by default)
            custom_conversion_values: Custom conversion values per platform
            
        Returns:
            Detailed ROI analysis by channel with performance insights
        """
        try:
            logger.info(f"Calculating channel ROI for workspace {workspace_id}")
            
            # Parse date range
            days = int(date_range.rstrip('d')) if date_range.endswith('d') else 30
            start_date = datetime.now(UTC) - timedelta(days=days)
            
            # Get campaigns with performance data
            campaigns = await (
                self.session.query(Campaign)
                .filter(
                    Campaign.workspace_id == workspace_id,
                    Campaign.created_at >= start_date,
                    Campaign.status.in_([CampaignStatus.ACTIVE, CampaignStatus.PAUSED, CampaignStatus.COMPLETED])
                )
                .all()
            )
            
            if not campaigns:
                return {
                    "success": False,
                    "message": "No campaigns found for ROI analysis",
                    "data": {}
                }
            
            # Use custom conversion values or defaults
            conversion_values = custom_conversion_values or self.default_conversion_values
            ltv_multiplier = 1.5 if include_ltv_multiplier else 1.0
            
            channel_performance = {}
            total_spend = 0
            total_revenue = 0
            
            for campaign in campaigns:
                platform = campaign.platform.value
                spend = campaign.spend or 0
                conversions = campaign.conversions or 0
                clicks = campaign.clicks or 0
                impressions = campaign.impressions or 0
                
                # Estimate revenue based on conversions and platform value
                conversion_value = conversion_values.get(campaign.platform, 100.0)
                estimated_revenue = conversions * conversion_value * ltv_multiplier
                
                total_spend += spend
                total_revenue += estimated_revenue
                
                if platform not in channel_performance:
                    channel_performance[platform] = {
                        "campaigns": [],
                        "total_spend": 0,
                        "total_revenue": 0,
                        "total_conversions": 0,
                        "total_clicks": 0,
                        "total_impressions": 0,
                        "campaign_count": 0,
                        "conversion_value_used": conversion_value
                    }
                
                # Calculate campaign-level ROI
                campaign_roi = ((estimated_revenue / spend) - 1) * 100 if spend > 0 else 0
                campaign_roas = estimated_revenue / spend if spend > 0 else 0
                
                channel_performance[platform]["campaigns"].append({
                    "id": str(campaign.id),
                    "name": campaign.name,
                    "spend": spend,
                    "estimated_revenue": estimated_revenue,
                    "conversions": conversions,
                    "roi": campaign_roi,
                    "roas": campaign_roas,
                    "cpa": spend / conversions if conversions > 0 else 0,
                    "ctr": (clicks / impressions) * 100 if impressions > 0 else 0,
                    "conversion_rate": (conversions / clicks) * 100 if clicks > 0 else 0
                })
                
                # Aggregate channel data
                channel_performance[platform]["total_spend"] += spend
                channel_performance[platform]["total_revenue"] += estimated_revenue
                channel_performance[platform]["total_conversions"] += conversions
                channel_performance[platform]["total_clicks"] += clicks
                channel_performance[platform]["total_impressions"] += impressions
                channel_performance[platform]["campaign_count"] += 1
            
            # Calculate channel-level metrics and rankings
            channel_rankings = []
            for platform, data in channel_performance.items():
                spend = data["total_spend"]
                revenue = data["total_revenue"]
                conversions = data["total_conversions"]
                clicks = data["total_clicks"]
                impressions = data["total_impressions"]
                
                if spend > 0:
                    # Core ROI metrics
                    data["roi"] = ((revenue / spend) - 1) * 100
                    data["roas"] = revenue / spend
                    data["cpa"] = spend / conversions if conversions > 0 else float('inf')
                    data["cpc"] = spend / clicks if clicks > 0 else 0
                    data["ctr"] = (clicks / impressions) * 100 if impressions > 0 else 0
                    data["conversion_rate"] = (conversions / clicks) * 100 if clicks > 0 else 0
                    
                    # Performance efficiency scores
                    data["spend_share"] = (spend / total_spend) * 100
                    data["revenue_share"] = (revenue / total_revenue) * 100 if total_revenue > 0 else 0
                    data["efficiency_index"] = (data["revenue_share"] / data["spend_share"]) if data["spend_share"] > 0 else 0
                    
                    # ROI quality score (weighted composite)
                    roi_score = max(data["roi"], -100) + 100  # Normalize to positive scale
                    efficiency_score = min(data["efficiency_index"] * 50, 100)  # Cap at 100
                    volume_score = min((conversions / 10), 100)  # Volume bonus, capped at 100
                    
                    data["roi_quality_score"] = (roi_score * 0.5 + efficiency_score * 0.3 + volume_score * 0.2)
                    
                    channel_rankings.append((platform, data["roi_quality_score"], data["roi"]))
                else:
                    # Handle zero spend
                    for metric in ["roi", "roas", "cpa", "cpc", "ctr", "conversion_rate", "spend_share", "revenue_share", "efficiency_index", "roi_quality_score"]:
                        data[metric] = 0
                    
                    channel_rankings.append((platform, 0, 0))
            
            # Sort channels by ROI quality score
            channel_rankings.sort(key=lambda x: x[1], reverse=True)
            
            # Generate performance insights
            insights = []
            if channel_rankings:
                best_channel = channel_rankings[0]
                worst_channel = channel_rankings[-1]
                
                insights.append(f"Top ROI performer: {best_channel[0].title()} with {best_channel[2]:.1f}% ROI")
                
                if len(channel_rankings) > 1:
                    insights.append(f"Lowest ROI: {worst_channel[0].title()} with {worst_channel[2]:.1f}% ROI")
                
                # Identify optimization opportunities
                high_efficiency_channels = [ch for ch in channel_rankings if ch[1] > 70 and channel_performance[ch[0]]["spend_share"] < 40]
                if high_efficiency_channels:
                    insights.append(f"High-efficiency channels ready for scaling: {', '.join([ch[0].title() for ch in high_efficiency_channels[:2]])}")
                
                low_efficiency_channels = [ch for ch in channel_rankings if ch[1] < 30 and channel_performance[ch[0]]["spend_share"] > 15]
                if low_efficiency_channels:
                    insights.append(f"Underperforming channels needing optimization: {', '.join([ch[0].title() for ch in low_efficiency_channels[:2]])}")
            
            # Calculate overall portfolio metrics
            overall_roi = ((total_revenue / total_spend) - 1) * 100 if total_spend > 0 else 0
            overall_roas = total_revenue / total_spend if total_spend > 0 else 0
            
            return {
                "success": True,
                "data": {
                    "summary": {
                        "total_spend": total_spend,
                        "total_estimated_revenue": total_revenue,
                        "overall_roi": overall_roi,
                        "overall_roas": overall_roas,
                        "channels_analyzed": len(channel_performance),
                        "ltv_multiplier_applied": ltv_multiplier,
                        "total_conversions": sum(data["total_conversions"] for data in channel_performance.values())
                    },
                    "channel_performance": channel_performance,
                    "channel_rankings": [{"platform": ch[0], "quality_score": ch[1], "roi": ch[2]} for ch in channel_rankings],
                    "insights": insights,
                    "conversion_values_used": conversion_values,
                    "date_range": f"{days} days",
                    "analysis_date": datetime.now(UTC).isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Error calculating channel ROI: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to calculate channel ROI"
            }

    @tool
    async def optimize_spend_allocation(
        self,
        workspace_id: str,
        target_roi: float = 100.0,
        strategy: str = "maximize_efficiency",
        constraints: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Redistribute budget allocation for maximum ROI based on channel performance.
        
        Args:
            workspace_id: Target workspace ID
            target_roi: Target ROI percentage for optimization
            strategy: Optimization strategy (maximize_efficiency, maximize_scale, etc.)
            constraints: Budget constraints and limits
            
        Returns:
            Optimized budget allocation recommendations with expected impact
        """
        try:
            logger.info(f"Optimizing spend allocation for workspace {workspace_id} with target ROI {target_roi}%")
            
            # Validate strategy
            if strategy not in [s.value for s in ROIStrategy]:
                return {
                    "success": False,
                    "message": f"Invalid strategy. Use: {[s.value for s in ROIStrategy]}"
                }
            
            # Get current channel ROI performance
            roi_analysis = await self.calculate_channel_roi(workspace_id)
            if not roi_analysis["success"]:
                return roi_analysis
            
            channel_performance = roi_analysis["data"]["channel_performance"]
            current_total_spend = roi_analysis["data"]["summary"]["total_spend"]
            
            if not channel_performance:
                return {
                    "success": False,
                    "message": "No channel performance data available for optimization"
                }
            
            # Set up constraints
            constraints = constraints or {}
            min_budget_per_channel = constraints.get("min_budget_per_channel", 100)
            max_budget_per_channel = constraints.get("max_budget_per_channel", current_total_spend * 0.6)
            max_budget_increase = constraints.get("max_budget_increase_factor", 2.0)
            platform_locks = constraints.get("locked_platforms", {})  # Platforms with fixed budgets
            
            # Apply optimization strategy
            optimized_allocation = self._calculate_optimal_allocation(
                channel_performance,
                strategy,
                target_roi,
                current_total_spend,
                min_budget_per_channel,
                max_budget_per_channel,
                max_budget_increase,
                platform_locks
            )
            
            # Calculate reallocation changes
            reallocation_plan = []
            total_reallocated = 0
            expected_impact = {
                "total_roi_improvement": 0,
                "total_revenue_increase": 0,
                "efficiency_gains": {}
            }
            
            for platform, new_budget in optimized_allocation.items():
                current_data = channel_performance[platform]
                current_budget = current_data["total_spend"]
                change = new_budget - current_budget
                change_percentage = (change / current_budget) * 100 if current_budget > 0 else 0
                
                if abs(change) > 50:  # Only include significant changes
                    action_type = "increase" if change > 0 else "decrease"
                    
                    # Estimate impact based on current ROI
                    current_roi = current_data["roi"]
                    current_roas = current_data["roas"]
                    
                    # Conservative impact estimation (diminishing returns for increases)
                    if change > 0:
                        impact_factor = min(0.8, 1.0 - (change / current_budget * 0.2))  # Diminishing returns
                        estimated_revenue_increase = change * current_roas * impact_factor
                        estimated_roi_impact = (estimated_revenue_increase / change - 1) * 100
                    else:
                        # For decreases, assume we're cutting the worst performing spend
                        estimated_revenue_decrease = abs(change) * current_roas * 0.6  # Assume we cut lower performing spend
                        estimated_roi_impact = 0  # Focus on reducing waste
                        estimated_revenue_increase = -estimated_revenue_decrease
                    
                    reallocation_plan.append({
                        "platform": platform,
                        "action": action_type,
                        "current_budget": current_budget,
                        "recommended_budget": new_budget,
                        "change_amount": change,
                        "change_percentage": change_percentage,
                        "current_roi": current_roi,
                        "estimated_roi_impact": estimated_roi_impact,
                        "estimated_revenue_impact": estimated_revenue_increase,
                        "rationale": self._get_reallocation_rationale(current_data, action_type, strategy)
                    })
                    
                    total_reallocated += abs(change)
                    expected_impact["total_revenue_increase"] += estimated_revenue_increase
                    expected_impact["efficiency_gains"][platform] = estimated_roi_impact
            
            # Calculate overall expected impact
            if current_total_spend > 0:
                expected_impact["total_roi_improvement"] = (expected_impact["total_revenue_increase"] / current_total_spend) * 100
            
            # Generate actionable recommendations
            quick_wins = []
            strategic_moves = []
            
            # Sort by impact potential
            reallocation_plan.sort(key=lambda x: abs(x["estimated_revenue_impact"]), reverse=True)
            
            for plan in reallocation_plan[:3]:  # Top 3 moves
                if abs(plan["change_amount"]) > 500:
                    strategic_moves.append({
                        "priority": "high" if abs(plan["estimated_revenue_impact"]) > 1000 else "medium",
                        "action": f"{plan['action'].title()} {plan['platform']} budget by ${abs(plan['change_amount']):,.0f}",
                        "expected_revenue_impact": plan["estimated_revenue_impact"],
                        "rationale": plan["rationale"],
                        "timeframe": "1-2 weeks for implementation"
                    })
                else:
                    quick_wins.append({
                        "action": f"{plan['action'].title()} {plan['platform']} budget by ${abs(plan['change_amount']):,.0f}",
                        "expected_impact": f"${plan['estimated_revenue_impact']:,.0f} revenue impact",
                        "effort": "low"
                    })
            
            return {
                "success": True,
                "data": {
                    "strategy": strategy,
                    "target_roi": target_roi,
                    "current_total_spend": current_total_spend,
                    "optimized_allocation": optimized_allocation,
                    "reallocation_plan": reallocation_plan,
                    "expected_impact": expected_impact,
                    "quick_wins": quick_wins,
                    "strategic_moves": strategic_moves,
                    "total_budget_reallocated": total_reallocated,
                    "constraints_applied": constraints,
                    "optimization_date": datetime.now(UTC).isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Error optimizing spend allocation: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to optimize spend allocation"
            }

    @tool
    async def identify_roi_opportunities(
        self,
        workspace_id: str,
        opportunity_threshold: float = 20.0,
        min_potential_value: float = 500.0
    ) -> Dict[str, Any]:
        """
        Find untapped ROI opportunities and growth potential across channels.
        
        Args:
            workspace_id: Target workspace ID
            opportunity_threshold: Minimum ROI improvement threshold to flag
            min_potential_value: Minimum dollar value potential to consider
            
        Returns:
            Identified ROI opportunities with implementation guidance
        """
        try:
            logger.info(f"Identifying ROI opportunities for workspace {workspace_id}")
            
            # Get comprehensive performance data
            roi_analysis = await self.calculate_channel_roi(workspace_id, "30d")
            historical_roi = await self.calculate_channel_roi(workspace_id, "90d")
            
            if not roi_analysis["success"]:
                return roi_analysis
            
            current_performance = roi_analysis["data"]["channel_performance"]
            historical_performance = historical_roi["data"]["channel_performance"] if historical_roi["success"] else {}
            
            opportunities = []
            total_opportunity_value = 0
            
            # 1. Budget Reallocation Opportunities
            high_roi_channels = []
            low_roi_channels = []
            
            for platform, data in current_performance.items():
                if data["total_spend"] > 100:  # Only consider channels with meaningful spend
                    if data["roi"] > 50:  # High ROI threshold
                        high_roi_channels.append((platform, data))
                    elif data["roi"] < 10:  # Low ROI threshold
                        low_roi_channels.append((platform, data))
            
            # Reallocation opportunity
            if high_roi_channels and low_roi_channels:
                best_performer = max(high_roi_channels, key=lambda x: x[1]["roi"])
                worst_performer = max(low_roi_channels, key=lambda x: x[1]["total_spend"])
                
                potential_reallocation = min(worst_performer[1]["total_spend"] * 0.3, best_performer[1]["total_spend"] * 0.5)
                potential_value = potential_reallocation * (best_performer[1]["roas"] - 1)
                
                if potential_value > min_potential_value:
                    opportunities.append({
                        "type": ROIOpportunityType.BUDGET_REALLOCATION.value,
                        "title": f"Reallocate budget from {worst_performer[0]} to {best_performer[0]}",
                        "description": f"Move ${potential_reallocation:,.0f} from low-ROI {worst_performer[0]} ({worst_performer[1]['roi']:.1f}% ROI) to high-ROI {best_performer[0]} ({best_performer[1]['roi']:.1f}% ROI)",
                        "potential_value": potential_value,
                        "implementation_effort": "medium",
                        "timeframe": "1-2 weeks",
                        "confidence": 0.8,
                        "details": {
                            "from_platform": worst_performer[0],
                            "to_platform": best_performer[0],
                            "amount": potential_reallocation,
                            "current_from_roi": worst_performer[1]["roi"],
                            "current_to_roi": best_performer[1]["roi"]
                        }
                    })
                    total_opportunity_value += potential_value
            
            # 2. Scaling High Performers
            for platform, data in current_performance.items():
                if data["roi"] > 30 and data["spend_share"] < 50:  # High ROI with room to grow
                    potential_scale = data["total_spend"] * 0.5  # 50% increase
                    estimated_value = potential_scale * (data["roas"] - 1) * 0.8  # Diminishing returns factor
                    
                    if estimated_value > min_potential_value:
                        opportunities.append({
                            "type": ROIOpportunityType.SCALING_HIGH_PERFORMERS.value,
                            "title": f"Scale up {platform} campaigns",
                            "description": f"Increase {platform} budget by 50% to capitalize on {data['roi']:.1f}% ROI performance",
                            "potential_value": estimated_value,
                            "implementation_effort": "low",
                            "timeframe": "immediate",
                            "confidence": 0.7,
                            "details": {
                                "platform": platform,
                                "current_spend": data["total_spend"],
                                "suggested_increase": potential_scale,
                                "current_roi": data["roi"],
                                "current_spend_share": data["spend_share"]
                            }
                        })
                        total_opportunity_value += estimated_value
            
            # 3. Platform Expansion Opportunities
            active_platforms = set(current_performance.keys())
            all_platforms = set(p.value for p in Platform)
            missing_platforms = all_platforms - active_platforms
            
            for missing_platform in missing_platforms:
                if missing_platform in ["google", "facebook", "instagram", "linkedin"]:  # High-value platforms
                    # Estimate opportunity based on industry benchmarks
                    estimated_test_budget = min(1000, roi_analysis["data"]["summary"]["total_spend"] * 0.1)
                    estimated_roi = 25  # Conservative estimate
                    potential_value = estimated_test_budget * (estimated_roi / 100)
                    
                    if potential_value > min_potential_value / 2:  # Lower threshold for expansion
                        opportunities.append({
                            "type": ROIOpportunityType.PLATFORM_EXPANSION.value,
                            "title": f"Test {missing_platform.title()} advertising",
                            "description": f"Launch pilot campaigns on {missing_platform.title()} to diversify channel mix",
                            "potential_value": potential_value,
                            "implementation_effort": "high",
                            "timeframe": "2-4 weeks",
                            "confidence": 0.5,
                            "details": {
                                "platform": missing_platform,
                                "suggested_test_budget": estimated_test_budget,
                                "estimated_roi": estimated_roi,
                                "rationale": "Platform diversification and market expansion"
                            }
                        })
                        total_opportunity_value += potential_value
            
            # 4. Performance Trend Opportunities
            for platform in current_performance:
                if platform in historical_performance:
                    current_roi = current_performance[platform]["roi"]
                    historical_roi_val = historical_performance[platform]["roi"]
                    
                    # Identify improving trends that could be accelerated
                    if current_roi > historical_roi_val + 10 and current_roi > 20:  # Improving trend
                        momentum_bonus = (current_roi - historical_roi_val) * current_performance[platform]["total_spend"] * 0.01
                        
                        if momentum_bonus > min_potential_value / 3:
                            opportunities.append({
                                "type": ROIOpportunityType.AUDIENCE_OPTIMIZATION.value,
                                "title": f"Accelerate {platform} momentum",
                                "description": f"{platform.title()} ROI improved from {historical_roi_val:.1f}% to {current_roi:.1f}% - opportunity to accelerate",
                                "potential_value": momentum_bonus,
                                "implementation_effort": "low",
                                "timeframe": "immediate",
                                "confidence": 0.6,
                                "details": {
                                    "platform": platform,
                                    "current_roi": current_roi,
                                    "historical_roi": historical_roi_val,
                                    "improvement": current_roi - historical_roi_val,
                                    "suggested_action": "Increase budget and expand successful audience segments"
                                }
                            })
                            total_opportunity_value += momentum_bonus
            
            # Sort opportunities by potential value
            opportunities.sort(key=lambda x: x["potential_value"], reverse=True)
            
            # Create prioritized action plan
            action_plan = {
                "immediate_actions": [opp for opp in opportunities[:3] if opp["timeframe"] == "immediate"],
                "short_term_projects": [opp for opp in opportunities if opp["timeframe"] in ["1-2 weeks", "2-4 weeks"]][:3],
                "total_potential_value": total_opportunity_value,
                "roi_improvement_potential": (total_opportunity_value / roi_analysis["data"]["summary"]["total_spend"]) * 100 if roi_analysis["data"]["summary"]["total_spend"] > 0 else 0
            }
            
            return {
                "success": True,
                "data": {
                    "opportunities_identified": len(opportunities),
                    "total_opportunity_value": total_opportunity_value,
                    "roi_improvement_potential": action_plan["roi_improvement_potential"],
                    "opportunities": opportunities,
                    "action_plan": action_plan,
                    "opportunity_threshold": opportunity_threshold,
                    "min_potential_value": min_potential_value,
                    "analysis_date": datetime.now(UTC).isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Error identifying ROI opportunities: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to identify ROI opportunities"
            }

    @tool
    async def eliminate_low_roi_activities(
        self,
        workspace_id: str,
        roi_threshold: float = 0.0,
        min_spend_threshold: float = 100.0,
        action_mode: str = "recommend"  # "recommend" or "execute"
    ) -> Dict[str, Any]:
        """
        Cut underperforming campaigns and activities to eliminate ROI waste.
        
        Args:
            workspace_id: Target workspace ID
            roi_threshold: Minimum acceptable ROI (campaigns below this get flagged)
            min_spend_threshold: Minimum spend to consider for elimination
            action_mode: "recommend" for suggestions, "execute" for immediate action
            
        Returns:
            List of underperforming activities with elimination recommendations
        """
        try:
            logger.info(f"Identifying low ROI activities for elimination in workspace {workspace_id}")
            
            # Get detailed campaign performance
            roi_analysis = await self.calculate_channel_roi(workspace_id)
            if not roi_analysis["success"]:
                return roi_analysis
            
            channel_performance = roi_analysis["data"]["channel_performance"]
            
            elimination_candidates = []
            total_waste_identified = 0
            potential_savings = 0
            
            # Analyze each campaign for elimination potential
            for platform, channel_data in channel_performance.items():
                for campaign in channel_data["campaigns"]:
                    spend = campaign["spend"]
                    roi = campaign["roi"]
                    conversions = campaign["conversions"]
                    
                    if spend < min_spend_threshold:
                        continue  # Skip low-spend campaigns
                    
                    elimination_reasons = []
                    waste_amount = 0
                    severity = "low"
                    
                    # ROI-based elimination criteria
                    if roi < roi_threshold:
                        elimination_reasons.append(f"ROI ({roi:.1f}%) below threshold ({roi_threshold:.1f}%)")
                        waste_amount += spend * max(0, 1 - (roi + 100) / 100)  # Calculate waste
                        severity = "high" if roi < -50 else "medium"
                    
                    # Zero conversion campaigns
                    if conversions == 0 and spend > 200:
                        elimination_reasons.append("No conversions generated despite significant spend")
                        waste_amount = spend * 0.8  # Consider 80% as waste
                        severity = "critical"
                    
                    # Low efficiency indicators
                    cpa = campaign.get("cpa", 0)
                    if cpa > 0:
                        platform_avg_cpa = channel_data["total_spend"] / channel_data["total_conversions"] if channel_data["total_conversions"] > 0 else 0
                        if platform_avg_cpa > 0 and cpa > platform_avg_cpa * 2:  # CPA 2x higher than platform average
                            elimination_reasons.append(f"CPA (${cpa:.2f}) significantly above platform average (${platform_avg_cpa:.2f})")
                            waste_amount += spend * 0.3  # 30% waste estimate
                            severity = max(severity, "medium", key=["low", "medium", "high", "critical"].index)
                    
                    # Low engagement patterns
                    ctr = campaign.get("ctr", 0)
                    conversion_rate = campaign.get("conversion_rate", 0)
                    
                    if ctr < 1.0 and spend > 500:  # Low CTR with significant spend
                        elimination_reasons.append(f"Low CTR ({ctr:.2f}%) indicates poor audience targeting")
                        waste_amount += spend * 0.2
                    
                    if conversion_rate < 1.0 and campaign["clicks"] > 100:  # Low conversion rate
                        elimination_reasons.append(f"Low conversion rate ({conversion_rate:.2f}%) indicates poor landing page or offer")
                        waste_amount += spend * 0.25
                    
                    if elimination_reasons:
                        # Calculate potential savings and determine action
                        potential_monthly_savings = waste_amount * (30 / 7)  # Estimate monthly based on weekly waste
                        
                        recommended_action = self._determine_elimination_action(
                            campaign, roi, spend, conversions, severity
                        )
                        
                        elimination_candidates.append({
                            "campaign_id": campaign["id"],
                            "campaign_name": campaign["name"],
                            "platform": platform,
                            "spend": spend,
                            "roi": roi,
                            "conversions": conversions,
                            "cpa": cpa,
                            "reasons": elimination_reasons,
                            "severity": severity,
                            "waste_amount": waste_amount,
                            "potential_monthly_savings": potential_monthly_savings,
                            "recommended_action": recommended_action,
                            "confidence": self._calculate_elimination_confidence(campaign, elimination_reasons)
                        })
                        
                        total_waste_identified += waste_amount
                        potential_savings += potential_monthly_savings
            
            # Sort by potential savings (highest first)
            elimination_candidates.sort(key=lambda x: x["potential_monthly_savings"], reverse=True)
            
            # Create action plan by severity
            action_plan = {
                "immediate_eliminations": [c for c in elimination_candidates if c["severity"] == "critical"][:3],
                "review_for_elimination": [c for c in elimination_candidates if c["severity"] == "high"][:5],
                "optimization_candidates": [c for c in elimination_candidates if c["severity"] == "medium"][:5],
                "total_campaigns_flagged": len(elimination_candidates),
                "total_waste_identified": total_waste_identified,
                "potential_monthly_savings": potential_savings
            }
            
            # Generate specific recommendations
            recommendations = []
            
            if action_plan["immediate_eliminations"]:
                immediate_savings = sum(c["potential_monthly_savings"] for c in action_plan["immediate_eliminations"])
                recommendations.append(f"Immediately pause {len(action_plan['immediate_eliminations'])} critical underperformers for ${immediate_savings:,.0f}/month savings")
            
            if action_plan["review_for_elimination"]:
                review_savings = sum(c["potential_monthly_savings"] for c in action_plan["review_for_elimination"])
                recommendations.append(f"Review {len(action_plan['review_for_elimination'])} high-risk campaigns for potential ${review_savings:,.0f}/month savings")
            
            # Platform-level insights
            platform_waste = {}
            for candidate in elimination_candidates:
                platform = candidate["platform"]
                if platform not in platform_waste:
                    platform_waste[platform] = {"campaigns": 0, "waste": 0}
                platform_waste[platform]["campaigns"] += 1
                platform_waste[platform]["waste"] += candidate["waste_amount"]
            
            # Add platform-specific recommendations
            for platform, waste_data in platform_waste.items():
                if waste_data["waste"] > 1000:
                    recommendations.append(f"Focus on {platform.title()}: {waste_data['campaigns']} underperforming campaigns with ${waste_data['waste']:,.0f} waste identified")
            
            return {
                "success": True,
                "data": {
                    "elimination_candidates": elimination_candidates,
                    "action_plan": action_plan,
                    "platform_waste_summary": platform_waste,
                    "recommendations": recommendations,
                    "criteria_used": {
                        "roi_threshold": roi_threshold,
                        "min_spend_threshold": min_spend_threshold,
                        "action_mode": action_mode
                    },
                    "total_potential_savings": {
                        "weekly": total_waste_identified,
                        "monthly": potential_savings,
                        "percentage_of_spend": (total_waste_identified / roi_analysis["data"]["summary"]["total_spend"]) * 100 if roi_analysis["data"]["summary"]["total_spend"] > 0 else 0
                    },
                    "analysis_date": datetime.now(UTC).isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Error eliminating low ROI activities: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to eliminate low ROI activities"
            }

    @tool
    async def project_roi_improvements(
        self,
        workspace_id: str,
        forecast_period: str = "90d",
        optimization_scenarios: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Forecast ROI based on proposed optimizations and scenarios.
        
        Args:
            workspace_id: Target workspace ID
            forecast_period: Period to forecast (30d, 90d, 180d, 1y)
            optimization_scenarios: List of optimization scenarios to model
            
        Returns:
            ROI improvement projections with scenario comparisons
        """
        try:
            logger.info(f"Projecting ROI improvements for workspace {workspace_id}")
            
            # Parse forecast period
            if forecast_period.endswith('d'):
                forecast_days = int(forecast_period.rstrip('d'))
            elif forecast_period.endswith('y'):
                forecast_days = int(forecast_period.rstrip('y')) * 365
            else:
                forecast_days = 90
            
            # Get current performance baseline
            current_roi_analysis = await self.calculate_channel_roi(workspace_id)
            optimization_opportunities = await self.identify_roi_opportunities(workspace_id)
            elimination_analysis = await self.eliminate_low_roi_activities(workspace_id)
            
            if not current_roi_analysis["success"]:
                return current_roi_analysis
            
            baseline_performance = {
                "total_spend": current_roi_analysis["data"]["summary"]["total_spend"],
                "total_revenue": current_roi_analysis["data"]["summary"]["total_estimated_revenue"],
                "overall_roi": current_roi_analysis["data"]["summary"]["overall_roi"],
                "channel_performance": current_roi_analysis["data"]["channel_performance"]
            }
            
            # Define default optimization scenarios if none provided
            if optimization_scenarios is None:
                optimization_scenarios = [
                    {
                        "name": "Conservative Optimization",
                        "description": "Implement only high-confidence improvements",
                        "roi_improvement_factor": 0.15,  # 15% improvement
                        "budget_reallocation": 0.1,  # 10% reallocation
                        "waste_elimination": 0.5  # Eliminate 50% of identified waste
                    },
                    {
                        "name": "Balanced Growth",
                        "description": "Mix of optimization and scaling",
                        "roi_improvement_factor": 0.25,  # 25% improvement
                        "budget_reallocation": 0.2,  # 20% reallocation
                        "waste_elimination": 0.7,  # Eliminate 70% of identified waste
                        "budget_increase": 0.1  # 10% overall budget increase
                    },
                    {
                        "name": "Aggressive Expansion",
                        "description": "Maximum optimization with significant scaling",
                        "roi_improvement_factor": 0.4,  # 40% improvement
                        "budget_reallocation": 0.3,  # 30% reallocation
                        "waste_elimination": 0.8,  # Eliminate 80% of identified waste
                        "budget_increase": 0.25  # 25% overall budget increase
                    }
                ]
            
            scenario_projections = []
            
            for scenario in optimization_scenarios:
                # Calculate scenario impact
                scenario_projection = self._calculate_scenario_projection(
                    baseline_performance,
                    scenario,
                    forecast_days,
                    optimization_opportunities["data"] if optimization_opportunities["success"] else {},
                    elimination_analysis["data"] if elimination_analysis["success"] else {}
                )
                
                scenario_projections.append(scenario_projection)
            
            # Compare scenarios
            best_scenario = max(scenario_projections, key=lambda x: x["projected_roi"])
            most_efficient_scenario = max(scenario_projections, key=lambda x: x["roi_improvement_per_dollar"])
            
            # Generate implementation roadmap for best scenario
            implementation_roadmap = self._create_implementation_roadmap(
                best_scenario,
                optimization_opportunities["data"] if optimization_opportunities["success"] else {},
                elimination_analysis["data"] if elimination_analysis["success"] else {},
                forecast_days
            )
            
            # Calculate confidence intervals
            confidence_analysis = self._calculate_projection_confidence(
                baseline_performance,
                scenario_projections,
                forecast_days
            )
            
            return {
                "success": True,
                "data": {
                    "baseline_performance": baseline_performance,
                    "forecast_period": f"{forecast_days} days",
                    "scenario_projections": scenario_projections,
                    "best_scenario": best_scenario,
                    "most_efficient_scenario": most_efficient_scenario,
                    "implementation_roadmap": implementation_roadmap,
                    "confidence_analysis": confidence_analysis,
                    "key_insights": [
                        f"Best scenario projects {best_scenario['roi_improvement']:.1f}% ROI improvement",
                        f"Most efficient approach: {most_efficient_scenario['name']} with {most_efficient_scenario['roi_improvement_per_dollar']:.2f} ROI improvement per dollar spent",
                        f"Total revenue potential: ${best_scenario['projected_total_revenue'] - baseline_performance['total_revenue']:,.0f} additional revenue"
                    ],
                    "projection_date": datetime.now(UTC).isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Error projecting ROI improvements: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to project ROI improvements"
            }

    # Helper methods for calculations and analysis

    def _calculate_optimal_allocation(
        self,
        channel_performance: Dict[str, Any],
        strategy: str,
        target_roi: float,
        current_total_spend: float,
        min_budget: float,
        max_budget: float,
        max_increase: float,
        platform_locks: Dict[str, float]
    ) -> Dict[str, float]:
        """Calculate optimal budget allocation based on strategy"""
        try:
            optimized_allocation = {}
            
            # Start with locked platforms
            available_budget = current_total_spend
            for platform, locked_budget in platform_locks.items():
                optimized_allocation[platform] = locked_budget
                available_budget -= locked_budget
            
            # Get unlocked platforms for optimization
            unlocked_platforms = {p: data for p, data in channel_performance.items() if p not in platform_locks}
            
            if strategy == ROIStrategy.MAXIMIZE_EFFICIENCY.value:
                # Allocate based on ROI efficiency scores
                efficiency_scores = {}
                total_efficiency = 0
                
                for platform, data in unlocked_platforms.items():
                    # Create efficiency score combining ROI and ROAS
                    roi_score = max(data["roi"] + 100, 1)  # Normalize negative ROI
                    roas_score = data["roas"] * 50 if data["roas"] > 0 else 1
                    efficiency_score = (roi_score * 0.7 + roas_score * 0.3)
                    
                    efficiency_scores[platform] = efficiency_score
                    total_efficiency += efficiency_score
                
                # Allocate proportionally to efficiency
                for platform, score in efficiency_scores.items():
                    if total_efficiency > 0:
                        base_allocation = (score / total_efficiency) * available_budget
                        # Apply constraints
                        allocation = max(min_budget, min(base_allocation, max_budget))
                        current_spend = channel_performance[platform]["total_spend"]
                        allocation = min(allocation, current_spend * max_increase)
                        optimized_allocation[platform] = allocation
            
            elif strategy == ROIStrategy.MAXIMIZE_SCALE.value:
                # Focus on scaling platforms with proven ROI above threshold
                scalable_platforms = {p: data for p, data in unlocked_platforms.items() if data["roi"] > target_roi / 2}
                
                if scalable_platforms:
                    # Distribute based on current performance and growth potential
                    for platform, data in scalable_platforms.items():
                        current_spend = data["total_spend"]
                        # Scale up high performers
                        if data["roi"] > target_roi:
                            scale_factor = min(max_increase, 1.5)  # Up to 50% increase
                        else:
                            scale_factor = min(max_increase, 1.2)  # Up to 20% increase
                        
                        allocation = current_spend * scale_factor
                        allocation = max(min_budget, min(allocation, max_budget))
                        optimized_allocation[platform] = allocation
                    
                    # Maintain minimal budgets for others
                    for platform in unlocked_platforms:
                        if platform not in scalable_platforms:
                            optimized_allocation[platform] = max(min_budget, channel_performance[platform]["total_spend"] * 0.7)
                else:
                    # Fallback to current allocation if no scalable platforms
                    for platform, data in unlocked_platforms.items():
                        optimized_allocation[platform] = data["total_spend"]
            
            elif strategy == ROIStrategy.MINIMIZE_WASTE.value:
                # Reduce spend on underperformers, maintain performers
                for platform, data in unlocked_platforms.items():
                    current_spend = data["total_spend"]
                    roi = data["roi"]
                    
                    if roi < 0:  # Negative ROI - significant reduction
                        allocation = max(min_budget, current_spend * 0.5)
                    elif roi < target_roi * 0.5:  # Low ROI - moderate reduction
                        allocation = max(min_budget, current_spend * 0.7)
                    elif roi > target_roi:  # Good ROI - maintain or slight increase
                        allocation = min(current_spend * 1.1, max_budget)
                    else:  # Average ROI - maintain
                        allocation = current_spend
                    
                    optimized_allocation[platform] = allocation
            
            else:  # Default to balanced approach
                # Even distribution with performance weighting
                for platform, data in unlocked_platforms.items():
                    current_spend = data["total_spend"]
                    # Weight by performance but keep balanced
                    performance_weight = max(0.5, min(1.5, (data["roi"] + 100) / 100))
                    allocation = current_spend * performance_weight
                    allocation = max(min_budget, min(allocation, max_budget))
                    optimized_allocation[platform] = allocation
            
            # Ensure total doesn't exceed available budget
            total_allocated = sum(v for k, v in optimized_allocation.items() if k not in platform_locks)
            if total_allocated > available_budget:
                scale_factor = available_budget / total_allocated
                for platform in optimized_allocation:
                    if platform not in platform_locks:
                        optimized_allocation[platform] *= scale_factor
            
            return optimized_allocation
            
        except Exception as e:
            logger.error(f"Error calculating optimal allocation: {e}")
            return {platform: data["total_spend"] for platform, data in channel_performance.items()}

    def _get_reallocation_rationale(self, channel_data: Dict[str, Any], action: str, strategy: str) -> str:
        """Generate rationale for budget reallocation"""
        roi = channel_data["roi"]
        roas = channel_data["roas"]
        efficiency_index = channel_data.get("efficiency_index", 1.0)
        
        if action == "increase":
            if roi > 50:
                return f"High ROI ({roi:.1f}%) with strong ROAS ({roas:.1f}x) indicates opportunity for profitable scaling"
            elif efficiency_index > 1.2:
                return f"Efficiency index ({efficiency_index:.1f}) shows this channel outperforms its budget allocation"
            else:
                return f"Positive performance trends justify increased investment"
        else:  # decrease
            if roi < 0:
                return f"Negative ROI ({roi:.1f}%) indicates immediate need for budget reduction"
            elif roas < 1.5:
                return f"Low ROAS ({roas:.1f}x) suggests poor return on investment"
            else:
                return f"Underperforming relative to other channels in portfolio"

    def _determine_elimination_action(
        self, campaign: Dict[str, Any], roi: float, spend: float, conversions: int, severity: str
    ) -> str:
        """Determine recommended action for underperforming campaign"""
        if severity == "critical" or (roi < -50 and conversions == 0):
            return "Pause immediately"
        elif severity == "high" or roi < -20:
            return "Pause and review targeting/creative"
        elif severity == "medium" or roi < 10:
            return "Reduce budget by 50% and optimize"
        else:
            return "Monitor closely and optimize"

    def _calculate_elimination_confidence(
        self, campaign: Dict[str, Any], reasons: List[str]
    ) -> float:
        """Calculate confidence level for elimination recommendation"""
        base_confidence = 0.5
        
        # Increase confidence based on multiple negative signals
        confidence_boost = min(len(reasons) * 0.15, 0.4)  # Max 40% boost
        
        # Increase confidence for severe performance issues
        if campaign["conversions"] == 0 and campaign["spend"] > 500:
            confidence_boost += 0.2
        
        if campaign["roi"] < -50:
            confidence_boost += 0.2
        
        return min(base_confidence + confidence_boost, 0.95)

    def _calculate_scenario_projection(
        self,
        baseline: Dict[str, Any],
        scenario: Dict[str, Any],
        forecast_days: int,
        opportunities: Dict[str, Any],
        elimination_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate projection for a specific optimization scenario"""
        try:
            # Base metrics
            current_spend = baseline["total_spend"]
            current_revenue = baseline["total_revenue"]
            current_roi = baseline["overall_roi"]
            
            # Apply scenario modifications
            budget_increase_factor = 1.0 + scenario.get("budget_increase", 0.0)
            roi_improvement_factor = 1.0 + scenario.get("roi_improvement_factor", 0.0)
            waste_elimination_factor = scenario.get("waste_elimination", 0.0)
            
            # Calculate waste savings
            waste_savings = 0
            if elimination_data and "total_potential_savings" in elimination_data:
                monthly_waste = elimination_data["total_potential_savings"]["monthly"]
                waste_savings = monthly_waste * (forecast_days / 30) * waste_elimination_factor
            
            # Calculate opportunity value
            opportunity_value = 0
            if opportunities and "total_opportunity_value" in opportunities:
                opportunity_value = opportunities["total_opportunity_value"] * scenario.get("budget_reallocation", 0.2)
            
            # Project spending and revenue
            projected_spend = current_spend * budget_increase_factor - waste_savings
            projected_spend = max(projected_spend, current_spend * 0.5)  # Don't reduce below 50%
            
            # Revenue projection with diminishing returns for large increases
            if budget_increase_factor > 1.0:
                # Apply diminishing returns
                excess_budget = current_spend * (budget_increase_factor - 1.0)
                diminishing_factor = max(0.6, 1.0 - (budget_increase_factor - 1.0) * 0.3)
                projected_revenue = current_revenue + (excess_budget * (current_revenue / current_spend) * diminishing_factor)
            else:
                projected_revenue = current_revenue
            
            # Apply ROI improvements
            projected_revenue *= roi_improvement_factor
            
            # Add opportunity value
            projected_revenue += opportunity_value
            
            # Calculate projected ROI
            projected_roi = ((projected_revenue / projected_spend) - 1) * 100 if projected_spend > 0 else 0
            roi_improvement = projected_roi - current_roi
            
            # Scale to forecast period
            daily_current_spend = current_spend / 7  # Assuming weekly baseline
            daily_projected_spend = projected_spend / 7
            
            forecast_total_spend = daily_projected_spend * forecast_days
            forecast_total_revenue = (projected_revenue / projected_spend) * forecast_total_spend if projected_spend > 0 else 0
            
            return {
                "name": scenario["name"],
                "description": scenario["description"],
                "projected_spend": forecast_total_spend,
                "projected_revenue": forecast_total_revenue,
                "projected_total_revenue": forecast_total_revenue,
                "projected_roi": projected_roi,
                "roi_improvement": roi_improvement,
                "roi_improvement_per_dollar": roi_improvement / (projected_spend - current_spend) if projected_spend != current_spend else 0,
                "waste_savings": waste_savings,
                "opportunity_value_captured": opportunity_value,
                "scenario_parameters": scenario
            }
            
        except Exception as e:
            logger.error(f"Error calculating scenario projection: {e}")
            return {
                "name": scenario.get("name", "Unknown"),
                "error": str(e),
                "projected_roi": 0,
                "roi_improvement": 0
            }

    def _create_implementation_roadmap(
        self,
        best_scenario: Dict[str, Any],
        opportunities: Dict[str, Any],
        elimination_data: Dict[str, Any],
        forecast_days: int
    ) -> Dict[str, Any]:
        """Create implementation roadmap for the best scenario"""
        roadmap = {
            "phase_1_immediate": [],
            "phase_2_short_term": [],
            "phase_3_scale": [],
            "success_metrics": [],
            "timeline": f"{forecast_days} days total implementation"
        }
        
        # Phase 1: Immediate wins (Week 1-2)
        if elimination_data and "action_plan" in elimination_data:
            immediate_eliminations = elimination_data["action_plan"].get("immediate_eliminations", [])
            for elimination in immediate_eliminations[:3]:
                roadmap["phase_1_immediate"].append({
                    "action": f"Pause {elimination['campaign_name']}",
                    "expected_savings": f"${elimination['potential_monthly_savings']:,.0f}/month",
                    "timeline": "Immediate"
                })
        
        # Phase 2: Short-term optimization (Week 3-6)
        if opportunities and "opportunities" in opportunities:
            quick_opportunities = [opp for opp in opportunities["opportunities"] if opp["implementation_effort"] in ["low", "medium"]][:3]
            for opp in quick_opportunities:
                roadmap["phase_2_short_term"].append({
                    "action": opp["title"],
                    "expected_value": f"${opp['potential_value']:,.0f}",
                    "timeline": opp["timeframe"]
                })
        
        # Phase 3: Scale and expand (Week 7+)
        if opportunities and "opportunities" in opportunities:
            scale_opportunities = [opp for opp in opportunities["opportunities"] if opp["type"] == "scaling_high_performers"][:2]
            for opp in scale_opportunities:
                roadmap["phase_3_scale"].append({
                    "action": opp["title"],
                    "expected_value": f"${opp['potential_value']:,.0f}",
                    "timeline": opp["timeframe"]
                })
        
        # Success metrics
        roadmap["success_metrics"] = [
            f"ROI improvement: {best_scenario['roi_improvement']:.1f}%",
            f"Revenue increase: ${best_scenario['projected_total_revenue'] - best_scenario.get('baseline_revenue', 0):,.0f}",
            f"Cost optimization: ${best_scenario.get('waste_savings', 0):,.0f} waste elimination"
        ]
        
        return roadmap

    def _calculate_projection_confidence(
        self,
        baseline: Dict[str, Any],
        scenarios: List[Dict[str, Any]],
        forecast_days: int
    ) -> Dict[str, Any]:
        """Calculate confidence intervals for projections"""
        # Simplified confidence calculation based on variance and time horizon
        base_confidence = 0.8
        
        # Reduce confidence for longer forecasts
        time_factor = max(0.5, 1.0 - (forecast_days - 30) / 365 * 0.3)
        
        # Calculate scenario variance
        roi_values = [s["projected_roi"] for s in scenarios if "projected_roi" in s]
        roi_variance = max(roi_values) - min(roi_values) if roi_values else 0
        variance_factor = max(0.7, 1.0 - roi_variance / 100)
        
        final_confidence = base_confidence * time_factor * variance_factor
        
        return {
            "confidence_level": final_confidence * 100,
            "time_horizon_impact": time_factor,
            "scenario_variance": roi_variance,
            "reliability_factors": {
                "data_quality": "high",  # Based on real campaign data
                "market_stability": "medium",  # General market assumption
                "implementation_risk": "medium"  # Depends on execution
            }
        }


# Initialize the agent for use
async def get_roi_maximizer_agent(session: AsyncSession) -> ROIMaximizerAgent:
    """Factory function to create a ROIMaximizerAgent instance"""
    return ROIMaximizerAgent(session)