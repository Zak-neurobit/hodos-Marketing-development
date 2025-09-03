"""Platform Mixins - Specialized capabilities for different marketing platforms

This module provides mixins for platform-specific functionality, eliminating duplication
across platform agents while maintaining specialized features for each platform.

Key Features:
- Platform-specific API integrations
- Standardized campaign management
- Unified audience targeting
- Common creative management
- Performance tracking
- Budget optimization
"""

import asyncio
import json
import logging
from abc import ABC, abstractmethod
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Dict, List, Optional, Protocol, Union
from enum import Enum

# Optional dependencies with fallbacks
try:
    from loguru import logger
except ImportError:
    logger = logging.getLogger(__name__)

try:
    from sqlalchemy.ext.asyncio import AsyncSession
    SQLALCHEMY_AVAILABLE = True
except ImportError:
    AsyncSession = None
    SQLALCHEMY_AVAILABLE = False


class CampaignObjective(Enum):
    """Standard campaign objectives across platforms."""
    AWARENESS = "awareness"
    TRAFFIC = "traffic"
    ENGAGEMENT = "engagement"
    LEAD_GENERATION = "lead_generation"
    CONVERSIONS = "conversions"
    SALES = "sales"
    APP_INSTALLS = "app_installs"
    VIDEO_VIEWS = "video_views"
    REACH = "reach"
    BRAND_AWARENESS = "brand_awareness"


class BiddingStrategy(Enum):
    """Standard bidding strategies across platforms."""
    AUTOMATIC = "automatic"
    MANUAL_CPC = "manual_cpc"
    MAXIMIZE_CLICKS = "maximize_clicks"
    MAXIMIZE_CONVERSIONS = "maximize_conversions"
    TARGET_CPA = "target_cpa"
    TARGET_ROAS = "target_roas"
    COST_PER_MILLE = "cost_per_mille"
    COST_PER_VIEW = "cost_per_view"


