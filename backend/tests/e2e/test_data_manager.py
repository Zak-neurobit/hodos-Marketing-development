"""E2E Test Data Manager for HODOS Marketing.

Manages realistic test data scenarios and business contexts.
"""

import json
import random
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from uuid import uuid4

import faker

fake = faker.Faker()


class BusinessScenarios:
    """Pre-defined business scenarios for E2E testing."""
    
    SAAS_COMPANY = {
        "name": "CloudSync Solutions",
        "industry": "SaaS",
        "size": "startup",
        "target_market": "Small to medium businesses",
        "unique_value_prop": "Seamless cloud synchronization for business data",
        "monthly_revenue": 50000,
        "customer_acquisition_cost": 150,
        "average_deal_size": 299,
        "conversion_rate": 0.035,
        "churn_rate": 0.05,
        "primary_channels": ["google_ads", "facebook_ads", "linkedin_ads"],
        "pain_points": [
            "High customer acquisition cost",
            "Low conversion rate from free trial to paid",
            "Difficulty reaching decision makers"
        ],
        "goals": [
            "Reduce CAC by 30%",
            "Increase trial-to-paid conversion by 25%",
            "Generate 500 qualified leads per month"
        ]
    }
    
    ECOMMERCE_STORE = {
        "name": "EcoWear Boutique",
        "industry": "E-commerce",
        "size": "small_business",
        "target_market": "Eco-conscious consumers aged 25-45",
        "unique_value_prop": "Sustainable fashion with zero waste packaging",
        "monthly_revenue": 85000,
        "average_order_value": 95,
        "conversion_rate": 0.028,
        "return_customer_rate": 0.35,
        "seasonal_peaks": ["Q4", "spring"],
        "primary_channels": ["facebook_ads", "instagram_ads", "google_ads"],
        "pain_points": [
            "Seasonal revenue fluctuations",
            "High return rates",
            "Competing with fast fashion prices"
        ],
        "goals": [
            "Increase AOV by 20%",
            "Improve customer retention by 40%",
            "Expand to new geographic markets"
        ]
    }
    
    CONSULTING_FIRM = {
        "name": "Strategic Growth Partners",
        "industry": "Professional Services",
        "size": "medium_business",
        "target_market": "Enterprise companies seeking digital transformation",
        "unique_value_prop": "AI-driven business strategy consulting",
        "monthly_revenue": 250000,
        "average_project_value": 75000,
        "project_duration_months": 6,
        "client_lifetime_value": 180000,
        "referral_rate": 0.45,
        "primary_channels": ["linkedin_ads", "content_marketing", "webinars"],
        "pain_points": [
            "Long sales cycles",
            "Difficulty demonstrating ROI",
            "Competition from larger firms"
        ],
        "goals": [
            "Shorten sales cycle by 25%",
            "Increase proposal win rate to 40%",
            "Build thought leadership presence"
        ]
    }
    
    LOCAL_RESTAURANT = {
        "name": "Bella Vista Bistro",
        "industry": "Food & Beverage",
        "size": "small_business",
        "target_market": "Local diners and food enthusiasts",
        "unique_value_prop": "Farm-to-table Italian cuisine in cozy atmosphere",
        "monthly_revenue": 32000,
        "average_check": 65,
        "covers_per_day": 120,
        "repeat_customer_rate": 0.55,
        "seasonal_impact": "moderate",
        "primary_channels": ["facebook_ads", "google_my_business", "instagram_ads"],
        "pain_points": [
            "Weather-dependent outdoor seating",
            "Staff retention challenges",
            "Food cost inflation"
        ],
        "goals": [
            "Increase weekday dinner reservations by 30%",
            "Build catering business",
            "Improve online reviews to 4.7+ stars"
        ]
    }


