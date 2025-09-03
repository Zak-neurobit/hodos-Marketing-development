"""Local SEO Agent - LangGraph Edition

INCREDIBLY POWERFUL Local SEO Optimization Expert Agent:
- Expert Google My Business optimization and management
- Advanced local citation building and maintenance
- Professional location-specific content generation
- Comprehensive local pack ranking monitoring
- Professional review management and response automation

This agent is the ultimate local SEO specialist with deep knowledge of:
- Google My Business best practices and optimization
- Local search ranking factors and signals
- Citation consistency and NAP (Name, Address, Phone) management
- Local content marketing strategies
- Review acquisition and management tactics
- Local schema markup implementation
- Geographic targeting and location-based SEO
"""

import asyncio
import json
import logging
import statistics
from datetime import UTC, datetime, timedelta
from typing import Any, Dict, List, Optional, Union, Tuple
from enum import Enum
from decimal import Decimal, ROUND_HALF_UP

# Try to import optional dependencies, use fallbacks if not available
try:
    from loguru import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)
    
try:
    from sqlalchemy import func, and_, or_, desc
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy.orm import selectinload
    SQLALCHEMY_AVAILABLE = True
except ImportError:
    AsyncSession = None
    SQLALCHEMY_AVAILABLE = False

# Try to import langchain components, fall back to simple implementation
try:
    from langchain_core.tools import tool
    from langchain_core.messages import AIMessage, HumanMessage
    from core.langgraph_base import BaseAgent, MarketingAgent, AgentState
    LANGCHAIN_AVAILABLE = True
except ImportError:
    from core.simple_base import BaseAgent
    MarketingAgent = BaseAgent
    LANGCHAIN_AVAILABLE = False
    
    # Create a simple tool decorator if langchain not available
    def tool(func):
        return func
    
    # Create simple message classes if langchain not available
    class AIMessage:
        def __init__(self, content: str):
            self.content = content
    
    class HumanMessage:
        def __init__(self, content: str):
            self.content = content

# Try to import optional services
try:
    from core.config import settings
except ImportError:
    settings = None
    
try:
    from core.ai_service import AIService
except ImportError:
    AIService = None
    
try:
    from core.database import get_db
except ImportError:
    get_db = None
    
# Try to import models
try:
    from models.campaign import Campaign, Platform, CampaignStatus
except ImportError:
    Campaign = None
    Platform = None
    CampaignStatus = None
    
try:
    from models.user import User
    from models.workspace import Workspace
except ImportError:
    User = None
    Workspace = None

# Try to import pydantic
try:
    from pydantic import BaseModel, Field, validator
except ImportError:
    BaseModel = object
    Field = lambda default=None, **kwargs: default
    def validator(*args, **kwargs):
        def decorator(func):
            return func
        return decorator

# Try to import optional services
try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    np = None
    NUMPY_AVAILABLE = False

try:
    import stripe
    STRIPE_AVAILABLE = True
except ImportError:
    stripe = None
    STRIPE_AVAILABLE = False

try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:
    httpx = None
    HTTPX_AVAILABLE = False

