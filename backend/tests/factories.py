"""Test data factories for generating test objects."""
import random
import string
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from uuid import uuid4

from faker import Faker

fake = Faker()


class UserFactory:
    """Factory for creating test users."""
    
    @staticmethod
    def create_user_data(**kwargs) -> Dict[str, Any]:
        """Create user data."""
        data = {
            "email": kwargs.get("email", fake.email()),
            "password": kwargs.get("password", "Test123!@#"),
            "full_name": kwargs.get("full_name", fake.name()),
            "company": kwargs.get("company", fake.company()),
            "phone": kwargs.get("phone", fake.phone_number()),
            "timezone": kwargs.get("timezone", "UTC"),
            "language": kwargs.get("language", "en"),
            "marketing_consent": kwargs.get("marketing_consent", True)
        }
        return data
    
    @staticmethod
    def create_bulk_users(count: int = 10) -> List[Dict[str, Any]]:
        """Create multiple users."""
        return [UserFactory.create_user_data() for _ in range(count)]


class WorkspaceFactory:
    """Factory for creating test workspaces."""
    
    @staticmethod
    def create_workspace_data(**kwargs) -> Dict[str, Any]:
        """Create workspace data."""
        data = {
            "name": kwargs.get("name", f"{fake.company()} Workspace"),
            "description": kwargs.get("description", fake.text(max_nb_chars=200)),
            "industry": kwargs.get("industry", random.choice([
                "ecommerce", "saas", "finance", "healthcare", "education"
            ])),
            "settings": kwargs.get("settings", {
                "currency": "USD",
                "timezone": "America/New_York",
                "fiscal_year_start": "january",
                "week_starts_on": "monday"
            }),
            "team_size": kwargs.get("team_size", random.choice([
                "1-10", "11-50", "51-200", "201-500", "500+"
            ]))
        }
        return data


class CampaignFactory:
    """Factory for creating test campaigns."""
    
    @staticmethod
    def create_campaign_data(workspace_id: str, **kwargs) -> Dict[str, Any]:
        """Create campaign data."""
        start_date = kwargs.get("start_date", datetime.utcnow())
        end_date = kwargs.get("end_date", start_date + timedelta(days=30))
        
        data = {
            "name": kwargs.get("name", f"{fake.catch_phrase()} Campaign"),
            "workspace_id": workspace_id,
            "description": kwargs.get("description", fake.text(max_nb_chars=500)),
            "objective": kwargs.get("objective", random.choice([
                "brand_awareness", "traffic", "conversions", "lead_generation"
            ])),
            "platforms": kwargs.get("platforms", random.sample(
                ["facebook", "google", "linkedin", "tiktok", "twitter"], 
                k=random.randint(1, 3)
            )),
            "budget": kwargs.get("budget", {
                "total": random.randint(1000, 50000),
                "daily": random.randint(50, 1000),
                "currency": "USD"
            }),
            "schedule": kwargs.get("schedule", {
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "timezone": "UTC",
                "dayparting": {
                    "enabled": False,
                    "schedule": []
                }
            }),
            "targeting": kwargs.get("targeting", CampaignFactory._generate_targeting()),
            "creative": kwargs.get("creative", CampaignFactory._generate_creative()),
            "tracking": kwargs.get("tracking", {
                "utm_source": "hodos",
                "utm_medium": "cpc",
                "utm_campaign": fake.slug(),
                "pixel_ids": []
            })
        }
        return data
    
    @staticmethod
    def _generate_targeting() -> Dict[str, Any]:
        """Generate targeting data."""
        return {
            "demographics": {
                "age_min": random.randint(18, 35),
                "age_max": random.randint(36, 65),
                "genders": random.choice([["all"], ["male"], ["female"], ["male", "female"]])
            },
            "locations": [
                {
                    "country": fake.country_code(),
                    "cities": [fake.city() for _ in range(random.randint(1, 5))],
                    "radius": random.randint(10, 50),
                    "radius_unit": "miles"
                }
            ],
            "interests": fake.words(nb=random.randint(3, 10)),
            "behaviors": fake.words(nb=random.randint(2, 5)),
            "custom_audiences": [],
            "lookalike_audiences": []
        }
    
    @staticmethod
    def _generate_creative() -> Dict[str, Any]:
        """Generate creative data."""
        ad_format = random.choice(["image", "video", "carousel", "collection"])
        
        creative = {
            "ad_format": ad_format,
            "primary_text": fake.text(max_nb_chars=125),
            "headline": fake.catch_phrase(),
            "description": fake.text(max_nb_chars=90),
            "call_to_action": random.choice([
                "LEARN_MORE", "SHOP_NOW", "SIGN_UP", "DOWNLOAD", "CONTACT_US"
            ]),
            "landing_page_url": fake.url()
        }
        
        if ad_format == "image":
            creative["images"] = [f"https://placeholder.com/1200x628/{i}.jpg" 
                                 for i in range(random.randint(1, 3))]
        elif ad_format == "video":
            creative["videos"] = [{
                "url": f"https://placeholder.com/video/{i}.mp4",
                "thumbnail": f"https://placeholder.com/1200x628/{i}.jpg",
                "duration": random.randint(15, 60)
            } for i in range(random.randint(1, 2))]
        
        return creative