class CampaignTemplates:
    """Campaign templates for different business scenarios."""
    
    @staticmethod
    def lead_generation_saas() -> Dict[str, Any]:
        """Lead generation campaign for SaaS business."""
        return {
            "name": f"SaaS Lead Gen - {fake.word().title()}",
            "objective": "lead_generation",
            "budget_daily": random.randint(100, 500),
            "duration_days": random.randint(14, 90),
            "target_audience": {
                "age_range": [25, 55],
                "interests": [
                    "Business software", "Cloud computing", "Productivity tools",
                    "Small business", "Entrepreneurship"
                ],
                "job_titles": [
                    "CEO", "CTO", "Operations Manager", "IT Director",
                    "Business Owner"
                ],
                "company_sizes": ["1-50", "51-200", "201-1000"],
                "locations": ["United States", "Canada", "United Kingdom"]
            },
            "ad_content": {
                "headlines": [
                    "Stop Losing Data Between Apps",
                    "Sync Your Business Data Seamlessly",
                    "Transform Your Data Management"
                ],
                "descriptions": [
                    "CloudSync keeps your business data synchronized across all platforms automatically.",
                    "Join 10,000+ businesses who trust CloudSync for seamless data integration.",
                    "Try CloudSync free for 14 days - no credit card required."
                ],
                "call_to_actions": ["Start Free Trial", "Learn More", "Get Demo"]
            },
            "landing_page_elements": {
                "headline": "Finally, Data Sync That Actually Works",
                "subheadline": "Connect your favorite business apps in minutes, not months",
                "benefits": [
                    "Real-time synchronization",
                    "Enterprise-grade security", 
                    "No-code setup",
                    "24/7 support"
                ],
                "social_proof": "Trusted by 10,000+ businesses",
                "form_fields": ["email", "company", "employees", "current_tools"]
            }
        }
    
    @staticmethod
    def ecommerce_sales() -> Dict[str, Any]:
        """Sales campaign for e-commerce store."""
        return {
            "name": f"Eco Fashion Sale - {fake.month_name()}",
            "objective": "conversions",
            "budget_daily": random.randint(200, 800),
            "duration_days": random.randint(7, 30),
            "target_audience": {
                "age_range": [22, 50],
                "gender": ["female", "all"],
                "interests": [
                    "Sustainable fashion", "Eco-friendly products", "Fashion",
                    "Environmental causes", "Organic products"
                ],
                "behaviors": [
                    "Online shoppers", "Sustainable living", "Fashion early adopters"
                ],
                "locations": ["United States", "Canada", "Australia"]
            },
            "ad_content": {
                "headlines": [
                    "Sustainable Fashion That Doesn't Cost The Earth",
                    "Zero Waste Packaging, Maximum Style",
                    "Eco-Friendly Clothing Sale - Up to 40% Off"
                ],
                "descriptions": [
                    "Shop guilt-free fashion made from sustainable materials with zero-waste packaging.",
                    "Join the sustainable fashion movement. Quality clothing, ethical practices.",
                    "Limited time: Save on eco-friendly clothing that looks good and does good."
                ],
                "call_to_actions": ["Shop Now", "View Collection", "Save 40%"]
            },
            "product_catalog": {
                "categories": ["Dresses", "Tops", "Bottoms", "Outerwear", "Accessories"],
                "price_range": [45, 195],
                "sustainable_features": [
                    "Organic cotton", "Recycled materials", "Fair trade",
                    "Carbon neutral shipping", "Biodegradable packaging"
                ]
            }
        }
    
    @staticmethod
    def professional_services_awareness() -> Dict[str, Any]:
        """Awareness campaign for professional services."""
        return {
            "name": f"Digital Transformation Insights - Q{random.randint(1, 4)}",
            "objective": "brand_awareness",
            "budget_daily": random.randint(300, 1000),
            "duration_days": random.randint(30, 90),
            "target_audience": {
                "age_range": [30, 65],
                "job_titles": [
                    "CEO", "CIO", "CDO", "VP Digital", "Digital Director",
                    "Head of Innovation", "Chief Strategy Officer"
                ],
                "company_sizes": ["1000-5000", "5000+"],
                "industries": [
                    "Technology", "Financial Services", "Healthcare",
                    "Manufacturing", "Retail", "Media"
                ],
                "locations": ["United States", "Europe", "Australia"]
            },
            "content_themes": {
                "thought_leadership": [
                    "AI in Business Strategy",
                    "Digital Transformation ROI",
                    "Future of Work Technologies",
                    "Data-Driven Decision Making"
                ],
                "formats": ["whitepapers", "webinars", "case_studies", "research_reports"],
                "distribution_channels": ["LinkedIn", "industry_publications", "conferences"]
            },
            "success_metrics": [
                "brand_lift", "consideration_lift", "website_traffic",
                "content_downloads", "webinar_registrations"
            ]
        }