class LocalSEOPriority(Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class CitationStatus(Enum):
    ACTIVE = "active"
    PENDING = "pending"
    CLAIMED = "claimed"
    UNCLAIMED = "unclaimed"
    INCORRECT = "incorrect"
    DUPLICATE = "duplicate"


class GMBOptimizationArea(Enum):
    BASIC_INFO = "basic_info"
    CATEGORIES = "categories"
    ATTRIBUTES = "attributes"
    PHOTOS = "photos"
    POSTS = "posts"
    REVIEWS = "reviews"
    Q_AND_A = "q_and_a"
    PRODUCTS = "products"
    SERVICES = "services"


@tool
def optimize_google_my_business(gmb_data: str) -> Dict[str, Any]:
    """Optimize Google My Business listing for maximum local search visibility and customer engagement.
    
    Args:
        gmb_data: JSON string with current GMB listing data, business information, and optimization goals
        
    Returns:
        Dict with comprehensive GMB optimization recommendations and implementation plan
    """
    try:
        data = json.loads(gmb_data)
        
        business_info = data.get("business_info", {})
        current_gmb = data.get("current_gmb", {})
        target_keywords = data.get("target_keywords", [])
        service_area = data.get("service_area", {})
        competitors = data.get("competitors", [])
        
        # Current GMB analysis
        gmb_analysis = {
            "completeness_score": 0,
            "optimization_areas": {},
            "missing_elements": [],
            "strength_areas": []
        }
        
        optimization_recommendations = {}
        
        # 1. Basic Information Optimization
        basic_info_score = 0
        basic_info_issues = []
        basic_info_recommendations = []
        
        # Business name analysis
        business_name = current_gmb.get("business_name", business_info.get("name", ""))
        if not business_name:
            basic_info_issues.append("Missing business name")
            basic_info_recommendations.append("Add clear, consistent business name")
        else:
            basic_info_score += 15
            # Check for keyword stuffing
            if len(business_name.split()) > 5:
                basic_info_recommendations.append("Consider shortening business name - avoid keyword stuffing")
        
        # Address consistency check
        address = current_gmb.get("address", {})
        if not address.get("street"):
            basic_info_issues.append("Missing street address")
            basic_info_recommendations.append("Add complete street address")
        else:
            basic_info_score += 20
        
        # Phone number verification
        phone = current_gmb.get("phone", business_info.get("phone", ""))
        if not phone:
            basic_info_issues.append("Missing phone number")
            basic_info_recommendations.append("Add local phone number with area code")
        else:
            basic_info_score += 15
            # Validate phone format
            if not re.match(r'^\+?1?-?\(?\d{3}\)?-?\d{3}-?\d{4}$', phone):
                basic_info_recommendations.append("Format phone number consistently: (123) 456-7890")
        
        # Website URL optimization
        website = current_gmb.get("website", business_info.get("website", ""))
        if not website:
            basic_info_issues.append("Missing website URL")
            basic_info_recommendations.append("Add business website URL")
        else:
            basic_info_score += 10
            if not website.startswith(('http://', 'https://')):
                basic_info_recommendations.append("Ensure website URL includes https://")
        
        # Business hours
        hours = current_gmb.get("hours", {})
        if not hours:
            basic_info_issues.append("Missing business hours")
            basic_info_recommendations.append("Add complete business hours for all days")
        else:
            basic_info_score += 15
            # Check for holiday hours
            if not hours.get("holiday_hours"):
                basic_info_recommendations.append("Add holiday hours and special event hours")
        
        # Business description optimization
        description = current_gmb.get("description", "")
        if not description:
            basic_info_issues.append("Missing business description")
            basic_info_recommendations.append("Add compelling business description with keywords")
        else:
            basic_info_score += 25
            if len(description) < 100:
                basic_info_recommendations.append("Expand business description to 150-750 characters")
            elif len(description) > 750:
                basic_info_recommendations.append("Shorten business description to under 750 characters")
            
            # Check for keyword integration
            desc_lower = description.lower()
            keyword_count = sum(1 for kw in target_keywords if kw.lower() in desc_lower)
            if keyword_count == 0:
                basic_info_recommendations.append("Naturally incorporate target keywords in description")
        
        # Generate optimized business description
        optimized_descriptions = []
        if target_keywords and business_info:
            business_type = business_info.get("business_type", "business")
            location = address.get("city", "your area")
            primary_keyword = target_keywords[0] if target_keywords else business_type
            
            optimized_descriptions = [
                f"Professional {primary_keyword} services in {location}. We provide expert {business_type} solutions with personalized service and proven results. Contact us today for a consultation!",
                f"Your trusted {primary_keyword} experts serving {location} and surrounding areas. Specializing in high-quality {business_type} services with customer satisfaction guaranteed.",
                f"Leading {primary_keyword} provider in {location}. Experience exceptional {business_type} services tailored to your needs. Call today to learn how we can help!"
            ]
        
        optimization_recommendations["basic_information"] = {
            "current_score": basic_info_score,
            "max_score": 100,
            "issues": basic_info_issues,
            "recommendations": basic_info_recommendations,
            "optimized_descriptions": optimized_descriptions[:2],
            "completion_checklist": [
                "Verify NAP (Name, Address, Phone) consistency",
                "Add complete business hours including holidays",
                "Write keyword-optimized description (150-750 chars)",
                "Upload high-quality business logo",
                "Add website URL with tracking parameters"
            ]
        }
        
        # 2. Categories and Attributes Optimization
        categories_score = 0
        categories_issues = []
        categories_recommendations = []
        
        # Primary category check
        primary_category = current_gmb.get("primary_category", "")
        if not primary_category:
            categories_issues.append("Missing primary category")
            categories_recommendations.append("Select most accurate primary category")
        else:
            categories_score += 40
        
        # Additional categories
        additional_categories = current_gmb.get("additional_categories", [])
        if len(additional_categories) < 3:
            categories_recommendations.append("Add 3-10 relevant additional categories")
            categories_score += len(additional_categories) * 5
        else:
            categories_score += 30
        
        # Attributes optimization
        attributes = current_gmb.get("attributes", {})
        important_attributes = [
            "wheelchair_accessible", "accepts_credit_cards", "accepts_cash",
            "free_wifi", "outdoor_seating", "parking_available",
            "appointment_required", "online_estimates"
        ]
        
        missing_attributes = [attr for attr in important_attributes if not attributes.get(attr)]
        if missing_attributes:
            categories_recommendations.append(f"Add missing attributes: {', '.join(missing_attributes[:3])}")
        
        categories_score += min(len(attributes) * 3, 30)
        
        # Generate category suggestions
        category_suggestions = []
        if target_keywords and business_info:
            business_type = business_info.get("business_type", "").lower()
            for keyword in target_keywords[:3]:
                if "service" in keyword.lower():
                    category_suggestions.append(f"{keyword.title()} Service")
                elif "repair" in keyword.lower():
                    category_suggestions.append(f"{keyword.title()} Shop")
                elif "store" in business_type:
                    category_suggestions.append(f"{keyword.title()} Store")
                else:
                    category_suggestions.append(f"{keyword.title()} Company")
        
        optimization_recommendations["categories_attributes"] = {
            "current_score": categories_score,
            "max_score": 100,
            "issues": categories_issues,
            "recommendations": categories_recommendations,
            "suggested_categories": category_suggestions[:5],
            "missing_attributes": missing_attributes,
            "attribute_optimization_tips": [
                "Enable all applicable business attributes",
                "Keep attributes updated and accurate",
                "Use attributes to highlight unique features",
                "Enable appointment booking if applicable",
                "Add payment method attributes"
            ]
        }
        
        # 3. Photos and Visual Content Optimization
        photos_score = 0
        photos_issues = []
        photos_recommendations = []
        
        photos = current_gmb.get("photos", {})
        
        # Logo check
        if not photos.get("logo"):
            photos_issues.append("Missing business logo")
            photos_recommendations.append("Upload high-quality business logo")
        else:
            photos_score += 20
        
        # Cover photo
        if not photos.get("cover"):
            photos_issues.append("Missing cover photo")
            photos_recommendations.append("Upload eye-catching cover photo")
        else:
            photos_score += 15
        
        # Interior/exterior photos
        interior_photos = photos.get("interior", [])
        exterior_photos = photos.get("exterior", [])
        
        if len(exterior_photos) < 3:
            photos_recommendations.append("Add more exterior photos (3-5 recommended)")
        else:
            photos_score += 20
        
        if len(interior_photos) < 5:
            photos_recommendations.append("Add more interior photos (5-10 recommended)")
        else:
            photos_score += 20
        
        # Team/staff photos
        team_photos = photos.get("team", [])
        if len(team_photos) < 2:
            photos_recommendations.append("Add team/staff photos to build trust")
        else:
            photos_score += 10
        
        # Product/service photos
        product_photos = photos.get("products", [])
        if len(product_photos) < 5:
            photos_recommendations.append("Add product/service showcase photos")
        else:
            photos_score += 15
        
        # Photo quality recommendations
        photo_quality_tips = [
            "Use high-resolution images (720p minimum)",
            "Ensure good lighting and clear focus",
            "Showcase your best work and facilities",
            "Update photos regularly (monthly)",
            "Use professional photography when possible",
            "Include photos of staff and customers (with permission)",
            "Show before/after work examples",
            "Capture different angles and perspectives"
        ]
        
        optimization_recommendations["photos_visual"] = {
            "current_score": photos_score,
            "max_score": 100,
            "issues": photos_issues,
            "recommendations": photos_recommendations,
            "photo_upload_plan": {
                "week_1": ["Business logo", "Cover photo", "3 exterior shots"],
                "week_2": ["5 interior photos", "Team photos"],
                "week_3": ["Product/service photos", "Action shots"],
                "week_4": ["Customer photos", "Detail shots"]
            },
            "quality_tips": photo_quality_tips
        }
        
        # 4. Google Posts Optimization
        posts_score = 0
        posts_issues = []
        posts_recommendations = []
        
        posts = current_gmb.get("posts", [])
        recent_posts = [p for p in posts if 
                       datetime.fromisoformat(p.get("created_at", "2020-01-01")).date() 
                       > (datetime.now().date() - timedelta(days=30))]
        
        if len(recent_posts) == 0:
            posts_issues.append("No recent Google Posts")
            posts_recommendations.append("Create weekly Google Posts for engagement")
        elif len(recent_posts) < 4:
            posts_recommendations.append("Increase posting frequency to weekly")
        
        posts_score = min(len(recent_posts) * 25, 100)
        
        # Generate post ideas
        post_ideas = []
        if target_keywords and business_info:
            business_type = business_info.get("business_type", "service")
            for keyword in target_keywords[:2]:
                post_ideas.extend([
                    f"5 Tips for Better {keyword}",
                    f"Why Choose Professional {keyword}?",
                    f"Common {keyword} Mistakes to Avoid",
                    f"Before & After: {keyword} Success Story",
                    f"Special Offer: {keyword} Service Discount"
                ])
        
        # Post types and templates
        post_templates = {
            "promotional": "🎉 Special Offer Alert! Get [X]% off [service] this month. Limited time only! Call [phone] to book your appointment. #[city][service]",
            "educational": "💡 Pro Tip Tuesday: [Helpful tip about your service]. Need expert help? We're here for you! Contact us today. #[city][service]",
            "behind_scenes": "👥 Meet the team! Our experienced [professionals] are ready to help with your [service] needs. Quality service, every time! #[city][service]",
            "customer_feature": "⭐ Success Story: See how we helped [Customer] with their [service] project. Amazing results! Ready for yours? Call us today! #[city][service]"
        }
        
        optimization_recommendations["google_posts"] = {
            "current_score": posts_score,
            "max_score": 100,
            "issues": posts_issues,
            "recommendations": posts_recommendations,
            "post_ideas": post_ideas[:8],
            "post_templates": post_templates,
            "posting_schedule": {
                "frequency": "Weekly (minimum)",
                "best_times": ["Tuesday 10-11am", "Thursday 2-3pm", "Saturday 9-10am"],
                "post_types": ["Educational (40%)", "Promotional (30%)", "Behind-scenes (20%)", "Customer features (10%)"]
            }
        }
        
        # 5. Reviews Management Strategy
        reviews_score = 0
        reviews_issues = []
        reviews_recommendations = []
        
        reviews_data = current_gmb.get("reviews", {})
        total_reviews = reviews_data.get("total_count", 0)
        average_rating = reviews_data.get("average_rating", 0)
        recent_reviews = reviews_data.get("recent_count", 0)  # last 30 days
        
        # Review quantity assessment
        if total_reviews < 10:
            reviews_issues.append("Insufficient review count")
            reviews_recommendations.append("Implement review acquisition campaign")
        elif total_reviews >= 50:
            reviews_score += 30
        else:
            reviews_score += total_reviews * 0.6
        
        # Review quality assessment
        if average_rating < 4.0:
            reviews_issues.append("Low average rating")
            reviews_recommendations.append("Address service quality issues and respond to negative reviews")
        elif average_rating >= 4.5:
            reviews_score += 40
        else:
            reviews_score += (average_rating - 3) * 20
        
        # Review recency
        if recent_reviews < 2:
            reviews_recommendations.append("Increase recent review acquisition")
        else:
            reviews_score += min(recent_reviews * 5, 30)
        
        # Review response strategy
        unresponded_reviews = reviews_data.get("unresponded_count", 0)
        if unresponded_reviews > 0:
            reviews_issues.append(f"{unresponded_reviews} unresponded reviews")
            reviews_recommendations.append("Respond to all reviews within 24 hours")
        
        # Generate review request templates
        review_request_templates = {
            "email": f"""
Subject: How was your experience with {business_name}?

Hi [Customer Name],

Thank you for choosing {business_name} for your recent {target_keywords[0] if target_keywords else 'service'}. 
We hope you're thrilled with the results!

If you have a moment, we'd appreciate you sharing your experience on Google. 
Your review helps other customers find us and helps us continue improving our service.

[Leave a Review Button/Link]

Thank you for your business!

Best regards,
The {business_name} Team
""",
            "sms": f"Hi [Name]! Thanks for choosing {business_name}. If you're happy with your {target_keywords[0] if target_keywords else 'service'}, we'd love a Google review: [link]. Thanks!",
            "in_person": "If you're satisfied with our service today, we'd really appreciate a quick Google review. I can send you the link right now if that works for you."
        }
        
        # Review response templates
        response_templates = {
            "positive_5_star": "Thank you so much for the amazing 5-star review, [Name]! We're thrilled that you're happy with our [service]. We appreciate your business and look forward to serving you again!",
            "positive_4_star": "Thank you for the great review, [Name]! We're so glad you had a positive experience with our [service]. We appreciate your feedback and your business!",
            "negative_response": "Thank you for your feedback, [Name]. We sincerely apologize that your experience didn't meet expectations. We'd love to make this right - please call us at [phone] so we can discuss how to improve. Your satisfaction is our priority.",
            "neutral_response": "Thank you for taking the time to review us, [Name]. We appreciate all feedback as it helps us improve. If there's anything specific we can do better, please don't hesitate to reach out at [phone]."
        }
        
        optimization_recommendations["reviews_management"] = {
            "current_score": reviews_score,
            "max_score": 100,
            "issues": reviews_issues,
            "recommendations": reviews_recommendations,
            "review_acquisition_strategy": [
                "Ask satisfied customers for reviews immediately after service",
                "Send review request emails within 24-48 hours",
                "Include review requests in follow-up communications",
                "Offer small incentives (discount on next service)",
                "Train staff on how to request reviews professionally"
            ],
            "request_templates": review_request_templates,
            "response_templates": response_templates,
            "review_monitoring": {
                "frequency": "Daily monitoring recommended",
                "response_time": "Within 24 hours",
                "escalation": "Negative reviews require immediate attention"
            }
        }
        
        # Calculate overall GMB completeness score
        gmb_analysis["completeness_score"] = (
            basic_info_score * 0.3 +
            categories_score * 0.2 +
            photos_score * 0.2 +
            posts_score * 0.15 +
            reviews_score * 0.15
        )
        
        # Identify optimization priorities
        optimization_priorities = []
        
        if basic_info_score < 80:
            optimization_priorities.append({
                "priority": LocalSEOPriority.CRITICAL.value,
                "area": "Basic Information",
                "score": basic_info_score,
                "impact": "High - Foundation for local search visibility"
            })
        
        if reviews_score < 60:
            optimization_priorities.append({
                "priority": LocalSEOPriority.HIGH.value,
                "area": "Reviews Management",
                "score": reviews_score,
                "impact": "High - Critical for local ranking and trust"
            })
        
        if photos_score < 70:
            optimization_priorities.append({
                "priority": LocalSEOPriority.MEDIUM.value,
                "area": "Photos and Visual Content",
                "score": photos_score,
                "impact": "Medium - Improves engagement and click-through"
            })
        
        if categories_score < 75:
            optimization_priorities.append({
                "priority": LocalSEOPriority.MEDIUM.value,
                "area": "Categories and Attributes",
                "score": categories_score,
                "impact": "Medium - Affects search relevance"
            })
        
        if posts_score < 50:
            optimization_priorities.append({
                "priority": LocalSEOPriority.LOW.value,
                "area": "Google Posts",
                "score": posts_score,
                "impact": "Low - Good for engagement, minor ranking factor"
            })
        
        # Implementation timeline
        implementation_timeline = {
            "week_1": [
                "Complete basic information audit and corrections",
                "Upload business logo and cover photo",
                "Respond to all outstanding reviews",
                "Set primary and additional categories"
            ],
            "week_2": [
                "Upload exterior and interior photos",
                "Add business attributes",
                "Create first Google Post",
                "Implement review request system"
            ],
            "week_3": [
                "Add product/service photos",
                "Optimize business description",
                "Create weekly posting schedule",
                "Train staff on review requests"
            ],
            "week_4": [
                "Add team photos and action shots",
                "Create promotional posts",
                "Monitor and adjust strategy",
                "Analyze performance metrics"
            ]
        }
        
        return {
            "gmb_analysis": gmb_analysis,
            "optimization_recommendations": optimization_recommendations,
            "optimization_priorities": sorted(optimization_priorities, key=lambda x: ["critical", "high", "medium", "low"].index(x["priority"])),
            "implementation_timeline": implementation_timeline,
            "expected_benefits": [
                "Improved local search rankings",
                "Higher click-through rates from search results",
                "Increased customer trust and credibility",
                "More phone calls and direction requests",
                "Better local pack visibility",
                "Enhanced online reputation"
            ],
            "monitoring_metrics": [
                "GMB insights views and clicks",
                "Search appearance frequency",
                "Customer actions (calls, directions, website)",
                "Review acquisition rate",
                "Local pack ranking positions",
                "Photo engagement metrics"
            ]
        }
        
    except Exception as e:
        logger.error(f"GMB optimization error: {e}")
        return {"error": str(e)}


@tool
def manage_local_citations(citation_data: str) -> Dict[str, Any]:
    """Build and maintain local citations for improved local search visibility and NAP consistency.
    
    Args:
        citation_data: JSON string with business NAP data, existing citations, and citation goals
        
    Returns:
        Dict with citation building strategy, audit results, and management plan
    """
    try:
        data = json.loads(citation_data)
        
        business_info = data.get("business_info", {})
        existing_citations = data.get("existing_citations", [])
        target_directories = data.get("target_directories", [])
        competitors = data.get("competitors", [])
        service_area = data.get("service_area", {})
        
        # NAP (Name, Address, Phone) consistency analysis
        nap_data = {
            "name": business_info.get("name", ""),
            "address": {
                "street": business_info.get("address", {}).get("street", ""),
                "city": business_info.get("address", {}).get("city", ""),
                "state": business_info.get("address", {}).get("state", ""),
                "zip": business_info.get("address", {}).get("zip", ""),
                "country": business_info.get("address", {}).get("country", "US")
            },
            "phone": business_info.get("phone", ""),
            "website": business_info.get("website", "")
        }
        
        citation_analysis = {
            "total_citations": len(existing_citations),
            "nap_consistency": {},
            "citation_quality": {},
            "missing_opportunities": []
        }
        
        # Analyze NAP consistency across existing citations
        nap_variations = {}
        consistency_issues = []
        
        for citation in existing_citations:
            citation_name = citation.get("business_name", "").strip()
            citation_address = citation.get("address", "").strip()
            citation_phone = citation.get("phone", "").strip()
            
            # Track name variations
            if citation_name and citation_name != nap_data["name"]:
                nap_variations.setdefault("name", set()).add(citation_name)
            
            # Track phone variations
            if citation_phone and citation_phone != nap_data["phone"]:
                nap_variations.setdefault("phone", set()).add(citation_phone)
            
            # Address parsing and comparison would be more sophisticated in production
            if citation_address:
                full_address = f"{nap_data['address']['street']}, {nap_data['address']['city']}, {nap_data['address']['state']} {nap_data['address']['zip']}"
                if citation_address.lower() != full_address.lower():
                    nap_variations.setdefault("address", set()).add(citation_address)
        
        # Calculate consistency score
        consistency_score = 100
        if nap_variations.get("name"):
            consistency_score -= 30
            consistency_issues.append(f"Name inconsistency: {len(nap_variations['name'])} variations found")
        
        if nap_variations.get("phone"):
            consistency_score -= 25
            consistency_issues.append(f"Phone inconsistency: {len(nap_variations['phone'])} variations found")
        
        if nap_variations.get("address"):
            consistency_score -= 35
            consistency_issues.append(f"Address inconsistency: {len(nap_variations['address'])} variations found")
        
        citation_analysis["nap_consistency"] = {
            "consistency_score": max(consistency_score, 0),
            "issues": consistency_issues,
            "variations": {k: list(v) for k, v in nap_variations.items()}
        }
        
        # Tier 1 High-Authority Directories (Must-Have)
        tier1_directories = [
            {"name": "Google My Business", "authority": 95, "importance": "critical"},
            {"name": "Apple Maps", "authority": 90, "importance": "critical"},
            {"name": "Facebook Business", "authority": 90, "importance": "critical"},
            {"name": "Bing Places", "authority": 85, "importance": "high"},
            {"name": "Yahoo Local", "authority": 80, "importance": "high"},
            {"name": "Yelp", "authority": 85, "importance": "high"},
            {"name": "Foursquare", "authority": 80, "importance": "high"},
            {"name": "MapQuest", "authority": 75, "importance": "medium"},
            {"name": "Yellow Pages", "authority": 70, "importance": "medium"},
            {"name": "Superpages", "authority": 65, "importance": "medium"}
        ]
        
        # Tier 2 Industry/Niche Directories
        tier2_directories = [
            {"name": "Better Business Bureau", "authority": 85, "importance": "high"},
            {"name": "Angie's List", "authority": 75, "importance": "medium"},
            {"name": "TripAdvisor", "authority": 80, "importance": "medium"},
            {"name": "Nextdoor", "authority": 70, "importance": "medium"},
            {"name": "Thumbtack", "authority": 65, "importance": "low"},
            {"name": "HomeAdvisor", "authority": 70, "importance": "low"},
            {"name": "Houzz", "authority": 75, "importance": "low"},
            {"name": "Local.com", "authority": 60, "importance": "low"}
        ]
        
        # Tier 3 Local/Regional Directories
        city = nap_data["address"]["city"]
        state = nap_data["address"]["state"]
        tier3_directories = [
            {"name": f"{city} Chamber of Commerce", "authority": 70, "importance": "high"},
            {"name": f"{state} Business Directory", "authority": 65, "importance": "medium"},
            {"name": f"{city} Local Directory", "authority": 60, "importance": "medium"},
            {"name": "CitySearch", "authority": 60, "importance": "low"},
            {"name": "Local newspapers/magazines", "authority": 65, "importance": "medium"}
        ]
        
        all_directories = tier1_directories + tier2_directories + tier3_directories
        
        # Analyze existing citations by directory
        existing_directory_names = [cit.get("directory", "").lower() for cit in existing_citations]
        
        missing_tier1 = [d for d in tier1_directories if d["name"].lower() not in existing_directory_names]
        missing_tier2 = [d for d in tier2_directories if d["name"].lower() not in existing_directory_names]
        missing_tier3 = [d for d in tier3_directories if d["name"].lower() not in existing_directory_names]
        
        citation_analysis["missing_opportunities"] = {
            "tier1_missing": missing_tier1,
            "tier2_missing": missing_tier2,
            "tier3_missing": missing_tier3,
            "total_missing": len(missing_tier1) + len(missing_tier2) + len(missing_tier3)
        }
        
        # Citation quality analysis
        quality_issues = []
        incomplete_citations = []
        
        for citation in existing_citations:
            citation_score = 0
            citation_issues = []
            
            # Check completeness
            if citation.get("business_name"):
                citation_score += 25
            else:
                citation_issues.append("Missing business name")
            
            if citation.get("address"):
                citation_score += 25
            else:
                citation_issues.append("Missing address")
            
            if citation.get("phone"):
                citation_score += 25
            else:
                citation_issues.append("Missing phone")
            
            if citation.get("website"):
                citation_score += 15
            else:
                citation_issues.append("Missing website")
            
            if citation.get("description"):
                citation_score += 10
            else:
                citation_issues.append("Missing description")
            
            if citation_score < 75:
                incomplete_citations.append({
                    "directory": citation.get("directory", "Unknown"),
                    "score": citation_score,
                    "issues": citation_issues
                })
        
        citation_analysis["citation_quality"] = {
            "incomplete_count": len(incomplete_citations),
            "incomplete_citations": incomplete_citations,
            "average_completeness": sum(len(cit.get("business_name", "")) + len(cit.get("address", "")) + 
                                      len(cit.get("phone", "")) for cit in existing_citations) / max(len(existing_citations), 1)
        }
        
        # Citation building strategy
        citation_building_strategy = {}
        
        # Priority 1: Fix NAP inconsistencies
        nap_fix_plan = []
        if consistency_score < 90:
            nap_fix_plan = [
                "Audit all existing citations for NAP inconsistencies",
                "Create master NAP format document",
                "Update incorrect citations with consistent information",
                "Claim unclaimed business listings",
                "Remove or merge duplicate listings"
            ]
        
        # Priority 2: Build missing Tier 1 citations
        tier1_building_plan = []
        for directory in missing_tier1:
            tier1_building_plan.append({
                "directory": directory["name"],
                "authority": directory["authority"],
                "estimated_effort": "2-3 hours" if directory["name"] in ["Google My Business", "Apple Maps"] else "1-2 hours",
                "requirements": ["Business verification", "Photos", "Description"] if directory["name"] == "Google My Business" else ["Business verification"],
                "priority": directory["importance"]
            })
        
        # Priority 3: Expand to Tier 2 and local directories
        tier2_building_plan = []
        for directory in missing_tier2[:5]:  # Top 5 missing
            tier2_building_plan.append({
                "directory": directory["name"],
                "authority": directory["authority"],
                "estimated_effort": "30-60 minutes",
                "priority": directory["importance"]
            })
        
        citation_building_strategy = {
            "nap_consistency_fixes": nap_fix_plan,
            "tier1_directory_builds": tier1_building_plan,
            "tier2_directory_builds": tier2_building_plan,
            "local_directory_research": [
                f"Research {city}-specific business directories",
                f"Find {state} industry association directories",
                "Identify local newspaper business sections",
                "Look for regional chamber of commerce listings",
                "Discover local blog and resource sites"
            ]
        }
        
        # Citation submission templates
        submission_templates = {
            "business_description": f"Professional {business_info.get('business_type', 'services')} serving {city}, {state} and surrounding areas. We provide high-quality, reliable service with customer satisfaction guaranteed. Contact us today for a consultation!",
            "short_description": f"Expert {business_info.get('business_type', 'services')} in {city}, {state}. Quality service, competitive prices, customer satisfaction guaranteed.",
            "keywords": business_info.get("target_keywords", [])[:5],
            "categories": [
                business_info.get("primary_category", "Business Service"),
                business_info.get("business_type", "Service Provider"),
                f"{city} Business",
                f"{state} Service"
            ]
        }
        
        # Monitoring and maintenance plan
        monitoring_plan = {
            "monthly_tasks": [
                "Check for new citation opportunities",
                "Monitor existing citations for changes",
                "Update any business information changes",
                "Respond to questions and reviews",
                "Track citation performance metrics"
            ],
            "quarterly_tasks": [
                "Comprehensive NAP consistency audit",
                "Competitor citation analysis",
                "Local directory landscape research",
                "Citation quality assessment",
                "Performance impact analysis"
            ],
            "monitoring_tools": [
                "Google Alerts for business mentions",
                "Local SEO tracking software",
                "Manual directory checks",
                "Competitor monitoring tools",
                "Review monitoring systems"
            ]
        }
        
        # Implementation timeline
        implementation_timeline = {
            "month_1": {
                "weeks_1_2": [
                    "Complete NAP consistency audit",
                    "Fix existing citation inconsistencies",
                    "Claim unclaimed Google My Business listing",
                    "Submit to top 3 Tier 1 directories"
                ],
                "weeks_3_4": [
                    "Complete remaining Tier 1 submissions",
                    "Begin Tier 2 directory submissions",
                    "Set up monitoring systems",
                    "Document submission details"
                ]
            },
            "month_2": {
                "weeks_1_2": [
                    "Continue Tier 2 submissions",
                    "Research local directory opportunities",
                    "Submit to local chambers and associations",
                    "Monitor and verify new listings"
                ],
                "weeks_3_4": [
                    "Submit to niche industry directories",
                    "Complete local directory submissions",
                    "Begin citation monitoring routine",
                    "Track initial performance metrics"
                ]
            },
            "month_3_ongoing": {
                "maintenance": [
                    "Monthly citation monitoring",
                    "Quarterly comprehensive audits",
                    "Ongoing optimization of descriptions",
                    "New directory opportunity research",
                    "Performance tracking and reporting"
                ]
            }
        }
        
        # ROI and performance tracking
        performance_metrics = {
            "tracking_metrics": [
                "Total citation count",
                "NAP consistency percentage",
                "High-authority citations ratio",
                "Local search ranking improvements",
                "Organic local traffic increases",
                "Google My Business insights metrics"
            ],
            "expected_improvements": [
                "15-25% improvement in local search rankings",
                "20-30% increase in local organic traffic",
                "Improved Google My Business visibility",
                "Higher local pack inclusion rate",
                "Enhanced local brand authority",
                "Better local search result click-through rates"
            ],
            "timeline_for_results": {
                "immediate": "Citation submissions begin showing in search",
                "1_3_months": "Initial ranking improvements become visible",
                "3_6_months": "Significant local SEO improvements",
                "6_12_months": "Full citation portfolio impact realized"
            }
        }
        
        return {
            "citation_analysis": citation_analysis,
            "building_strategy": citation_building_strategy,
            "submission_templates": submission_templates,
            "implementation_timeline": implementation_timeline,
            "monitoring_plan": monitoring_plan,
            "performance_metrics": performance_metrics,
            "directory_priorities": {
                "tier1": tier1_directories,
                "tier2": tier2_directories[:10],  # Top 10
                "local": tier3_directories
            },
            "success_checklist": [
                "NAP consistency across all citations",
                "Presence in all major directories",
                "Complete business information in listings",
                "Regular monitoring and maintenance system",
                "Performance tracking and optimization"
            ]
        }
        
    except Exception as e:
        logger.error(f"Citation management error: {e}")
        return {"error": str(e)}


@tool
def generate_local_content(content_data: str) -> Dict[str, Any]:
    """Create location-specific content for improved local search visibility and customer engagement.
    
    Args:
        content_data: JSON string with business info, target locations, content goals, and audience data
        
    Returns:
        Dict with location-specific content strategy, templates, and implementation plan
    """
    try:
        data = json.loads(content_data)
        
        business_info = data.get("business_info", {})
        target_locations = data.get("target_locations", [])
        target_keywords = data.get("target_keywords", [])
        content_goals = data.get("content_goals", [])
        audience_data = data.get("audience_data", {})
        competitors = data.get("competitors", [])
        service_areas = data.get("service_areas", [])
        
        # Analyze local content opportunities
        content_opportunities = {
            "location_pages": [],
            "local_blog_topics": [],
            "community_content": [],
            "service_area_content": [],
            "local_landing_pages": []
        }
        
        local_content_strategy = {}
        
        # 1. Location-Specific Landing Pages
        location_pages = []
        
        for location in target_locations:
            city = location.get("city", "")
            state = location.get("state", "")
            county = location.get("county", "")
            
            for keyword in target_keywords[:3]:  # Top 3 keywords per location
                page_data = {
                    "title": f"{keyword.title()} in {city}, {state} | {business_info.get('name', 'Business')}",
                    "url_slug": f"{keyword.lower().replace(' ', '-')}-{city.lower().replace(' ', '-')}-{state.lower()}",
                    "target_keyword": f"{keyword} {city}",
                    "secondary_keywords": [
                        f"{keyword} {city} {state}",
                        f"{keyword} near {city}",
                        f"best {keyword} {city}",
                        f"{keyword} services {city}"
                    ],
                    "content_outline": [
                        f"Professional {keyword} Services in {city}",
                        f"Why Choose Our {keyword} Company in {city}",
                        f"Our {keyword} Process and Approach",
                        f"Service Areas Around {city}",
                        f"Customer Reviews from {city} Area",
                        f"Contact Us for {keyword} in {city}"
                    ],
                    "local_elements": [
                        f"Mention local landmarks near {city}",
                        f"Reference {city} demographics/characteristics",
                        f"Include service areas around {city}",
                        f"Add customer testimonials from {city} area",
                        f"Include location-specific images",
                        f"Add local business schema markup"
                    ]
                }
                location_pages.append(page_data)
        
        content_opportunities["location_pages"] = location_pages[:10]  # Top 10 priorities
        
        # 2. Local Blog Content Ideas
        local_blog_topics = []
        
        # Generate location-specific blog topics
        for location in target_locations[:3]:  # Top 3 locations
            city = location.get("city", "")
            state = location.get("state", "")
            
            city_topics = [
                f"Top 10 {business_info.get('business_type', 'Services')} Tips for {city} Homeowners",
                f"Why {city} Residents Choose {business_info.get('name', 'Us')} for {target_keywords[0] if target_keywords else 'Services'}",
                f"The Complete Guide to {target_keywords[0] if target_keywords else 'Our Services'} in {city}",
                f"Common {target_keywords[0] if target_keywords else 'Service'} Problems in {city} and How to Solve Them",
                f"Before & After: Amazing {target_keywords[0] if target_keywords else 'Service'} Transformations in {city}",
                f"{city} {target_keywords[0] if target_keywords else 'Service'} Cost Guide 2024",
                f"How to Choose the Best {target_keywords[0] if target_keywords else 'Service'} Company in {city}",
                f"Seasonal {target_keywords[0] if target_keywords else 'Service'} Tips for {city} Weather",
                f"Local {city} Business Spotlight: Community Partners",
                f"{city} Events and Community Involvement"
            ]
            
            for topic in city_topics:
                local_blog_topics.append({
                    "title": topic,
                    "target_location": f"{city}, {state}",
                    "primary_keyword": f"{target_keywords[0] if target_keywords else 'service'} {city}",
                    "content_type": "educational" if "guide" in topic.lower() or "tips" in topic.lower() else "promotional",
                    "estimated_words": 1500 if "guide" in topic.lower() else 800,
                    "content_outline": [
                        "Introduction with local hook",
                        "Main content with local examples",
                        "Local case studies or testimonials",
                        "Call to action for local service",
                        "Local contact information"
                    ]
                })
        
        content_opportunities["local_blog_topics"] = local_blog_topics[:15]  # Top 15
        
        # 3. Community and Local Event Content
        community_content = []
        
        for location in target_locations:
            city = location.get("city", "")
            
            community_topics = [
                {
                    "content_type": "community_involvement",
                    "title": f"Supporting {city}: Our Community Partnerships",
                    "description": f"Showcase local partnerships, sponsorships, and community involvement in {city}",
                    "elements": ["Local charity work", "Community event sponsorship", "Local business partnerships"]
                },
                {
                    "content_type": "local_events",
                    "title": f"Find Us at {city} Events This Season",
                    "description": f"Calendar of local events where business will be present or participating in {city}",
                    "elements": ["Event calendar", "Booth locations", "Special event offers"]
                },
                {
                    "content_type": "local_news_tie_in",
                    "title": f"How Recent {city} Developments Affect {target_keywords[0] if target_keywords else 'Our Industry'}",
                    "description": f"Connect local news and developments to business services in {city}",
                    "elements": ["Local news relevance", "Impact on residents", "How services help"]
                },
                {
                    "content_type": "seasonal_local",
                    "title": f"Preparing for {city} Weather: Seasonal {target_keywords[0] if target_keywords else 'Service'} Tips",
                    "description": f"Weather-specific advice and services for {city} climate conditions",
                    "elements": ["Local weather patterns", "Seasonal preparation", "Local-specific tips"]
                }
            ]
            
            community_content.extend(community_topics)
        
        content_opportunities["community_content"] = community_content[:12]  # Top 12
        
        # 4. Service Area Content Strategy
        service_area_content = []
        
        for area in service_areas:
            area_name = area.get("name", "")
            cities_served = area.get("cities", [])
            
            service_area_content.append({
                "area_name": area_name,
                "content_pieces": [
                    {
                        "type": "service_area_overview",
                        "title": f"{target_keywords[0] if target_keywords else 'Services'} Throughout {area_name}",
                        "description": f"Comprehensive overview of service coverage in {area_name} region",
                        "cities_mentioned": cities_served[:10],  # Top 10 cities
                        "content_elements": [
                            "Regional service map",
                            "City-specific service highlights",
                            "Transportation and logistics info",
                            "Regional testimonials",
                            "Area-specific contact options"
                        ]
                    },
                    {
                        "type": "local_case_studies",
                        "title": f"Success Stories from Across {area_name}",
                        "description": f"Customer success stories and case studies from different cities in {area_name}",
                        "content_elements": [
                            "Before/after photos by city",
                            "Customer testimonials by location",
                            "Specific challenges by area",
                            "Results achieved in each city"
                        ]
                    }
                ]
            })
        
        content_opportunities["service_area_content"] = service_area_content
        
        # 5. Local Landing Page Templates
        landing_page_templates = {}
        
        # Primary service + city template
        primary_template = f"""
# {business_info.get('name', '[Business Name]')} | Professional {{keyword}} in {{city}}, {{state}}

## Your Trusted {{keyword}} Experts in {{city}}

Looking for reliable {{keyword}} services in {{city}}, {{state}}? {{business_name}} has been serving the {{city}} community with professional {{keyword}} solutions for [X years]. Our expert team understands the unique needs of {{city}} residents and businesses.

### Why {{city}} Customers Choose {{business_name}}

- ✅ Local {{city}} experts with [X years] experience
- ✅ Licensed and insured {{keyword}} professionals  
- ✅ Serving {{city}} and surrounding areas
- ✅ [X]+ satisfied customers in {{city}} area
- ✅ Fast response times throughout {{city}}
- ✅ Competitive pricing for {{city}} market

### Our {{keyword}} Services in {{city}}

[Detailed service descriptions tailored to local needs]

### About {{city}}: Why We Love Serving This Community

[Local community information, demographics, characteristics]

### Service Areas Near {{city}}

We proudly serve {{city}} and the surrounding communities including:
[List nearby cities and areas]

### Customer Reviews from {{city}} Area

[Local testimonials and reviews]

### Contact Us for {{keyword}} in {{city}}

Ready to get started with {{keyword}} services in {{city}}? Contact our local team today!

📞 Phone: [phone]
📧 Email: [email]  
📍 Service Area: {{city}}, {{state}} and surrounding areas
🌐 Website: [website]

Get your free estimate for {{keyword}} services in {{city}} today!
"""
        
        landing_page_templates["primary_service_city"] = primary_template
        
        # Emergency/urgent service template
        emergency_template = f"""
# Emergency {{keyword}} Services in {{city}}, {{state}} | 24/7 Response

## Fast Emergency {{keyword}} Response in {{city}}

When you need emergency {{keyword}} services in {{city}}, {{state}}, {{business_name}} is here to help. Our certified technicians provide rapid response throughout the {{city}} area, available 24/7 for urgent situations.

### Emergency {{keyword}} Services Available in {{city}}:
- 🚨 24/7 emergency response
- ⚡ Same-day service appointments
- 🔧 Fully equipped service vehicles
- 👨‍🔧 Certified emergency technicians
- 💯 Guarantee on all emergency work

### Why {{city}} Residents Trust Us for Emergencies:
[Local emergency response statistics and testimonials]

### Call Now for Emergency Service in {{city}}: [phone]
"""
        
        landing_page_templates["emergency_service"] = emergency_template
        
        # Content creation schedule and workflow
        content_creation_workflow = {
            "content_calendar": {
                "monthly_location_posts": 2,  # 2 location-specific posts per month
                "quarterly_service_area_content": 1,  # 1 comprehensive service area piece per quarter
                "weekly_local_blog_posts": 1,  # 1 local blog post per week
                "seasonal_local_campaigns": 4  # 4 seasonal local campaigns per year
            },
            "content_production_process": [
                "Research local topics and trends",
                "Create content outline with local elements",
                "Write content with local optimization",
                "Add local images and media",
                "Implement local SEO optimization",
                "Review and approve content",
                "Publish and promote locally",
                "Monitor performance and engagement"
            ],
            "local_seo_optimization_checklist": [
                "Include location in title and headings",
                "Use local keywords naturally throughout",
                "Add local schema markup",
                "Include NAP information consistently",
                "Link to Google My Business",
                "Add location-specific images with alt text",
                "Include local testimonials and reviews",
                "Link to other local pages on site"
            ]
        }
        
        # Performance tracking for local content
        performance_tracking = {
            "key_metrics": [
                "Local organic search traffic",
                "Local keyword rankings",
                "Google My Business views from content",
                "Local conversion rates",
                "Time spent on local pages",
                "Local content social shares",
                "Local backlinks acquired",
                "Local brand mentions"
            ],
            "tracking_tools": [
                "Google Analytics with location filters",
                "Google Search Console for local queries",
                "Local rank tracking software",
                "Google My Business insights",
                "Social media analytics",
                "Local citation monitoring"
            ],
            "reporting_schedule": {
                "weekly": "Local traffic and ranking updates",
                "monthly": "Comprehensive local content performance",
                "quarterly": "Local content ROI analysis and strategy updates"
            }
        }
        
        # Implementation timeline
        implementation_timeline = {
            "phase_1_foundation": {
                "timeline": "Weeks 1-2",
                "tasks": [
                    "Create location page templates",
                    "Research top local keywords",
                    "Set up local content tracking",
                    "Create local content calendar"
                ]
            },
            "phase_2_content_creation": {
                "timeline": "Weeks 3-8",
                "tasks": [
                    "Create priority location landing pages",
                    "Write initial local blog posts",
                    "Develop community content pieces",
                    "Optimize existing content for local search"
                ]
            },
            "phase_3_expansion": {
                "timeline": "Weeks 9-12",
                "tasks": [
                    "Expand to secondary locations",
                    "Create service area overview content",
                    "Develop seasonal local campaigns",
                    "Implement advanced local schema"
                ]
            },
            "phase_4_optimization": {
                "timeline": "Months 4-6",
                "tasks": [
                    "Analyze content performance",
                    "Optimize underperforming content",
                    "Expand successful content types",
                    "Develop advanced local content strategy"
                ]
            }
        }
        
        return {
            "content_opportunities": content_opportunities,
            "local_content_strategy": {
                "location_targeting": f"{len(target_locations)} locations identified",
                "content_types": ["Location pages", "Local blogs", "Community content", "Service area content"],
                "monthly_content_goal": f"{len(target_locations) * 2} pieces per month",
                "priority_locations": target_locations[:5]
            },
            "landing_page_templates": landing_page_templates,
            "content_creation_workflow": content_creation_workflow,
            "implementation_timeline": implementation_timeline,
            "performance_tracking": performance_tracking,
            "success_metrics": [
                "Increased local organic traffic",
                "Higher local keyword rankings", 
                "Improved local conversion rates",
                "Enhanced local brand visibility",
                "More local customer inquiries",
                "Better local search result CTR"
            ],
            "content_optimization_tips": [
                "Include location in first 100 words",
                "Use local landmarks as reference points",
                "Include local customer testimonials",
                "Add location-specific images and videos",
                "Link to local business partners",
                "Mention local events and news when relevant",
                "Include driving directions and local area information",
                "Use local phone numbers and addresses consistently"
            ]
        }
        
    except Exception as e:
        logger.error(f"Local content generation error: {e}")
        return {"error": str(e)}


@tool
def monitor_local_rankings(ranking_data: str) -> Dict[str, Any]:
    """Track local pack rankings and local search performance for data-driven optimization decisions.
    
    Args:
        ranking_data: JSON string with current rankings, keywords, locations, and tracking goals
        
    Returns:
        Dict with ranking analysis, tracking setup, and optimization recommendations
    """
    try:
        data = json.loads(ranking_data)
        
        keywords_to_track = data.get("keywords_to_track", [])
        target_locations = data.get("target_locations", [])
        current_rankings = data.get("current_rankings", {})
        competitors = data.get("competitors", [])
        tracking_history = data.get("tracking_history", [])
        business_info = data.get("business_info", {})
        
        # Local ranking analysis
        ranking_analysis = {
            "current_performance": {},
            "ranking_trends": {},
            "competitive_analysis": {},
            "local_pack_visibility": {}
        }
        
        # 1. Current Performance Analysis
        total_keywords = len(keywords_to_track)
        total_locations = len(target_locations)
        total_keyword_location_pairs = total_keywords * total_locations
        
        performance_summary = {
            "total_tracked_keywords": total_keywords,
            "total_tracked_locations": total_locations,
            "total_combinations": total_keyword_location_pairs,
            "ranking_distribution": {
                "local_pack": 0,
                "first_page": 0,
                "top_10": 0,
                "top_20": 0,
                "beyond_20": 0,
                "not_ranking": 0
            }
        }
        
        # Analyze current rankings by keyword and location
        keyword_performance = {}
        
        for keyword in keywords_to_track:
            keyword_data = {
                "keyword": keyword,
                "locations": {},
                "average_ranking": 0,
                "local_pack_appearances": 0,
                "improvement_opportunities": []
            }
            
            location_rankings = []
            
            for location in target_locations:
                city = location.get("city", "")
                state = location.get("state", "")
                location_key = f"{city}, {state}"
                
                # Get current ranking for this keyword-location combination
                ranking_key = f"{keyword}_{city}_{state}".lower().replace(" ", "_")
                current_rank = current_rankings.get(ranking_key, {})
                
                organic_rank = current_rank.get("organic_rank", 0)
                local_pack_rank = current_rank.get("local_pack_rank", 0)
                gmb_rank = current_rank.get("gmb_rank", 0)
                
                location_data = {
                    "location": location_key,
                    "organic_ranking": organic_rank,
                    "local_pack_ranking": local_pack_rank,
                    "gmb_ranking": gmb_rank,
                    "visibility_score": 0
                }
                
                # Calculate visibility score
                if local_pack_rank > 0 and local_pack_rank <= 3:
                    location_data["visibility_score"] += 50
                    performance_summary["ranking_distribution"]["local_pack"] += 1
                    keyword_data["local_pack_appearances"] += 1
                elif organic_rank > 0 and organic_rank <= 10:
                    location_data["visibility_score"] += 30
                    performance_summary["ranking_distribution"]["first_page"] += 1
                elif organic_rank > 0 and organic_rank <= 20:
                    location_data["visibility_score"] += 20
                    performance_summary["ranking_distribution"]["top_20"] += 1
                elif organic_rank > 0:
                    location_data["visibility_score"] += 10
                    performance_summary["ranking_distribution"]["beyond_20"] += 1
                else:
                    performance_summary["ranking_distribution"]["not_ranking"] += 1
                
                if gmb_rank > 0:
                    location_data["visibility_score"] += 20
                
                location_rankings.append(organic_rank if organic_rank > 0 else 100)
                keyword_data["locations"][location_key] = location_data
                
                # Identify improvement opportunities
                if local_pack_rank == 0 or local_pack_rank > 3:
                    keyword_data["improvement_opportunities"].append({
                        "location": location_key,
                        "opportunity": "Local pack optimization needed",
                        "current_rank": local_pack_rank if local_pack_rank > 0 else "Not ranking",
                        "priority": "high"
                    })
                
                if organic_rank == 0 or organic_rank > 10:
                    keyword_data["improvement_opportunities"].append({
                        "location": location_key,
                        "opportunity": "Organic ranking improvement needed",
                        "current_rank": organic_rank if organic_rank > 0 else "Not ranking",
                        "priority": "medium"
                    })
            
            # Calculate average ranking for keyword
            valid_rankings = [r for r in location_rankings if r < 100]
            keyword_data["average_ranking"] = sum(valid_rankings) / len(valid_rankings) if valid_rankings else 0
            
            keyword_performance[keyword] = keyword_data
        
        ranking_analysis["current_performance"] = {
            "summary": performance_summary,
            "keyword_performance": keyword_performance
        }
        
        # 2. Ranking Trends Analysis
        trends_analysis = {}
        
        if tracking_history:
            # Analyze historical data for trends
            for keyword in keywords_to_track:
                keyword_history = [entry for entry in tracking_history if entry.get("keyword") == keyword]
                
                if len(keyword_history) >= 2:
                    # Sort by date
                    keyword_history.sort(key=lambda x: x.get("date", ""))
                    
                    latest = keyword_history[-1]
                    previous = keyword_history[-2]
                    
                    trend_data = {
                        "keyword": keyword,
                        "trend_direction": "stable",
                        "rank_change": 0,
                        "local_pack_change": 0,
                        "trend_strength": "weak"
                    }
                    
                    # Calculate changes
                    current_organic = latest.get("organic_rank", 0)
                    previous_organic = previous.get("organic_rank", 0)
                    
                    if current_organic > 0 and previous_organic > 0:
                        rank_change = previous_organic - current_organic  # Positive = improvement
                        trend_data["rank_change"] = rank_change
                        
                        if rank_change > 0:
                            trend_data["trend_direction"] = "improving"
                        elif rank_change < 0:
                            trend_data["trend_direction"] = "declining"
                        
                        if abs(rank_change) >= 5:
                            trend_data["trend_strength"] = "strong"
                        elif abs(rank_change) >= 2:
                            trend_data["trend_strength"] = "moderate"
                    
                    # Local pack trend
                    current_local_pack = latest.get("local_pack_rank", 0)
                    previous_local_pack = previous.get("local_pack_rank", 0)
                    
                    if current_local_pack > 0 and previous_local_pack > 0:
                        local_pack_change = previous_local_pack - current_local_pack
                        trend_data["local_pack_change"] = local_pack_change
                    
                    trends_analysis[keyword] = trend_data
        
        ranking_analysis["ranking_trends"] = trends_analysis
        
        # 3. Competitive Analysis
        competitive_analysis = {}
        
        for competitor in competitors:
            competitor_name = competitor.get("name", "")
            competitor_performance = {
                "name": competitor_name,
                "local_pack_dominance": 0,
                "organic_strength": 0,
                "keyword_overlap": [],
                "competitive_gaps": []
            }
            
            # Analyze competitor performance for each keyword
            for keyword in keywords_to_track:
                competitor_rank = competitor.get("rankings", {}).get(keyword, {})
                competitor_local_pack = competitor_rank.get("local_pack_rank", 0)
                competitor_organic = competitor_rank.get("organic_rank", 0)
                
                if competitor_local_pack > 0 and competitor_local_pack <= 3:
                    competitor_performance["local_pack_dominance"] += 1
                
                if competitor_organic > 0 and competitor_organic <= 10:
                    competitor_performance["organic_strength"] += 1
                    competitor_performance["keyword_overlap"].append(keyword)
                
                # Identify gaps where competitor is stronger
                our_performance = keyword_performance.get(keyword, {})
                our_best_local_pack = min([loc.get("local_pack_ranking", 100) 
                                         for loc in our_performance.get("locations", {}).values()
                                         if loc.get("local_pack_ranking", 0) > 0] or [100])
                
                if (competitor_local_pack > 0 and competitor_local_pack < our_best_local_pack):
                    competitor_performance["competitive_gaps"].append({
                        "keyword": keyword,
                        "gap_type": "local_pack",
                        "competitor_rank": competitor_local_pack,
                        "our_rank": our_best_local_pack if our_best_local_pack < 100 else "Not ranking"
                    })
            
            competitive_analysis[competitor_name] = competitor_performance
        
        ranking_analysis["competitive_analysis"] = competitive_analysis
        
        # 4. Local Pack Visibility Analysis
        local_pack_analysis = {
            "total_local_pack_appearances": sum([kw.get("local_pack_appearances", 0) for kw in keyword_performance.values()]),
            "local_pack_penetration": 0,
            "location_performance": {},
            "optimization_priorities": []
        }
        
        # Calculate local pack penetration
        total_possible_local_pack = total_keyword_location_pairs
        local_pack_analysis["local_pack_penetration"] = (
            local_pack_analysis["total_local_pack_appearances"] / total_possible_local_pack * 100
            if total_possible_local_pack > 0 else 0
        )
        
        # Analyze performance by location
        for location in target_locations:
            city = location.get("city", "")
            state = location.get("state", "")
            location_key = f"{city}, {state}"
            
            location_stats = {
                "location": location_key,
                "local_pack_appearances": 0,
                "organic_rankings": 0,
                "avg_local_pack_position": 0,
                "improvement_priority": "low"
            }
            
            local_pack_positions = []
            
            for keyword in keywords_to_track:
                keyword_data = keyword_performance.get(keyword, {})
                location_data = keyword_data.get("locations", {}).get(location_key, {})
                
                local_pack_rank = location_data.get("local_pack_ranking", 0)
                organic_rank = location_data.get("organic_ranking", 0)
                
                if local_pack_rank > 0 and local_pack_rank <= 3:
                    location_stats["local_pack_appearances"] += 1
                    local_pack_positions.append(local_pack_rank)
                
                if organic_rank > 0 and organic_rank <= 20:
                    location_stats["organic_rankings"] += 1
            
            # Calculate average local pack position
            if local_pack_positions:
                location_stats["avg_local_pack_position"] = sum(local_pack_positions) / len(local_pack_positions)
            
            # Determine improvement priority
            local_pack_ratio = location_stats["local_pack_appearances"] / total_keywords if total_keywords > 0 else 0
            if local_pack_ratio < 0.2:
                location_stats["improvement_priority"] = "high"
            elif local_pack_ratio < 0.5:
                location_stats["improvement_priority"] = "medium"
            
            local_pack_analysis["location_performance"][location_key] = location_stats
        
        # Generate optimization priorities
        optimization_priorities = []
        
        # High priority: Keywords with no local pack presence
        no_local_pack_keywords = [kw for kw, data in keyword_performance.items() 
                                if data.get("local_pack_appearances", 0) == 0]
        
        for keyword in no_local_pack_keywords[:5]:  # Top 5 priorities
            optimization_priorities.append({
                "type": "local_pack_entry",
                "keyword": keyword,
                "priority": "critical",
                "description": f"No local pack presence for '{keyword}' - immediate optimization needed",
                "recommended_actions": [
                    "Optimize Google My Business for this keyword",
                    "Build citations with keyword variations",
                    "Create location-specific content for keyword",
                    "Acquire reviews mentioning keyword"
                ]
            })
        
        # Medium priority: Keywords ranking 4-10 in local pack
        partial_local_pack = []
        for kw, data in keyword_performance.items():
            for location, loc_data in data.get("locations", {}).items():
                local_pack_rank = loc_data.get("local_pack_ranking", 0)
                if 4 <= local_pack_rank <= 10:
                    partial_local_pack.append({
                        "keyword": kw,
                        "location": location,
                        "rank": local_pack_rank
                    })
        
        for item in partial_local_pack[:3]:  # Top 3 opportunities
            optimization_priorities.append({
                "type": "local_pack_improvement",
                "keyword": item["keyword"],
                "location": item["location"],
                "current_rank": item["rank"],
                "priority": "high",
                "description": f"'{item['keyword']}' in {item['location']} ranking #{item['rank']} in local pack",
                "recommended_actions": [
                    "Increase Google My Business engagement",
                    "Build more local citations",
                    "Improve review velocity and ratings",
                    "Create location-specific landing page"
                ]
            })
        
        local_pack_analysis["optimization_priorities"] = optimization_priorities
        
        ranking_analysis["local_pack_visibility"] = local_pack_analysis
        
        # Tracking and monitoring recommendations
        tracking_recommendations = {
            "tracking_frequency": {
                "daily": ["Local pack positions for top 5 keywords"],
                "weekly": ["All keyword rankings", "Google My Business insights"],
                "monthly": ["Comprehensive ranking report", "Competitive analysis update"]
            },
            "tracking_tools": [
                "BrightLocal or similar local rank tracker",
                "Google My Business insights",
                "Google Search Console",
                "Local SEO tracking software",
                "Manual local search checks"
            ],
            "kpi_dashboard": {
                "primary_metrics": [
                    "Average local pack position",
                    "Local pack visibility percentage",
                    "Organic local rankings",
                    "Google My Business views",
                    "Local conversion rate"
                ],
                "secondary_metrics": [
                    "Click-through rate from local searches",
                    "Local search impression share",
                    "Competitive ranking gaps",
                    "Review acquisition rate",
                    "Citation consistency score"
                ]
            }
        }
        
        # Action plan based on analysis
        action_plan = {
            "immediate_actions": [
                "Set up comprehensive local ranking tracking",
                "Address critical local pack optimization gaps",
                "Improve Google My Business optimization",
                "Begin targeted citation building campaign"
            ],
            "short_term_goals": [
                "Achieve local pack presence for top 5 keywords",
                "Improve average local pack positions",
                "Increase organic local rankings",
                "Build competitive local search visibility"
            ],
            "long_term_objectives": [
                "Dominate local pack for primary keywords",
                "Maintain top 3 local pack positions",
                "Expand to additional local keywords",
                "Build sustained competitive advantage"
            ]
        }
        
        return {
            "ranking_analysis": ranking_analysis,
            "tracking_recommendations": tracking_recommendations,
            "action_plan": action_plan,
            "performance_summary": {
                "total_keywords_tracked": total_keywords,
                "total_locations_tracked": total_locations,
                "local_pack_penetration": round(local_pack_analysis["local_pack_penetration"], 1),
                "improvement_opportunities": len(optimization_priorities),
                "competitive_gaps": sum([len(comp.get("competitive_gaps", [])) 
                                       for comp in competitive_analysis.values()])
            },
            "next_steps": [
                "Implement priority local pack optimizations",
                "Set up automated ranking monitoring",
                "Begin competitor tracking program",
                "Create monthly ranking performance reports",
                "Establish ranking improvement benchmarks"
            ]
        }
        
    except Exception as e:
        logger.error(f"Local ranking monitoring error: {e}")
        return {"error": str(e)}


@tool
def manage_local_reviews(review_data: str) -> Dict[str, Any]:
    """Monitor and respond to reviews across local platforms with professional review management strategies.
    
    Args:
        review_data: JSON string with current reviews, response strategy, and reputation management goals
        
    Returns:
        Dict with review analysis, response templates, and reputation management plan
    """
    try:
        data = json.loads(review_data)
        
        current_reviews = data.get("current_reviews", [])
        business_info = data.get("business_info", {})
        review_goals = data.get("review_goals", {})
        platforms = data.get("platforms", ["google", "yelp", "facebook"])
        competitor_reviews = data.get("competitor_reviews", [])
        response_settings = data.get("response_settings", {})
        
        # Review analysis
        review_analysis = {
            "overall_performance": {},
            "platform_breakdown": {},
            "sentiment_analysis": {},
            "review_trends": {},
            "response_performance": {}
        }
        
        # 1. Overall Performance Analysis
        total_reviews = len(current_reviews)
        
        if total_reviews == 0:
            return {
                "review_analysis": {
                    "overall_performance": {
                        "total_reviews": 0,
                        "average_rating": 0,
                        "review_distribution": {},
                        "recent_activity": 0
                    }
                },
                "recommendations": [
                    "Start review acquisition campaign immediately",
                    "Set up review monitoring across all platforms",
                    "Create review request templates and processes",
                    "Train staff on asking for reviews"
                ],
                "error": "Insufficient review data - need reviews to analyze"
            }
        
        # Calculate rating distribution
        ratings = [review.get("rating", 0) for review in current_reviews if review.get("rating", 0) > 0]
        average_rating = sum(ratings) / len(ratings) if ratings else 0
        
        rating_distribution = {}
        for i in range(1, 6):
            rating_distribution[f"{i}_star"] = len([r for r in ratings if r == i])
        
        # Recent activity (last 30 days)
        thirty_days_ago = (datetime.now() - timedelta(days=30)).isoformat()
        recent_reviews = [r for r in current_reviews 
                         if r.get("date", "2020-01-01") > thirty_days_ago]
        
        overall_performance = {
            "total_reviews": total_reviews,
            "average_rating": round(average_rating, 2),
            "rating_distribution": rating_distribution,
            "recent_reviews_30_days": len(recent_reviews),
            "review_velocity": len(recent_reviews) / 30 * 7,  # Weekly average
            "positive_review_percentage": (rating_distribution.get("5_star", 0) + rating_distribution.get("4_star", 0)) / total_reviews * 100 if total_reviews > 0 else 0,
            "negative_review_percentage": (rating_distribution.get("1_star", 0) + rating_distribution.get("2_star", 0)) / total_reviews * 100 if total_reviews > 0 else 0
        }
        
        review_analysis["overall_performance"] = overall_performance
        
        # 2. Platform Breakdown
        platform_performance = {}
        
        for platform in platforms:
            platform_reviews = [r for r in current_reviews if r.get("platform", "").lower() == platform.lower()]
            
            if platform_reviews:
                platform_ratings = [r.get("rating", 0) for r in platform_reviews]
                platform_average = sum(platform_ratings) / len(platform_ratings) if platform_ratings else 0
                
                platform_performance[platform] = {
                    "total_reviews": len(platform_reviews),
                    "average_rating": round(platform_average, 2),
                    "recent_reviews": len([r for r in platform_reviews if r.get("date", "2020-01-01") > thirty_days_ago]),
                    "response_rate": len([r for r in platform_reviews if r.get("business_response")]) / len(platform_reviews) * 100 if platform_reviews else 0,
                    "platform_importance": "high" if platform.lower() in ["google", "yelp"] else "medium"
                }
            else:
                platform_performance[platform] = {
                    "total_reviews": 0,
                    "average_rating": 0,
                    "recent_reviews": 0,
                    "response_rate": 0,
                    "status": "no_reviews_found"
                }
        
        review_analysis["platform_breakdown"] = platform_performance
        
        # 3. Sentiment Analysis and Common Themes
        positive_themes = {}
        negative_themes = {}
        common_keywords = {}
        
        for review in current_reviews:
            review_text = review.get("text", "").lower()
            rating = review.get("rating", 0)
            
            if not review_text:
                continue
            
            # Simple keyword extraction (in production, use NLP libraries)
            words = review_text.split()
            
            # Common service-related keywords
            service_keywords = ["service", "professional", "quality", "staff", "team", "work", "job", "price", "fast", "quick", "clean", "friendly", "helpful", "recommend"]
            
            for word in words:
                if word in service_keywords:
                    if word not in common_keywords:
                        common_keywords[word] = {"positive": 0, "negative": 0, "total": 0}
                    
                    common_keywords[word]["total"] += 1
                    if rating >= 4:
                        common_keywords[word]["positive"] += 1
                    elif rating <= 2:
                        common_keywords[word]["negative"] += 1
            
            # Categorize common themes
            if rating >= 4:  # Positive reviews
                if "service" in review_text:
                    positive_themes["excellent_service"] = positive_themes.get("excellent_service", 0) + 1
                if "professional" in review_text:
                    positive_themes["professionalism"] = positive_themes.get("professionalism", 0) + 1
                if "quality" in review_text:
                    positive_themes["quality_work"] = positive_themes.get("quality_work", 0) + 1
                if "recommend" in review_text:
                    positive_themes["recommendation"] = positive_themes.get("recommendation", 0) + 1
                if any(word in review_text for word in ["fast", "quick", "prompt"]):
                    positive_themes["quick_service"] = positive_themes.get("quick_service", 0) + 1
            
            elif rating <= 2:  # Negative reviews
                if "price" in review_text or "expensive" in review_text:
                    negative_themes["pricing_concerns"] = negative_themes.get("pricing_concerns", 0) + 1
                if "late" in review_text or "delay" in review_text:
                    negative_themes["timing_issues"] = negative_themes.get("timing_issues", 0) + 1
                if "communication" in review_text or "response" in review_text:
                    negative_themes["communication_issues"] = negative_themes.get("communication_issues", 0) + 1
                if "quality" in review_text:
                    negative_themes["quality_concerns"] = negative_themes.get("quality_concerns", 0) + 1
        
        sentiment_analysis = {
            "positive_themes": dict(sorted(positive_themes.items(), key=lambda x: x[1], reverse=True)[:5]),
            "negative_themes": dict(sorted(negative_themes.items(), key=lambda x: x[1], reverse=True)[:5]),
            "common_keywords": {k: v for k, v in sorted(common_keywords.items(), key=lambda x: x[1]["total"], reverse=True)[:10]}
        }
        
        review_analysis["sentiment_analysis"] = sentiment_analysis
        
        # 4. Response Performance Analysis
        total_responses = len([r for r in current_reviews if r.get("business_response")])
        response_rate = (total_responses / total_reviews * 100) if total_reviews > 0 else 0
        
        # Analyze response times (if available)
        response_times = []
        for review in current_reviews:
            if review.get("business_response") and review.get("response_date") and review.get("date"):
                try:
                    review_date = datetime.fromisoformat(review["date"])
                    response_date = datetime.fromisoformat(review["response_date"])
                    response_time = (response_date - review_date).days
                    response_times.append(response_time)
                except:
                    continue
        
        avg_response_time = sum(response_times) / len(response_times) if response_times else 0
        
        response_performance = {
            "overall_response_rate": round(response_rate, 1),
            "responses_by_rating": {},
            "average_response_time_days": round(avg_response_time, 1),
            "response_quality": "needs_analysis"
        }
        
        # Response rate by rating
        for rating in range(1, 6):
            rating_reviews = [r for r in current_reviews if r.get("rating") == rating]
            rating_responses = [r for r in rating_reviews if r.get("business_response")]
            response_performance["responses_by_rating"][f"{rating}_star"] = {
                "total": len(rating_reviews),
                "responded": len(rating_responses),
                "response_rate": (len(rating_responses) / len(rating_reviews) * 100) if rating_reviews else 0
            }
        
        review_analysis["response_performance"] = response_performance
        
        # Review Management Strategy
        management_strategy = {}
        
        # 1. Response Templates by Rating and Scenario
        response_templates = {
            "5_star_generic": f"Thank you so much for the fantastic 5-star review, {{customer_name}}! We're thrilled that you had such a positive experience with {business_info.get('name', 'our team')}. Your feedback means the world to us, and we truly appreciate you taking the time to share your experience. We look forward to serving you again in the future!",
            
            "4_star_generic": f"Thank you for the great 4-star review, {{customer_name}}! We're so glad you were pleased with our service. If there's anything we could have done to make your experience even better, please don't hesitate to reach out. We appreciate your business and look forward to exceeding your expectations next time!",
            
            "3_star_generic": f"Thank you for your feedback, {{customer_name}}. We appreciate you taking the time to review {business_info.get('name', 'our service')}. We're always looking to improve, so if there's anything specific we could have done better, please feel free to contact us directly at {business_info.get('phone', '[phone]')}. We'd love the opportunity to make things right!",
            
            "2_star_recovery": f"Thank you for your feedback, {{customer_name}}. We sincerely apologize that your experience with {business_info.get('name', 'our service')} didn't meet your expectations. This is not the level of service we strive to provide. Please contact us directly at {business_info.get('phone', '[phone]')} so we can discuss your concerns and make this right. Your satisfaction is our top priority.",
            
            "1_star_recovery": f"{{customer_name}}, we sincerely apologize for the poor experience you had with {business_info.get('name', 'our service')}. This is absolutely not acceptable, and we take full responsibility. Please contact us immediately at {business_info.get('phone', '[phone]')} or {business_info.get('email', '[email]')} so we can make this right. We're committed to resolving this issue and ensuring it never happens again.",
            
            # Specific scenario templates
            "pricing_complaint": f"Thank you for your feedback regarding pricing, {{customer_name}}. We understand that cost is an important factor, and we always strive to provide fair, competitive pricing for the quality of service we deliver. We'd be happy to discuss your concerns and explain our pricing structure. Please contact us at {business_info.get('phone', '[phone]')} so we can address this directly.",
            
            "timing_complaint": f"We sincerely apologize for the delay you experienced, {{customer_name}}. We know your time is valuable, and we fell short of our commitment to punctual service. We've reviewed our scheduling process to prevent this from happening again. Please contact us at {business_info.get('phone', '[phone]')} so we can discuss how to make this right.",
            
            "quality_complaint": f"We're very sorry to hear that our work didn't meet your expectations, {{customer_name}}. Quality is our top priority, and we clearly missed the mark. Please contact us immediately at {business_info.get('phone', '[phone]')} so we can schedule a time to review the work and make any necessary corrections at no charge.",
            
            "communication_complaint": f"Thank you for bringing this to our attention, {{customer_name}}. We apologize for any communication issues you experienced. Clear, timely communication is essential to good service, and we obviously need to improve in this area. Please contact us at {business_info.get('phone', '[phone]')} so we can discuss your concerns and ensure better communication going forward."
        }
        
        # 2. Review Acquisition Strategy
        acquisition_strategy = {
            "target_review_goals": {
                "monthly_new_reviews": max(10, total_reviews // 10),  # At least 10 or 10% of current total
                "target_average_rating": max(4.5, average_rating + 0.2),  # Improve current rating
                "platform_priorities": ["Google My Business", "Yelp", "Facebook"],
                "review_velocity_goal": "2-3 reviews per week"
            },
            
            "acquisition_tactics": [
                {
                    "tactic": "Post-service follow-up",
                    "description": "Contact satisfied customers within 24-48 hours of service completion",
                    "implementation": "Email + SMS follow-up sequence",
                    "timing": "24-48 hours after service",
                    "expected_conversion": "15-25%"
                },
                {
                    "tactic": "In-person requests",
                    "description": "Train staff to ask satisfied customers for reviews during service",
                    "implementation": "Script-based customer interaction",
                    "timing": "At completion of satisfactory service",
                    "expected_conversion": "30-40%"
                },
                {
                    "tactic": "Review request cards",
                    "description": "Leave physical cards with QR codes linking to review pages",
                    "implementation": "Custom printed cards with QR codes",
                    "timing": "Left at job completion",
                    "expected_conversion": "5-10%"
                },
                {
                    "tactic": "Email signature campaigns",
                    "description": "Include review requests in all staff email signatures",
                    "implementation": "Update email signatures with review links",
                    "timing": "Ongoing",
                    "expected_conversion": "2-5%"
                },
                {
                    "tactic": "Incentivized reviews",
                    "description": "Offer small discounts for honest reviews (where platform allows)",
                    "implementation": "5-10% discount on next service",
                    "timing": "With follow-up communications",
                    "expected_conversion": "20-30%"
                }
            ]
        }
        
        # 3. Review Monitoring and Alert System
        monitoring_system = {
            "monitoring_frequency": {
                "real_time": "New review alerts via email/SMS",
                "daily": "Review platform checks",
                "weekly": "Review performance analysis",
                "monthly": "Comprehensive review audit"
            },
            
            "alert_triggers": [
                "Any 1 or 2-star review (immediate alert)",
                "Review mentioning specific negative keywords",
                "Competitor getting significantly more reviews",
                "Sudden drop in review velocity",
                "Average rating dropping below threshold"
            ],
            
            "response_protocols": {
                "1_2_star_reviews": {
                    "response_time": "Within 2 hours during business hours",
                    "escalation": "Manager/owner involvement required",
                    "follow_up": "Direct contact within 24 hours"
                },
                "3_star_reviews": {
                    "response_time": "Within 24 hours",
                    "approach": "Professional, improvement-focused",
                    "follow_up": "Optional based on content"
                },
                "4_5_star_reviews": {
                    "response_time": "Within 48 hours",
                    "approach": "Grateful, encouraging",
                    "follow_up": "Thank you, ask for referrals"
                }
            }
        }
        
        # 4. Competitive Review Analysis
        competitive_insights = {}
        
        if competitor_reviews:
            for competitor in competitor_reviews:
                comp_name = competitor.get("name", "")
                comp_reviews = competitor.get("reviews", [])
                
                if comp_reviews:
                    comp_ratings = [r.get("rating", 0) for r in comp_reviews]
                    comp_avg = sum(comp_ratings) / len(comp_ratings) if comp_ratings else 0
                    
                    competitive_insights[comp_name] = {
                        "total_reviews": len(comp_reviews),
                        "average_rating": round(comp_avg, 2),
                        "review_velocity": len([r for r in comp_reviews if r.get("date", "2020-01-01") > thirty_days_ago]),
                        "competitive_advantage": "higher" if average_rating > comp_avg else "lower",
                        "gap_analysis": {
                            "rating_gap": round(comp_avg - average_rating, 2),
                            "volume_gap": len(comp_reviews) - total_reviews,
                            "velocity_gap": len([r for r in comp_reviews if r.get("date", "2020-01-01") > thirty_days_ago]) - len(recent_reviews)
                        }
                    }
        
        # 5. Implementation Timeline
        implementation_timeline = {
            "week_1": [
                "Set up review monitoring alerts",
                "Respond to all outstanding reviews",
                "Create review request templates",
                "Train staff on review acquisition"
            ],
            "week_2": [
                "Implement post-service follow-up system",
                "Create review request cards/materials",
                "Set up automated review requests",
                "Begin active review acquisition campaign"
            ],
            "week_3_4": [
                "Monitor review acquisition progress",
                "Optimize review request messaging",
                "Analyze competitor review strategies",
                "Refine response templates based on results"
            ],
            "month_2_ongoing": [
                "Maintain consistent review acquisition",
                "Monthly competitive analysis",
                "Quarterly strategy optimization",
                "Ongoing reputation monitoring"
            ]
        }
        
        # Recommendations based on analysis
        recommendations = []
        
        # Based on overall performance
        if average_rating < 4.0:
            recommendations.append({
                "priority": "critical",
                "category": "service_quality",
                "recommendation": "Address service quality issues immediately - low rating indicates customer satisfaction problems",
                "action_items": [
                    "Analyze negative reviews for common complaints",
                    "Implement service quality improvements",
                    "Train staff on customer service excellence",
                    "Create customer satisfaction survey system"
                ]
            })
        
        if total_reviews < 25:
            recommendations.append({
                "priority": "high",
                "category": "review_acquisition",
                "recommendation": "Increase review acquisition efforts - insufficient review volume",
                "action_items": [
                    "Implement systematic review request process",
                    "Train all staff to ask for reviews",
                    "Create incentive program for review acquisition",
                    "Set up automated follow-up sequences"
                ]
            })
        
        if response_rate < 50:
            recommendations.append({
                "priority": "medium",
                "category": "engagement",
                "recommendation": "Improve review response rate - customer engagement is lacking",
                "action_items": [
                    "Respond to all reviews within 24-48 hours",
                    "Create response templates for efficiency",
                    "Assign review management responsibilities",
                    "Set up review response alerts"
                ]
            })
        
        if len(recent_reviews) < 5:
            recommendations.append({
                "priority": "medium",
                "category": "review_velocity",
                "recommendation": "Increase review velocity - need more recent reviews",
                "action_items": [
                    "Implement immediate post-service review requests",
                    "Create multiple touchpoints for review acquisition",
                    "Follow up with recent customers",
                    "Incentivize recent customers to leave reviews"
                ]
            })
        
        return {
            "review_analysis": review_analysis,
            "management_strategy": {
                "response_templates": response_templates,
                "acquisition_strategy": acquisition_strategy,
                "monitoring_system": monitoring_system,
                "competitive_insights": competitive_insights
            },
            "implementation_timeline": implementation_timeline,
            "recommendations": recommendations,
            "success_metrics": [
                "Increased overall review volume",
                "Improved average rating",
                "Higher review response rate",
                "Faster response times",
                "Reduced negative review impact",
                "Improved customer satisfaction"
            ],
            "monitoring_kpis": [
                "Total reviews per month",
                "Average rating trend",
                "Review response rate",
                "Average response time",
                "Negative review resolution rate",
                "Customer satisfaction scores"
            ]
        }
        
    except Exception as e:
        logger.error(f"Review management error: {e}")
        return {"error": str(e)}


class LocalSEOAgent(MarketingAgent):
    """Ultimate Local SEO optimization expert agent with comprehensive Google My Business, citation building, local content creation, ranking monitoring, and review management capabilities."""

    def __init__(self, db: AsyncSession, **kwargs):
        super().__init__(
            name="local_seo_agent",
            specialty="Expert Local SEO Optimization and Local Search Marketing",
            tools=[
                optimize_google_my_business,
                manage_local_citations,
                generate_local_content,
                monitor_local_rankings,
                manage_local_reviews
            ],
            **kwargs
        )
        self.db = db
        self.ai_service = AIService()

    def _create_final_response(self, context: Dict, results: Dict) -> AIMessage:
        """Create expert Local SEO optimization response with detailed local search insights."""
        content = "🌟 INCREDIBLY POWERFUL Local SEO Expert Results:\n\n"
        
        if "gmb_optimization" in results:
            gmb = results['gmb_optimization']
            completeness_score = gmb.get('gmb_analysis', {}).get('completeness_score', 0)
            priority_count = len(gmb.get('optimization_priorities', []))
            content += f"📍 Google My Business Optimization:\n"
            content += f"   • GMB Completeness Score: {completeness_score:.1f}/100\n"
            content += f"   • Priority Optimizations: {priority_count}\n"
            content += f"   • Basic Info: {'✅ Optimized' if completeness_score > 80 else '⚠️ Needs Work'}\n"
            content += f"   • Photos & Content: {'✅ Complete' if completeness_score > 70 else '⚠️ Incomplete'}\n"
            content += f"   • Reviews Strategy: {'✅ Active' if completeness_score > 60 else '❌ Needs Setup'}\n\n"
        
        if "citation_management" in results:
            citations = results['citation_management']
            consistency_score = citations.get('citation_analysis', {}).get('nap_consistency', {}).get('consistency_score', 0)
            missing_opportunities = len(citations.get('citation_analysis', {}).get('missing_opportunities', {}).get('tier1_missing', []))
            content += f"📋 Local Citations Management:\n"
            content += f"   • NAP Consistency Score: {consistency_score}/100\n"
            content += f"   • Missing Tier 1 Citations: {missing_opportunities}\n"
            content += f"   • Total Citations: {citations.get('citation_analysis', {}).get('total_citations', 0)}\n"
            content += f"   • Building Strategy: {'✅ Comprehensive' if consistency_score > 80 else '⚠️ Needs Focus'}\n\n"
        
        if "local_content_generation" in results:
            content_gen = results['local_content_generation']
            location_pages = len(content_gen.get('content_opportunities', {}).get('location_pages', []))
            blog_topics = len(content_gen.get('content_opportunities', {}).get('local_blog_topics', []))
            content += f"📝 Local Content Strategy:\n"
            content += f"   • Location Landing Pages: {location_pages} planned\n"
            content += f"   • Local Blog Topics: {blog_topics} identified\n"
            content += f"   • Community Content: Ready for implementation\n"
            content += f"   • Content Calendar: {'✅ Complete' if location_pages > 5 else '⚠️ Basic'}\n\n"
        
        if "local_rankings_monitoring" in results:
            rankings = results['local_rankings_monitoring']
            performance = rankings.get('performance_summary', {})
            local_pack_penetration = performance.get('local_pack_penetration', 0)
            improvement_opportunities = performance.get('improvement_opportunities', 0)
            content += f"📊 Local Rankings Analysis:\n"
            content += f"   • Keywords Tracked: {performance.get('total_keywords_tracked', 0)}\n"
            content += f"   • Locations Monitored: {performance.get('total_locations_tracked', 0)}\n"
            content += f"   • Local Pack Penetration: {local_pack_penetration}%\n"
            content += f"   • Ranking Status: {'✅ Strong' if local_pack_penetration > 50 else '⚠️ Needs Improvement'}\n"
            content += f"   • Optimization Opportunities: {improvement_opportunities}\n\n"
        
        if "review_management" in results:
            reviews = results['review_management']
            overall_perf = reviews.get('review_analysis', {}).get('overall_performance', {})
            avg_rating = overall_perf.get('average_rating', 0)
            total_reviews = overall_perf.get('total_reviews', 0)
            response_rate = reviews.get('review_analysis', {}).get('response_performance', {}).get('overall_response_rate', 0)
            content += f"⭐ Reviews & Reputation Management:\n"
            content += f"   • Average Rating: {avg_rating}/5.0\n"
            content += f"   • Total Reviews: {total_reviews}\n"
            content += f"   • Response Rate: {response_rate}%\n"
            content += f"   • Review Velocity: {overall_perf.get('review_velocity', 0):.1f}/week\n"
            content += f"   • Reputation Status: {'✅ Excellent' if avg_rating > 4.5 else '⚠️ Needs Improvement'}\n\n"
        
        content += "🚀 Next Actions: Complete local SEO dominance strategy ready for implementation!\n"
        content += "💡 Pro Tip: Start with GMB optimization and citation consistency, then scale with content and review acquisition."
        
        return AIMessage(content=content)


# Helper functions for local SEO calculations and analysis
def _calculate_local_search_potential(business_data: Dict) -> Dict[str, Any]:
    """Calculate local search potential and opportunity score."""
    service_area = business_data.get("service_area", {})
    target_keywords = business_data.get("target_keywords", [])
    competition_level = business_data.get("competition_level", "medium")
    
    # Simplified calculation - in production this would use actual search volume data
    potential_score = 0
    
    # Service area population factor
    population = service_area.get("population", 50000)
    if population > 100000:
        potential_score += 40
    elif population > 50000:
        potential_score += 30
    else:
        potential_score += 20
    
    # Keyword competitiveness
    keyword_count = len(target_keywords)
    potential_score += min(keyword_count * 5, 30)
    
    # Competition level adjustment
    competition_multiplier = {
        "low": 1.2,
        "medium": 1.0,
        "high": 0.8,
        "very_high": 0.6
    }
    
    potential_score *= competition_multiplier.get(competition_level, 1.0)
    
    return {
        "potential_score": min(potential_score, 100),
        "opportunity_level": "high" if potential_score > 70 else "medium" if potential_score > 40 else "low",
        "recommended_investment": "aggressive" if potential_score > 70 else "moderate" if potential_score > 40 else "conservative"
    }


def _generate_local_schema_markup(business_data: Dict, location_data: Dict) -> str:
    """Generate local business schema markup."""
    schema = {
        "@context": "https://schema.org",
        "@type": "LocalBusiness",
        "name": business_data.get("name", ""),
        "description": business_data.get("description", ""),
        "url": business_data.get("website", ""),
        "telephone": business_data.get("phone", ""),
        "address": {
            "@type": "PostalAddress",
            "streetAddress": location_data.get("street", ""),
            "addressLocality": location_data.get("city", ""),
            "addressRegion": location_data.get("state", ""),
            "postalCode": location_data.get("zip", ""),
            "addressCountry": location_data.get("country", "US")
        }
    }
    
    # Add business hours if available
    hours = business_data.get("hours", {})
    if hours:
        opening_hours = []
        days_mapping = {
            "monday": "Mo", "tuesday": "Tu", "wednesday": "We",
            "thursday": "Th", "friday": "Fr", "saturday": "Sa", "sunday": "Su"
        }
        
        for day, times in hours.items():
            if day in days_mapping and times.get("open") and times.get("close"):
                opening_hours.append(f"{days_mapping[day]} {times['open']}-{times['close']}")
        
        if opening_hours:
            schema["openingHours"] = opening_hours
    
    # Add geo coordinates if available
    geo = location_data.get("coordinates", {})
    if geo.get("latitude") and geo.get("longitude"):
        schema["geo"] = {
            "@type": "GeoCoordinates",
            "latitude": geo["latitude"],
            "longitude": geo["longitude"]
        }
    
    return json.dumps(schema, indent=2)


def _calculate_citation_authority_score(directory_list: List[str]) -> int:
    """Calculate overall citation authority score based on directory quality."""
    # High authority directories with their scores
    authority_scores = {
        "google my business": 95,
        "apple maps": 90,
        "facebook": 90,
        "yelp": 85,
        "bing places": 85,
        "yahoo local": 80,
        "foursquare": 80,
        "better business bureau": 85,
        "yellow pages": 70,
        "superpages": 65
    }
    
    total_score = 0
    max_possible = 0
    
    for directory in authority_scores.keys():
        max_possible += authority_scores[directory]
        if directory.lower() in [d.lower() for d in directory_list]:
            total_score += authority_scores[directory]
    
    return int((total_score / max_possible) * 100) if max_possible > 0 else 0