class ContentFactory:
    """Factory for creating AI content generation requests."""
    
    @staticmethod
    def create_content_request(**kwargs) -> Dict[str, Any]:
        """Create content generation request."""
        content_types = [
            "social_post", "email_subject", "email_body", "ad_headline",
            "ad_description", "blog_post", "landing_page_copy", "video_script"
        ]
        
        content_type = kwargs.get("content_type", random.choice(content_types))
        
        data = {
            "content_type": content_type,
            "prompt": kwargs.get("prompt", fake.sentence()),
            "parameters": kwargs.get("parameters", 
                ContentFactory._get_parameters_for_type(content_type)
            ),
            "brand_voice": kwargs.get("brand_voice", {
                "tone": random.choice(["professional", "casual", "friendly", "authoritative"]),
                "personality": fake.words(nb=3),
                "avoid_words": fake.words(nb=5),
                "key_messages": [fake.sentence() for _ in range(3)]
            }),
            "target_audience": kwargs.get("target_audience", {
                "demographics": {
                    "age_range": "25-44",
                    "gender": "all",
                    "income_level": "middle"
                },
                "psychographics": {
                    "interests": fake.words(nb=5),
                    "values": fake.words(nb=3),
                    "lifestyle": fake.word()
                }
            })
        }
        
        return data
    
    @staticmethod
    def _get_parameters_for_type(content_type: str) -> Dict[str, Any]:
        """Get parameters based on content type."""
        params = {
            "social_post": {
                "platform": random.choice(["facebook", "instagram", "twitter", "linkedin"]),
                "length": random.choice(["short", "medium", "long"]),
                "include_hashtags": True,
                "include_emojis": random.choice([True, False])
            },
            "email_subject": {
                "max_length": 60,
                "urgency_level": random.choice(["low", "medium", "high"]),
                "personalization": True
            },
            "ad_headline": {
                "platform": random.choice(["google", "facebook"]),
                "max_chars": 30,
                "include_brand": True
            },
            "blog_post": {
                "word_count": random.choice([500, 800, 1000, 1500]),
                "seo_keywords": fake.words(nb=5),
                "include_meta_description": True,
                "tone": random.choice(["informative", "persuasive", "educational"])
            }
        }
        
        return params.get(content_type, {})


class AnalyticsFactory:
    """Factory for creating analytics data."""
    
    @staticmethod
    def create_metrics_data(days: int = 30) -> List[Dict[str, Any]]:
        """Create time series metrics data."""
        data = []
        base_date = datetime.utcnow() - timedelta(days=days)
        
        for i in range(days):
            date = base_date + timedelta(days=i)
            impressions = random.randint(5000, 50000)
            clicks = int(impressions * random.uniform(0.02, 0.05))
            conversions = int(clicks * random.uniform(0.01, 0.05))
            spend = round(random.uniform(100, 1000), 2)
            
            data.append({
                "date": date.isoformat(),
                "impressions": impressions,
                "clicks": clicks,
                "conversions": conversions,
                "spend": spend,
                "ctr": round(clicks / impressions * 100, 2),
                "cpc": round(spend / clicks, 2) if clicks > 0 else 0,
                "cpa": round(spend / conversions, 2) if conversions > 0 else 0,
                "roas": round(random.uniform(2, 6), 2)
            })
        
        return data
    
    @staticmethod
    def create_platform_breakdown() -> Dict[str, Dict[str, Any]]:
        """Create platform performance breakdown."""
        platforms = ["facebook", "google", "linkedin", "tiktok"]
        breakdown = {}
        
        for platform in platforms:
            impressions = random.randint(10000, 100000)
            clicks = int(impressions * random.uniform(0.02, 0.05))
            conversions = int(clicks * random.uniform(0.01, 0.05))
            spend = round(random.uniform(500, 5000), 2)
            
            breakdown[platform] = {
                "impressions": impressions,
                "clicks": clicks,
                "conversions": conversions,
                "spend": spend,
                "ctr": round(clicks / impressions * 100, 2),
                "cpc": round(spend / clicks, 2) if clicks > 0 else 0,
                "optimization_score": round(random.uniform(60, 95), 1)
            }
        
        return breakdown