class ContactDatasets:
    """Generate realistic contact datasets for testing."""
    
    @staticmethod
    def generate_b2b_contacts(count: int = 100) -> List[Dict[str, Any]]:
        """Generate B2B contact dataset."""
        contacts = []
        
        industries = [
            "Technology", "Healthcare", "Financial Services", "Manufacturing",
            "Retail", "Education", "Media", "Consulting", "Real Estate"
        ]
        
        company_sizes = ["1-10", "11-50", "51-200", "201-1000", "1000+"]
        
        job_levels = {
            "C-Level": ["CEO", "CTO", "CMO", "CFO", "COO"],
            "VP": ["VP Sales", "VP Marketing", "VP Operations", "VP Engineering"],
            "Director": ["Director Marketing", "Director Sales", "Director IT"],
            "Manager": ["Marketing Manager", "Sales Manager", "IT Manager"],
            "Individual Contributor": ["Marketing Specialist", "Sales Rep", "Developer"]
        }
        
        for _ in range(count):
            industry = random.choice(industries)
            company_size = random.choice(company_sizes)
            level = random.choice(list(job_levels.keys()))
            job_title = random.choice(job_levels[level])
            
            contact = {
                "first_name": fake.first_name(),
                "last_name": fake.last_name(),
                "email": fake.email(),
                "phone": fake.phone_number(),
                "company": fake.company(),
                "industry": industry,
                "job_title": job_title,
                "job_level": level,
                "company_size": company_size,
                "location": {
                    "city": fake.city(),
                    "state": fake.state(),
                    "country": fake.country_code()
                },
                "linkedin_url": f"https://linkedin.com/in/{fake.user_name()}",
                "lead_source": random.choice([
                    "Website", "LinkedIn", "Google Ads", "Facebook Ads",
                    "Referral", "Trade Show", "Content Download"
                ]),
                "lead_score": random.randint(0, 100),
                "lifecycle_stage": random.choice([
                    "subscriber", "lead", "marketing_qualified_lead",
                    "sales_qualified_lead", "opportunity", "customer"
                ]),
                "created_at": fake.date_time_between(start_date="-1y", end_date="now"),
                "custom_fields": {
                    "budget": random.choice(["<$10K", "$10K-$50K", "$50K-$100K", "$100K+"]),
                    "timeline": random.choice(["Immediate", "3-6 months", "6-12 months", "12+ months"]),
                    "pain_points": random.sample([
                        "Manual processes", "Data silos", "Scalability issues",
                        "Security concerns", "Integration challenges"
                    ], random.randint(1, 3))
                }
            }
            contacts.append(contact)
        
        return contacts
    
    @staticmethod
    def generate_b2c_contacts(count: int = 500) -> List[Dict[str, Any]]:
        """Generate B2C contact dataset."""
        contacts = []
        
        age_ranges = ["18-24", "25-34", "35-44", "45-54", "55-64", "65+"]
        income_levels = ["<$25K", "$25K-$50K", "$50K-$75K", "$75K-$100K", "$100K+"]
        
        interests = [
            "Fashion", "Technology", "Travel", "Food & Dining", "Fitness",
            "Home & Garden", "Arts & Culture", "Sports", "Music", "Books",
            "Gaming", "Photography", "Cooking", "Pets", "Environment"
        ]
        
        for _ in range(count):
            age_range = random.choice(age_ranges)
            
            contact = {
                "first_name": fake.first_name(),
                "last_name": fake.last_name(),
                "email": fake.email(),
                "phone": fake.phone_number(),
                "age_range": age_range,
                "gender": random.choice(["Male", "Female", "Other", "Prefer not to say"]),
                "location": {
                    "city": fake.city(),
                    "state": fake.state(),
                    "zip_code": fake.zipcode(),
                    "country": fake.country_code()
                },
                "income_level": random.choice(income_levels),
                "marital_status": random.choice(["Single", "Married", "Divorced", "Widowed"]),
                "children": random.choice([True, False]),
                "interests": random.sample(interests, random.randint(2, 6)),
                "shopping_behavior": {
                    "online_shopper": random.choice([True, False]),
                    "brand_loyal": random.choice([True, False]),
                    "price_sensitive": random.choice([True, False]),
                    "early_adopter": random.choice([True, False])
                },
                "communication_preferences": {
                    "email": True,
                    "sms": random.choice([True, False]),
                    "phone": random.choice([True, False]),
                    "push_notifications": random.choice([True, False])
                },
                "purchase_history": {
                    "total_orders": random.randint(0, 50),
                    "total_spent": round(random.uniform(0, 5000), 2),
                    "average_order_value": round(random.uniform(20, 200), 2),
                    "last_purchase": fake.date_time_between(start_date="-2y", end_date="now"),
                    "favorite_categories": random.sample([
                        "Electronics", "Clothing", "Home", "Beauty", "Sports",
                        "Books", "Food", "Automotive", "Health"
                    ], random.randint(1, 3))
                },
                "lead_source": random.choice([
                    "Organic Social", "Paid Social", "Email Marketing",
                    "Google Ads", "Referral", "Direct", "Influencer"
                ]),
                "created_at": fake.date_time_between(start_date="-2y", end_date="now")
            }
            contacts.append(contact)
        
        return contacts