class AudienceTargetingMixin:
    """Mixin for audience targeting capabilities across platforms."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.targeting_capabilities = {
            "demographics": True,
            "interests": True,
            "behaviors": True,
            "custom_audiences": True,
            "lookalike_audiences": True,
            "location": True,
            "device": True,
            "placement": True,
        }
    
    def create_demographic_targeting(
        self,
        age_min: Optional[int] = None,
        age_max: Optional[int] = None,
        genders: Optional[List[str]] = None,
        locations: Optional[List[str]] = None,
        languages: Optional[List[str]] = None,
        education_levels: Optional[List[str]] = None,
        relationship_statuses: Optional[List[str]] = None,
        income_levels: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Create demographic targeting configuration."""
        targeting = {}
        
        if age_min is not None or age_max is not None:
            targeting["age_range"] = {
                "min": age_min or 18,
                "max": age_max or 65
            }
        
        if genders:
            targeting["genders"] = genders
        
        if locations:
            targeting["locations"] = self._process_location_targeting(locations)
        
        if languages:
            targeting["languages"] = languages
        
        if education_levels:
            targeting["education_levels"] = education_levels
        
        if relationship_statuses:
            targeting["relationship_statuses"] = relationship_statuses
        
        if income_levels:
            targeting["income_levels"] = income_levels
        
        return targeting
    
    def create_interest_targeting(
        self,
        interests: List[str],
        interest_categories: Optional[List[str]] = None,
        behaviors: Optional[List[str]] = None,
        exclude_interests: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Create interest-based targeting configuration."""
        return {
            "interests": interests,
            "interest_categories": interest_categories or [],
            "behaviors": behaviors or [],
            "exclude_interests": exclude_interests or [],
        }
    
    def create_custom_audience_targeting(
        self,
        customer_lists: Optional[List[str]] = None,
        website_visitors: Optional[Dict[str, Any]] = None,
        app_users: Optional[Dict[str, Any]] = None,
        engagement_audiences: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Create custom audience targeting configuration."""
        targeting = {}
        
        if customer_lists:
            targeting["customer_lists"] = customer_lists
        
        if website_visitors:
            targeting["website_visitors"] = {
                "pixel_id": website_visitors.get("pixel_id"),
                "url_contains": website_visitors.get("url_contains", []),
                "time_window": website_visitors.get("time_window", 30)
            }
        
        if app_users:
            targeting["app_users"] = app_users
        
        if engagement_audiences:
            targeting["engagement_audiences"] = engagement_audiences
        
        return targeting
    
    def create_lookalike_audience(
        self,
        source_audience: str,
        similarity_percentage: int = 1,
        country: str = "US",
        audience_size: str = "medium",
    ) -> Dict[str, Any]:
        """Create lookalike audience configuration."""
        return {
            "source_audience": source_audience,
            "similarity_percentage": min(10, max(1, similarity_percentage)),
            "country": country,
            "audience_size": audience_size,
            "estimated_reach": self._estimate_lookalike_reach(
                similarity_percentage, country, audience_size
            ),
        }
    
    def _process_location_targeting(self, locations: List[str]) -> List[Dict[str, Any]]:
        """Process location targeting into platform-specific format."""
        processed_locations = []
        
        for location in locations:
            if "," in location:  # City, State format
                city, state = location.split(",", 1)
                processed_locations.append({
                    "type": "city",
                    "name": city.strip(),
                    "state": state.strip(),
                })
            elif location.upper() in ["US", "CA", "UK", "AU"]:  # Country codes
                processed_locations.append({
                    "type": "country",
                    "code": location.upper(),
                })
            else:  # Assume state/region
                processed_locations.append({
                    "type": "region",
                    "name": location,
                })
        
        return processed_locations
    
    def _estimate_lookalike_reach(
        self, similarity: int, country: str, size: str
    ) -> Dict[str, int]:
        """Estimate lookalike audience reach."""
        base_reach = {
            "US": 200000000,
            "CA": 30000000,
            "UK": 55000000,
            "AU": 20000000,
        }.get(country, 50000000)
        
        similarity_factor = (11 - similarity) / 10  # Higher similarity = smaller reach
        size_factor = {"small": 0.5, "medium": 1.0, "large": 2.0}.get(size, 1.0)
        
        estimated = int(base_reach * similarity_factor * size_factor * 0.01)
        
        return {
            "min_reach": int(estimated * 0.8),
            "max_reach": int(estimated * 1.2),
            "estimated": estimated,
        }


class CampaignManagementMixin:
    """Mixin for campaign management capabilities across platforms."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.campaign_types = ["search", "display", "video", "shopping", "app", "local"]
        self.supported_objectives = list(CampaignObjective)
        self.supported_bidding_strategies = list(BiddingStrategy)
    
    def create_campaign_structure(
        self,
        campaign_name: str,
        objective: CampaignObjective,
        budget_type: str = "daily",  # daily, lifetime, campaign
        budget_amount: float = 100.0,
        bidding_strategy: BiddingStrategy = BiddingStrategy.AUTOMATIC,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        target_locations: Optional[List[str]] = None,
        target_audiences: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Create standardized campaign structure."""
        start_date = start_date or datetime.now(UTC)
        
        return {
            "campaign": {
                "name": campaign_name,
                "objective": objective.value,
                "status": "draft",
                "budget": {
                    "type": budget_type,
                    "amount": float(budget_amount),
                    "currency": "USD",
                },
                "bidding_strategy": bidding_strategy.value,
                "schedule": {
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat() if end_date else None,
                    "timezone": "UTC",
                },
                "targeting": {
                    "locations": target_locations or ["US"],
                    "audiences": target_audiences or {},
                },
                "created_at": datetime.now(UTC).isoformat(),
            }
        }
    
    def optimize_campaign_budget(
        self,
        campaign_data: Dict[str, Any],
        performance_metrics: Dict[str, float],
        optimization_goal: str = "roas",  # roas, cpa, clicks, conversions
    ) -> Dict[str, Any]:
        """Optimize campaign budget based on performance."""
        current_budget = campaign_data.get("budget", {}).get("amount", 100.0)
        
        # Calculate performance scores
        performance_score = self._calculate_performance_score(
            performance_metrics, optimization_goal
        )
        
        # Determine budget adjustment
        if performance_score > 0.8:  # High performing
            budget_multiplier = 1.25
            recommendation = "increase"
        elif performance_score > 0.6:  # Good performing
            budget_multiplier = 1.1
            recommendation = "slight_increase"
        elif performance_score > 0.4:  # Average performing
            budget_multiplier = 1.0
            recommendation = "maintain"
        elif performance_score > 0.2:  # Poor performing
            budget_multiplier = 0.8
            recommendation = "decrease"
        else:  # Very poor performing
            budget_multiplier = 0.5
            recommendation = "significant_decrease"
        
        new_budget = current_budget * budget_multiplier
        
        return {
            "current_budget": current_budget,
            "recommended_budget": round(new_budget, 2),
            "budget_change": round(new_budget - current_budget, 2),
            "budget_change_percentage": round((budget_multiplier - 1) * 100, 1),
            "recommendation": recommendation,
            "performance_score": round(performance_score, 3),
            "reasoning": self._explain_budget_recommendation(
                performance_score, optimization_goal, performance_metrics
            ),
        }
    
    def _calculate_performance_score(
        self, metrics: Dict[str, float], goal: str
    ) -> float:
        """Calculate normalized performance score."""
        if goal == "roas":
            roas = metrics.get("roas", 0.0)
            return min(1.0, roas / 4.0)  # ROAS of 4.0 = perfect score
        elif goal == "cpa":
            target_cpa = metrics.get("target_cpa", 50.0)
            actual_cpa = metrics.get("cpa", target_cpa)
            return max(0.0, min(1.0, target_cpa / actual_cpa))
        elif goal == "clicks":
            ctr = metrics.get("ctr", 0.01)
            return min(1.0, ctr / 0.05)  # 5% CTR = perfect score
        elif goal == "conversions":
            conversion_rate = metrics.get("conversion_rate", 0.01)
            return min(1.0, conversion_rate / 0.1)  # 10% conversion = perfect score
        else:
            # Generic performance based on multiple metrics
            factors = []
            if "roas" in metrics:
                factors.append(min(1.0, metrics["roas"] / 2.0))
            if "ctr" in metrics:
                factors.append(min(1.0, metrics["ctr"] / 0.03))
            if "conversion_rate" in metrics:
                factors.append(min(1.0, metrics["conversion_rate"] / 0.05))
            
            return sum(factors) / len(factors) if factors else 0.5
    
    def _explain_budget_recommendation(
        self, score: float, goal: str, metrics: Dict[str, float]
    ) -> str:
        """Generate explanation for budget recommendation."""
        if score > 0.8:
            return f"Excellent {goal} performance. Recommend increasing budget to scale successful campaign."
        elif score > 0.6:
            return f"Good {goal} performance. Gradual budget increase recommended."
        elif score > 0.4:
            return f"Average {goal} performance. Maintain current budget while optimizing."
        elif score > 0.2:
            return f"Below target {goal} performance. Consider reducing budget or improving targeting."
        else:
            return f"Poor {goal} performance. Significant budget reduction or campaign restructuring needed."


class CreativeManagementMixin:
    """Mixin for creative and ad management capabilities."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.creative_formats = ["image", "video", "carousel", "collection", "text"]
        self.supported_dimensions = {
            "square": {"width": 1080, "height": 1080},
            "landscape": {"width": 1200, "height": 628},
            "portrait": {"width": 1080, "height": 1350},
            "story": {"width": 1080, "height": 1920},
        }
    
    def generate_ad_creative(
        self,
        creative_type: str,
        brand_guidelines: Dict[str, Any],
        target_audience: Dict[str, Any],
        campaign_objective: str,
        product_info: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Generate ad creative based on specifications."""
        creative_config = {
            "type": creative_type,
            "objective": campaign_objective,
            "target_audience": target_audience,
            "created_at": datetime.now(UTC).isoformat(),
        }
        
        if creative_type == "text":
            creative_config.update(self._generate_text_creative(
                brand_guidelines, target_audience, campaign_objective, product_info
            ))
        elif creative_type == "image":
            creative_config.update(self._generate_image_creative(
                brand_guidelines, target_audience, campaign_objective, product_info
            ))
        elif creative_type == "video":
            creative_config.update(self._generate_video_creative(
                brand_guidelines, target_audience, campaign_objective, product_info
            ))
        elif creative_type == "carousel":
            creative_config.update(self._generate_carousel_creative(
                brand_guidelines, target_audience, campaign_objective, product_info
            ))
        
        return creative_config
    
    def _generate_text_creative(
        self,
        brand_guidelines: Dict[str, Any],
        target_audience: Dict[str, Any],
        objective: str,
        product_info: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Generate text-based ad creative."""
        brand_name = brand_guidelines.get("brand_name", "Your Business")
        tone = brand_guidelines.get("tone", "professional")
        
        # Generate headlines based on objective
        headlines = self._generate_headlines(objective, brand_name, product_info)
        descriptions = self._generate_descriptions(objective, brand_name, product_info, tone)
        
        return {
            "headlines": headlines[:5],  # Limit to 5 headlines
            "descriptions": descriptions[:3],  # Limit to 3 descriptions
            "call_to_action": self._generate_cta(objective),
            "tone": tone,
            "character_limits": {
                "headline": 30,
                "description": 90,
            },
        }
    
    def _generate_image_creative(
        self,
        brand_guidelines: Dict[str, Any],
        target_audience: Dict[str, Any],
        objective: str,
        product_info: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Generate image ad creative specifications."""
        return {
            "image_requirements": {
                "dimensions": self.supported_dimensions["landscape"],
                "format": "jpg",
                "max_file_size": "5MB",
                "min_resolution": "1200x628",
            },
            "design_elements": {
                "brand_colors": brand_guidelines.get("colors", ["#000000", "#FFFFFF"]),
                "fonts": brand_guidelines.get("fonts", ["Arial", "Helvetica"]),
                "logo_placement": "top-right",
                "text_overlay": True,
            },
            "content_suggestions": {
                "primary_text": f"Discover {brand_guidelines.get('brand_name', 'Our Products')}",
                "secondary_text": "Limited time offer - Act now!",
                "call_to_action": self._generate_cta(objective),
            },
        }
    
    def _generate_video_creative(
        self,
        brand_guidelines: Dict[str, Any],
        target_audience: Dict[str, Any],
        objective: str,
        product_info: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Generate video ad creative specifications."""
        return {
            "video_requirements": {
                "duration": {"min": 15, "max": 60},
                "aspect_ratio": "16:9",
                "resolution": "1920x1080",
                "format": "mp4",
                "max_file_size": "100MB",
            },
            "script_elements": {
                "hook": f"Transform your {target_audience.get('interests', ['business'])[0] if target_audience.get('interests') else 'business'}",
                "problem_statement": "Are you struggling with...",
                "solution": f"{brand_guidelines.get('brand_name')} provides...",
                "call_to_action": self._generate_cta(objective),
            },
            "production_notes": {
                "music": "upbeat, branded",
                "pacing": "fast-paced for social media",
                "text_overlay": True,
                "subtitles": "recommended",
            },
        }
    
    def _generate_carousel_creative(
        self,
        brand_guidelines: Dict[str, Any],
        target_audience: Dict[str, Any],
        objective: str,
        product_info: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Generate carousel ad creative specifications."""
        return {
            "carousel_requirements": {
                "min_cards": 2,
                "max_cards": 10,
                "image_dimensions": self.supported_dimensions["square"],
                "format": "jpg",
            },
            "card_suggestions": [
                {
                    "card_number": 1,
                    "content": "Introduction/Hero image",
                    "text": f"Meet {brand_guidelines.get('brand_name')}",
                },
                {
                    "card_number": 2,
                    "content": "Product/Service showcase",
                    "text": "Our solutions include...",
                },
                {
                    "card_number": 3,
                    "content": "Benefits highlight",
                    "text": "Why choose us?",
                },
                {
                    "card_number": 4,
                    "content": "Call to action",
                    "text": self._generate_cta(objective),
                },
            ],
        }
    
    def _generate_headlines(
        self, objective: str, brand_name: str, product_info: Optional[Dict[str, Any]]
    ) -> List[str]:
        """Generate headlines based on campaign objective."""
        product_name = product_info.get("name") if product_info else "Product"
        
        headline_templates = {
            "awareness": [
                f"Discover {brand_name}",
                f"Meet Your New {product_name}",
                f"{brand_name} - Innovation You Can Trust",
                f"Experience {brand_name} Today",
                f"Introducing {product_name}",
            ],
            "traffic": [
                f"Visit {brand_name} Now",
                f"Explore {product_name} Online",
                f"Click to Learn More",
                f"See What's New at {brand_name}",
                f"Browse Our {product_name} Collection",
            ],
            "conversions": [
                f"Get {product_name} Today",
                f"Start Your {brand_name} Journey",
                f"Order {product_name} Now",
                f"Join Thousands Using {brand_name}",
                f"Try {product_name} Risk-Free",
            ],
            "lead_generation": [
                f"Free {product_name} Consultation",
                f"Get Your {brand_name} Quote",
                f"Download Our {product_name} Guide",
                f"Schedule a {brand_name} Demo",
                f"Claim Your Free {product_name}",
            ],
        }
        
        return headline_templates.get(objective, headline_templates["awareness"])
    
    def _generate_descriptions(
        self, objective: str, brand_name: str, product_info: Optional[Dict[str, Any]], tone: str
    ) -> List[str]:
        """Generate descriptions based on campaign objective and tone."""
        product_name = product_info.get("name") if product_info else "our solution"
        
        if tone == "professional":
            descriptions = [
                f"{brand_name} delivers premium {product_name} with unmatched quality and service.",
                f"Trust {brand_name} for reliable {product_name} that exceeds expectations.",
                f"Industry-leading {product_name} from {brand_name}. Experience the difference.",
            ]
        elif tone == "casual":
            descriptions = [
                f"Love {product_name}? You'll love {brand_name} even more!",
                f"{brand_name} makes {product_name} simple, fun, and affordable.",
                f"Ready for amazing {product_name}? {brand_name} has you covered!",
            ]
        elif tone == "urgent":
            descriptions = [
                f"Limited time: Get {product_name} from {brand_name} before it's gone!",
                f"Don't miss out! {brand_name}'s {product_name} offer ends soon.",
                f"Act fast: {brand_name}'s exclusive {product_name} deal won't last!",
            ]
        else:  # Default professional
            descriptions = [
                f"Discover why customers choose {brand_name} for {product_name}.",
                f"{brand_name} offers exceptional {product_name} with proven results.",
                f"Transform your experience with {brand_name}'s {product_name}.",
            ]
        
        return descriptions
    
    def _generate_cta(self, objective: str) -> str:
        """Generate call-to-action based on objective."""
        cta_mapping = {
            "awareness": "Learn More",
            "traffic": "Visit Website",
            "engagement": "Get Involved",
            "lead_generation": "Get Quote",
            "conversions": "Buy Now",
            "sales": "Shop Now",
            "app_installs": "Install App",
            "video_views": "Watch Video",
        }
        
        return cta_mapping.get(objective, "Learn More")


class PerformanceTrackingMixin:
    """Mixin for performance tracking and analytics capabilities."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.tracked_metrics = [
            "impressions", "clicks", "ctr", "cost", "cpc", "conversions",
            "conversion_rate", "revenue", "roas", "reach", "frequency"
        ]
    
    def track_campaign_performance(
        self,
        campaign_id: str,
        date_range: Dict[str, str],
        metrics: Optional[List[str]] = None,
        breakdown_by: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Track and analyze campaign performance."""
        metrics = metrics or self.tracked_metrics
        breakdown_by = breakdown_by or ["date"]
        
        # Mock performance data (replace with actual API calls)
        performance_data = self._generate_performance_data(
            campaign_id, date_range, metrics, breakdown_by
        )
        
        # Calculate performance insights
        insights = self._analyze_performance_trends(performance_data)
        
        return {
            "campaign_id": campaign_id,
            "date_range": date_range,
            "metrics": performance_data,
            "insights": insights,
            "recommendations": self._generate_performance_recommendations(insights),
            "generated_at": datetime.now(UTC).isoformat(),
        }
    
    def _generate_performance_data(
        self,
        campaign_id: str,
        date_range: Dict[str, str],
        metrics: List[str],
        breakdown_by: List[str],
    ) -> Dict[str, Any]:
        """Generate mock performance data (replace with actual API integration)."""
        import random
        
        # Generate daily data points
        start_date = datetime.fromisoformat(date_range["start_date"].replace("Z", "+00:00"))
        end_date = datetime.fromisoformat(date_range["end_date"].replace("Z", "+00:00"))
        
        daily_data = []
        current_date = start_date
        
        while current_date <= end_date:
            day_data = {"date": current_date.date().isoformat()}
            
            # Generate realistic metrics
            impressions = random.randint(1000, 10000)
            clicks = random.randint(10, int(impressions * 0.05))
            cost = round(random.uniform(50, 500), 2)
            conversions = random.randint(0, int(clicks * 0.1))
            revenue = round(conversions * random.uniform(20, 200), 2)
            
            if "impressions" in metrics:
                day_data["impressions"] = impressions
            if "clicks" in metrics:
                day_data["clicks"] = clicks
            if "ctr" in metrics:
                day_data["ctr"] = round(clicks / impressions * 100, 2)
            if "cost" in metrics:
                day_data["cost"] = cost
            if "cpc" in metrics:
                day_data["cpc"] = round(cost / clicks, 2) if clicks > 0 else 0
            if "conversions" in metrics:
                day_data["conversions"] = conversions
            if "conversion_rate" in metrics:
                day_data["conversion_rate"] = round(conversions / clicks * 100, 2) if clicks > 0 else 0
            if "revenue" in metrics:
                day_data["revenue"] = revenue
            if "roas" in metrics:
                day_data["roas"] = round(revenue / cost, 2) if cost > 0 else 0
            
            daily_data.append(day_data)
            current_date += timedelta(days=1)
        
        # Calculate totals and averages
        totals = {}
        for metric in metrics:
            if metric in ["ctr", "cpc", "conversion_rate", "roas"]:
                # Calculate weighted averages
                if metric == "ctr":
                    total_clicks = sum(d.get("clicks", 0) for d in daily_data)
                    total_impressions = sum(d.get("impressions", 0) for d in daily_data)
                    totals[metric] = round(total_clicks / total_impressions * 100, 2) if total_impressions > 0 else 0
                elif metric == "conversion_rate":
                    total_conversions = sum(d.get("conversions", 0) for d in daily_data)
                    total_clicks = sum(d.get("clicks", 0) for d in daily_data)
                    totals[metric] = round(total_conversions / total_clicks * 100, 2) if total_clicks > 0 else 0
                else:
                    totals[metric] = round(sum(d.get(metric, 0) for d in daily_data) / len(daily_data), 2)
            else:
                totals[metric] = sum(d.get(metric, 0) for d in daily_data)
        
        return {
            "daily_breakdown": daily_data,
            "totals": totals,
            "date_range": date_range,
        }
    
    def _analyze_performance_trends(self, performance_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze performance trends and patterns."""
        daily_data = performance_data["daily_breakdown"]
        insights = {}
        
        # Trend analysis
        if len(daily_data) > 1:
            # Calculate trends for key metrics
            for metric in ["ctr", "cpc", "conversion_rate", "roas"]:
                if metric in daily_data[0]:
                    values = [day.get(metric, 0) for day in daily_data]
                    trend = self._calculate_trend(values)
                    insights[f"{metric}_trend"] = trend
        
        # Performance classification
        totals = performance_data["totals"]
        
        # CTR performance
        ctr = totals.get("ctr", 0)
        if ctr > 3.0:
            insights["ctr_performance"] = "excellent"
        elif ctr > 2.0:
            insights["ctr_performance"] = "good"
        elif ctr > 1.0:
            insights["ctr_performance"] = "average"
        else:
            insights["ctr_performance"] = "poor"
        
        # ROAS performance
        roas = totals.get("roas", 0)
        if roas > 4.0:
            insights["roas_performance"] = "excellent"
        elif roas > 2.0:
            insights["roas_performance"] = "good"
        elif roas > 1.0:
            insights["roas_performance"] = "profitable"
        else:
            insights["roas_performance"] = "unprofitable"
        
        return insights
    
    def _calculate_trend(self, values: List[float]) -> str:
        """Calculate trend direction from a series of values."""
        if len(values) < 2:
            return "insufficient_data"
        
        # Simple linear trend calculation
        x = list(range(len(values)))
        n = len(values)
        
        sum_x = sum(x)
        sum_y = sum(values)
        sum_xy = sum(x[i] * values[i] for i in range(n))
        sum_x2 = sum(x[i] ** 2 for i in range(n))
        
        slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x ** 2)
        
        if slope > 0.1:
            return "improving"
        elif slope < -0.1:
            return "declining"
        else:
            return "stable"
    
    def _generate_performance_recommendations(self, insights: Dict[str, Any]) -> List[str]:
        """Generate actionable performance recommendations."""
        recommendations = []
        
        # CTR recommendations
        ctr_performance = insights.get("ctr_performance")
        if ctr_performance == "poor":
            recommendations.append("Consider refreshing ad creatives or adjusting targeting to improve click-through rate")
        elif ctr_performance == "excellent":
            recommendations.append("CTR is performing excellently. Consider increasing budget to scale")
        
        # ROAS recommendations
        roas_performance = insights.get("roas_performance")
        if roas_performance == "unprofitable":
            recommendations.append("ROAS is below break-even. Review targeting, bidding strategy, or pause campaign")
        elif roas_performance == "excellent":
            recommendations.append("Excellent ROAS performance. Increase budget and expand successful targeting")
        
        # Trend-based recommendations
        for metric, trend in insights.items():
            if metric.endswith("_trend"):
                base_metric = metric.replace("_trend", "")
                if trend == "declining":
                    recommendations.append(f"{base_metric.upper()} is declining. Monitor closely and consider optimization")
                elif trend == "improving":
                    recommendations.append(f"{base_metric.upper()} is improving. Continue current strategy")
        
        return recommendations[:5]  # Limit to top 5 recommendations


class BudgetOptimizationMixin:
    """Mixin for budget optimization and bid management capabilities."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.optimization_strategies = [
            "maximize_conversions",
            "target_cpa",
            "target_roas",
            "maximize_clicks",
            "manual_cpc",
        ]
    
    def optimize_bidding_strategy(
        self,
        current_performance: Dict[str, float],
        campaign_objective: str,
        budget_constraints: Dict[str, float],
        historical_data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Optimize bidding strategy based on performance and constraints."""
        # Analyze current performance
        performance_analysis = self._analyze_bidding_performance(current_performance)
        
        # Determine optimal bidding strategy
        recommended_strategy = self._recommend_bidding_strategy(
            performance_analysis, campaign_objective, budget_constraints
        )
        
        # Calculate bid adjustments
        bid_adjustments = self._calculate_bid_adjustments(
            current_performance, recommended_strategy, historical_data
        )
        
        return {
            "current_strategy_analysis": performance_analysis,
            "recommended_strategy": recommended_strategy,
            "bid_adjustments": bid_adjustments,
            "expected_impact": self._estimate_optimization_impact(
                current_performance, recommended_strategy
            ),
            "implementation_priority": "high" if performance_analysis["efficiency_score"] < 0.6 else "medium",
        }
    
    def _analyze_bidding_performance(self, performance: Dict[str, float]) -> Dict[str, Any]:
        """Analyze current bidding performance."""
        cpc = performance.get("cpc", 0)
        cpa = performance.get("cpa", 0)
        roas = performance.get("roas", 0)
        conversion_rate = performance.get("conversion_rate", 0)
        
        # Calculate efficiency scores
        cpc_efficiency = min(1.0, 2.0 / cpc) if cpc > 0 else 0  # $2 CPC = 100% efficiency
        cpa_efficiency = min(1.0, 50.0 / cpa) if cpa > 0 else 0  # $50 CPA = 100% efficiency
        roas_efficiency = min(1.0, roas / 3.0) if roas > 0 else 0  # 3.0 ROAS = 100% efficiency
        
        overall_efficiency = (cpc_efficiency + cpa_efficiency + roas_efficiency) / 3
        
        return {
            "cpc_efficiency": round(cpc_efficiency, 3),
            "cpa_efficiency": round(cpa_efficiency, 3),
            "roas_efficiency": round(roas_efficiency, 3),
            "efficiency_score": round(overall_efficiency, 3),
            "performance_tier": self._categorize_performance(overall_efficiency),
            "primary_bottleneck": self._identify_bottleneck(performance),
        }
    
    def _recommend_bidding_strategy(
        self,
        analysis: Dict[str, Any],
        objective: str,
        constraints: Dict[str, float],
    ) -> Dict[str, Any]:
        """Recommend optimal bidding strategy."""
        efficiency_score = analysis["efficiency_score"]
        bottleneck = analysis["primary_bottleneck"]
        
        # Strategy recommendation logic
        if objective == "conversions" and efficiency_score > 0.7:
            strategy = "maximize_conversions"
            reason = "High efficiency allows for conversion maximization"
        elif objective == "conversions" and constraints.get("target_cpa"):
            strategy = "target_cpa"
            reason = "CPA constraint requires target CPA bidding"
        elif objective == "sales" and constraints.get("target_roas"):
            strategy = "target_roas"
            reason = "ROAS constraint requires target ROAS bidding"
        elif objective == "traffic":
            strategy = "maximize_clicks"
            reason = "Traffic objective best served by click maximization"
        elif bottleneck == "high_cpc":
            strategy = "manual_cpc"
            reason = "High CPC requires manual bid control"
        else:
            strategy = "maximize_conversions"
            reason = "Default strategy for balanced performance"
        
        # Calculate strategy parameters
        parameters = self._calculate_strategy_parameters(strategy, constraints, analysis)
        
        return {
            "strategy": strategy,
            "reason": reason,
            "parameters": parameters,
            "confidence_level": self._calculate_recommendation_confidence(analysis),
        }
    
    def _calculate_bid_adjustments(
        self,
        performance: Dict[str, float],
        strategy: Dict[str, Any],
        historical_data: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Calculate specific bid adjustments."""
        adjustments = {
            "device": {},
            "location": {},
            "time_of_day": {},
            "audience": {},
        }
        
        # Device adjustments (mock data - replace with actual analysis)
        adjustments["device"] = {
            "mobile": 0.9,  # -10% for mobile
            "tablet": 0.8,  # -20% for tablet
            "desktop": 1.0,  # Baseline
        }
        
        # Location adjustments (mock data)
        adjustments["location"] = {
            "high_performing_cities": 1.2,  # +20% for top performers
            "average_cities": 1.0,  # Baseline
            "low_performing_cities": 0.7,  # -30% for poor performers
        }
        
        # Time-based adjustments (mock data)
        adjustments["time_of_day"] = {
            "peak_hours": 1.3,  # +30% during peak conversion times
            "business_hours": 1.0,  # Baseline
            "off_hours": 0.6,  # -40% during low-performance times
        }
        
        return adjustments
    
    def _categorize_performance(self, efficiency_score: float) -> str:
        """Categorize performance tier."""
        if efficiency_score > 0.8:
            return "excellent"
        elif efficiency_score > 0.6:
            return "good"
        elif efficiency_score > 0.4:
            return "average"
        else:
            return "poor"
    
    def _identify_bottleneck(self, performance: Dict[str, float]) -> str:
        """Identify primary performance bottleneck."""
        cpc = performance.get("cpc", 0)
        cpa = performance.get("cpa", 0)
        roas = performance.get("roas", 0)
        conversion_rate = performance.get("conversion_rate", 0)
        
        if cpc > 5.0:  # High CPC threshold
            return "high_cpc"
        elif cpa > 100.0:  # High CPA threshold
            return "high_cpa"
        elif roas < 1.5:  # Low ROAS threshold
            return "low_roas"
        elif conversion_rate < 1.0:  # Low conversion rate threshold
            return "low_conversion_rate"
        else:
            return "none_identified"
    
    def _calculate_strategy_parameters(
        self, strategy: str, constraints: Dict[str, float], analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate parameters for the recommended strategy."""
        parameters = {}
        
        if strategy == "target_cpa":
            target_cpa = constraints.get("target_cpa", 50.0)
            parameters = {
                "target_cpa": target_cpa,
                "portfolio_bid_strategy": True,
                "bid_ceiling": target_cpa * 3,  # Maximum bid limit
            }
        elif strategy == "target_roas":
            target_roas = constraints.get("target_roas", 3.0)
            parameters = {
                "target_roas": target_roas,
                "portfolio_bid_strategy": True,
                "bid_ceiling": constraints.get("max_cpc", 10.0),
            }
        elif strategy == "maximize_conversions":
            parameters = {
                "target_spend": constraints.get("daily_budget", 100.0),
                "bid_ceiling": constraints.get("max_cpc", 5.0),
            }
        elif strategy == "maximize_clicks":
            parameters = {
                "max_cpc": constraints.get("max_cpc", 2.0),
                "target_spend": constraints.get("daily_budget", 100.0),
            }
        elif strategy == "manual_cpc":
            parameters = {
                "default_bid": constraints.get("default_cpc", 1.0),
                "enhanced_cpc": True,
            }
        
        return parameters
    
    def _calculate_recommendation_confidence(self, analysis: Dict[str, Any]) -> str:
        """Calculate confidence level in recommendation."""
        efficiency_score = analysis["efficiency_score"]
        
        if efficiency_score > 0.7:
            return "high"
        elif efficiency_score > 0.4:
            return "medium"
        else:
            return "low"
    
    def _estimate_optimization_impact(
        self, current_performance: Dict[str, float], strategy: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Estimate the impact of optimization changes."""
        strategy_name = strategy["strategy"]
        
        # Mock impact estimation (replace with actual modeling)
        impact_factors = {
            "maximize_conversions": {"conversions": 1.2, "cpa": 0.9, "roas": 1.1},
            "target_cpa": {"conversions": 1.1, "cpa": 0.8, "roas": 1.15},
            "target_roas": {"conversions": 1.0, "cpa": 1.0, "roas": 1.25},
            "maximize_clicks": {"clicks": 1.3, "ctr": 1.1, "cpc": 0.85},
            "manual_cpc": {"cpc": 0.9, "ctr": 1.05, "conversions": 1.05},
        }
        
        factors = impact_factors.get(strategy_name, {})
        
        estimated_impact = {}
        for metric, factor in factors.items():
            current_value = current_performance.get(metric, 0)
            estimated_value = current_value * factor
            estimated_impact[metric] = {
                "current": current_value,
                "estimated": round(estimated_value, 2),
                "change_percentage": round((factor - 1) * 100, 1),
            }
        
        return estimated_impact