class BillingFactory:
    """Factory for creating billing data."""
    
    @staticmethod
    def create_invoice_data(**kwargs) -> Dict[str, Any]:
        """Create invoice data."""
        subtotal = kwargs.get("subtotal", round(random.uniform(100, 5000), 2))
        tax_rate = kwargs.get("tax_rate", 0.08)
        tax = round(subtotal * tax_rate, 2)
        
        return {
            "invoice_id": kwargs.get("invoice_id", f"INV-{uuid4().hex[:8].upper()}"),
            "invoice_date": kwargs.get("invoice_date", datetime.utcnow().isoformat()),
            "due_date": kwargs.get("due_date", 
                (datetime.utcnow() + timedelta(days=30)).isoformat()
            ),
            "status": kwargs.get("status", random.choice(["paid", "pending", "overdue"])),
            "line_items": kwargs.get("line_items", [
                {
                    "description": "HODOS Marketing Platform - Professional Plan",
                    "quantity": 1,
                    "unit_price": subtotal,
                    "total": subtotal
                }
            ]),
            "subtotal": subtotal,
            "tax": tax,
            "total": subtotal + tax,
            "currency": kwargs.get("currency", "USD"),
            "payment_method": kwargs.get("payment_method", {
                "type": "card",
                "last4": f"{random.randint(1000, 9999)}"
            })
        }
    
    @staticmethod
    def create_subscription_data(**kwargs) -> Dict[str, Any]:
        """Create subscription data."""
        plans = {
            "starter": {"price": 99, "limits": {"campaigns": 10, "users": 3}},
            "professional": {"price": 299, "limits": {"campaigns": 50, "users": 10}},
            "enterprise": {"price": 999, "limits": {"campaigns": -1, "users": -1}}
        }
        
        plan = kwargs.get("plan", random.choice(list(plans.keys())))
        
        return {
            "subscription_id": kwargs.get("subscription_id", f"SUB-{uuid4().hex[:8].upper()}"),
            "plan": plan,
            "status": kwargs.get("status", "active"),
            "billing_cycle": kwargs.get("billing_cycle", "monthly"),
            "price": plans[plan]["price"],
            "limits": plans[plan]["limits"],
            "current_period_start": datetime.utcnow().isoformat(),
            "current_period_end": (datetime.utcnow() + timedelta(days=30)).isoformat(),
            "trial_end": kwargs.get("trial_end"),
            "cancel_at_period_end": kwargs.get("cancel_at_period_end", False)
        }


class PlatformFactory:
    """Factory for creating platform integration data."""
    
    @staticmethod
    def create_platform_account(**kwargs) -> Dict[str, Any]:
        """Create platform account data."""
        platform = kwargs.get("platform", random.choice(
            ["facebook", "google", "linkedin", "tiktok", "twitter"]
        ))
        
        return {
            "platform": platform,
            "account_id": kwargs.get("account_id", f"{platform}_{uuid4().hex[:8]}"),
            "account_name": kwargs.get("account_name", 
                f"{fake.company()} {platform.title()} Account"
            ),
            "status": kwargs.get("status", "connected"),
            "credentials": kwargs.get("credentials", {
                "access_token": f"test_token_{uuid4().hex}",
                "refresh_token": f"refresh_token_{uuid4().hex}",
                "expires_at": (datetime.utcnow() + timedelta(days=30)).isoformat()
            }),
            "settings": kwargs.get("settings", {
                "sync_frequency": "hourly",
                "auto_optimization": True,
                "budget_alerts": True
            }),
            "metrics_summary": kwargs.get("metrics_summary", {
                "total_campaigns": random.randint(5, 50),
                "active_campaigns": random.randint(1, 20),
                "total_spend": round(random.uniform(1000, 50000), 2),
                "last_sync": datetime.utcnow().isoformat()
            })
        }