class PerformanceSimulator:
    """Simulate realistic campaign performance data."""
    
    @staticmethod
    def generate_campaign_performance(
        campaign_type: str,
        budget: float,
        duration_days: int,
        industry: str = "technology"
    ) -> Dict[str, Any]:
        """Generate realistic campaign performance metrics."""
        
        # Industry benchmarks (simplified)
        benchmarks = {
            "technology": {
                "ctr": (1.5, 3.0),
                "cpc": (2.0, 8.0),
                "conversion_rate": (0.02, 0.05),
                "cpa": (50, 200)
            },
            "ecommerce": {
                "ctr": (0.8, 2.0),
                "cpc": (1.0, 4.0),
                "conversion_rate": (0.01, 0.03),
                "cpa": (25, 100)
            },
            "professional_services": {
                "ctr": (2.0, 4.5),
                "cpc": (3.0, 15.0),
                "conversion_rate": (0.03, 0.08),
                "cpa": (100, 500)
            },
            "food_beverage": {
                "ctr": (1.0, 2.5),
                "cpc": (0.5, 2.0),
                "conversion_rate": (0.02, 0.06),
                "cpa": (10, 50)
            }
        }
        
        benchmark = benchmarks.get(industry, benchmarks["technology"])
        
        # Base metrics
        daily_budget = budget / duration_days
        cpc = random.uniform(*benchmark["cpc"])
        ctr = random.uniform(*benchmark["ctr"]) / 100
        conversion_rate = random.uniform(*benchmark["conversion_rate"])
        
        # Calculate derived metrics
        clicks_per_day = daily_budget / cpc
        impressions_per_day = clicks_per_day / ctr
        conversions_per_day = clicks_per_day * conversion_rate
        
        # Total metrics
        total_impressions = int(impressions_per_day * duration_days)
        total_clicks = int(clicks_per_day * duration_days)
        total_conversions = int(conversions_per_day * duration_days)
        total_spend = total_clicks * cpc
        
        # Calculate final metrics
        actual_ctr = (total_clicks / total_impressions) * 100 if total_impressions > 0 else 0
        actual_cpc = total_spend / total_clicks if total_clicks > 0 else 0
        actual_conversion_rate = (total_conversions / total_clicks) * 100 if total_clicks > 0 else 0
        cpa = total_spend / total_conversions if total_conversions > 0 else 0
        
        # Daily breakdown
        daily_data = []
        for day in range(duration_days):
            day_impressions = int(impressions_per_day * random.uniform(0.7, 1.3))
            day_clicks = int(day_impressions * (ctr + random.uniform(-0.001, 0.001)))
            day_conversions = int(day_clicks * (conversion_rate + random.uniform(-0.01, 0.01)))
            day_spend = day_clicks * (cpc + random.uniform(-0.5, 0.5))
            
            daily_data.append({
                "date": (datetime.now() - timedelta(days=duration_days-day-1)).strftime("%Y-%m-%d"),
                "impressions": max(0, day_impressions),
                "clicks": max(0, day_clicks),
                "conversions": max(0, day_conversions),
                "spend": max(0, round(day_spend, 2)),
                "ctr": round((day_clicks / day_impressions) * 100, 2) if day_impressions > 0 else 0,
                "cpc": round(day_spend / day_clicks, 2) if day_clicks > 0 else 0,
                "conversion_rate": round((day_conversions / day_clicks) * 100, 2) if day_clicks > 0 else 0
            })
        
        return {
            "summary": {
                "total_impressions": total_impressions,
                "total_clicks": total_clicks,
                "total_conversions": total_conversions,
                "total_spend": round(total_spend, 2),
                "ctr": round(actual_ctr, 2),
                "cpc": round(actual_cpc, 2),
                "conversion_rate": round(actual_conversion_rate, 2),
                "cpa": round(cpa, 2),
                "roas": round(random.uniform(2.0, 6.0), 2)  # Simplified ROAS
            },
            "daily_breakdown": daily_data,
            "top_performing_creatives": [
                {
                    "creative_id": f"cr_{i}",
                    "impressions": random.randint(1000, 10000),
                    "clicks": random.randint(50, 500),
                    "conversions": random.randint(2, 25),
                    "ctr": round(random.uniform(1.0, 4.0), 2),
                    "conversion_rate": round(random.uniform(2.0, 8.0), 2)
                }
                for i in range(1, 4)
            ],
            "audience_insights": {
                "top_demographics": [
                    {"age_range": "25-34", "clicks": random.randint(100, 500)},
                    {"age_range": "35-44", "clicks": random.randint(80, 300)},
                    {"age_range": "45-54", "clicks": random.randint(60, 200)}
                ],
                "device_performance": {
                    "mobile": {"clicks": random.randint(200, 800), "conversion_rate": round(random.uniform(2.0, 4.0), 2)},
                    "desktop": {"clicks": random.randint(100, 400), "conversion_rate": round(random.uniform(3.0, 6.0), 2)},
                    "tablet": {"clicks": random.randint(20, 100), "conversion_rate": round(random.uniform(1.5, 3.5), 2)}
                },
                "geographic_performance": [
                    {"location": "California", "clicks": random.randint(50, 200), "conversion_rate": round(random.uniform(2.0, 5.0), 2)},
                    {"location": "New York", "clicks": random.randint(40, 150), "conversion_rate": round(random.uniform(1.8, 4.5), 2)},
                    {"location": "Texas", "clicks": random.randint(35, 120), "conversion_rate": round(random.uniform(2.2, 4.8), 2)}
                ]
            }
        }


class TestDataManager:
    """Central manager for all E2E test data."""
    
    def __init__(self):
        self.business_scenarios = BusinessScenarios()
        self.campaign_templates = CampaignTemplates()
        self.contact_datasets = ContactDatasets()
        self.performance_simulator = PerformanceSimulator()
    
    def get_complete_business_scenario(self, scenario_type: str) -> Dict[str, Any]:
        """Get complete business scenario with campaigns and contacts."""
        scenarios = {
            "saas": self.business_scenarios.SAAS_COMPANY,
            "ecommerce": self.business_scenarios.ECOMMERCE_STORE,
            "consulting": self.business_scenarios.CONSULTING_FIRM,
            "restaurant": self.business_scenarios.LOCAL_RESTAURANT
        }
        
        business = scenarios.get(scenario_type, scenarios["saas"])
        
        # Generate appropriate campaign templates
        if scenario_type == "saas":
            campaigns = [
                self.campaign_templates.lead_generation_saas(),
                self.campaign_templates.professional_services_awareness()
            ]
            contacts = self.contact_datasets.generate_b2b_contacts(50)
        elif scenario_type == "ecommerce":
            campaigns = [
                self.campaign_templates.ecommerce_sales()
            ]
            contacts = self.contact_datasets.generate_b2c_contacts(200)
        else:
            campaigns = [
                self.campaign_templates.lead_generation_saas()
            ]
            contacts = self.contact_datasets.generate_b2b_contacts(30)
        
        return {
            "business": business,
            "campaigns": campaigns,
            "contacts": contacts,
            "performance_data": [
                self.performance_simulator.generate_campaign_performance(
                    campaign["objective"],
                    campaign["budget_daily"] * campaign["duration_days"],
                    campaign["duration_days"],
                    business["industry"].lower()
                )
                for campaign in campaigns
            ]
        }
    
    def export_scenario_data(self, scenario_type: str, file_path: str):
        """Export scenario data to JSON file."""
        scenario_data = self.get_complete_business_scenario(scenario_type)
        
        # Convert datetime objects to strings
        def serialize_datetime(obj):
            if isinstance(obj, datetime):
                return obj.isoformat()
            raise TypeError(f"Object of type {type(obj)} is not JSON serializable")
        
        with open(file_path, 'w') as f:
            json.dump(scenario_data, f, indent=2, default=serialize_datetime)
    
    def load_scenario_data(self, file_path: str) -> Dict[str, Any]:
        """Load scenario data from JSON file."""
        with open(file_path, 'r') as f:
            return json.load(f)


# Global instance for easy access in tests
test_data_manager = TestDataManager()