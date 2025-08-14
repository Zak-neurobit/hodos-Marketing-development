"""
AI Endpoint Load Testing for HODOS Marketing
Tests AI content generation, optimization, and analysis endpoints under heavy load
"""

import json
import random
import time
from datetime import datetime
from typing import Dict, List

from locust import HttpUser, TaskSet, between, events, task
from locust.exception import RescheduleTask


class AILoadTestBehavior(TaskSet):
    """AI-specific load testing behaviors"""
    
    def on_start(self):
        """Initialize AI testing session"""
        self.token = None
        self.generated_content = []
        self.ai_models = ["gpt-4", "claude-3", "gemini-pro", "llama-2"]
        self.login()
    
    def login(self):
        """Authenticate for AI testing"""
        with self.client.post(
            "/api/v1/auth/login",
            json={
                "email": f"ai_tester_{random.randint(1, 100)}@test.com",
                "password": "aitest123"
            },
            catch_response=True
        ) as response:
            if response.status_code == 200:
                data = response.json()
                self.token = data.get("access_token")
                response.success()
            else:
                response.failure(f"Login failed: {response.status_code}")
                raise RescheduleTask()
    
    def get_headers(self) -> Dict[str, str]:
        """Get authorization headers"""
        return {"Authorization": f"Bearer {self.token}"}
    
    @task(30)
    def generate_marketing_content(self):
        """Test AI content generation - most common operation"""
        content_requests = [
            {
                "type": "email",
                "prompt": "Create a promotional email for summer sale with 30% discount",
                "tone": "excited",
                "length": "medium",
                "target_audience": "millennials"
            },
            {
                "type": "social_post",
                "prompt": "Write an Instagram post about our new product launch",
                "tone": "casual",
                "length": "short",
                "include_hashtags": True,
                "platform": "instagram"
            },
            {
                "type": "blog",
                "prompt": "Write a blog post about digital marketing trends in 2024",
                "tone": "professional",
                "length": "long",
                "seo_keywords": ["digital marketing", "trends", "2024", "AI"]
            },
            {
                "type": "ad_copy",
                "prompt": "Create Google Ads copy for online course platform",
                "tone": "persuasive",
                "length": "short",
                "cta": "Sign Up Now",
                "platform": "google_ads"
            },
            {
                "type": "product_description",
                "prompt": "Write product description for eco-friendly water bottle",
                "tone": "informative",
                "length": "medium",
                "features": ["BPA-free", "insulated", "sustainable"]
            }
        ]
        
        request = random.choice(content_requests)
        request["model"] = random.choice(self.ai_models)
        request["temperature"] = random.uniform(0.3, 0.9)
        
        with self.client.post(
            "/api/v1/ai-content/generate",
            json=request,
            headers=self.get_headers(),
            catch_response=True,
            timeout=60  # AI generation can take time
        ) as response:
            if response.status_code == 200:
                content = response.json()
                self.generated_content.append(content["id"])
                response.success()
            else:
                response.failure(f"Content generation failed: {response.status_code}")
    
    @task(20)
    def batch_content_generation(self):
        """Test batch AI content generation"""
        batch_size = random.randint(3, 10)
        batch_requests = []
        
        for i in range(batch_size):
            batch_requests.append({
                "type": random.choice(["email", "social_post", "ad_copy"]),
                "prompt": f"Create marketing content variant {i+1}",
                "tone": random.choice(["professional", "casual", "friendly"]),
                "model": random.choice(self.ai_models)
            })
        
        with self.client.post(
            "/api/v1/ai-content/batch-generate",
            json={"requests": batch_requests},
            headers=self.get_headers(),
            catch_response=True,
            timeout=120  # Longer timeout for batch
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Batch generation failed: {response.status_code}")
    
    @task(15)
    def content_optimization(self):
        """Test AI content optimization"""
        if self.generated_content:
            content_id = random.choice(self.generated_content)
            
            optimization_requests = [
                {
                    "action": "improve_seo",
                    "target_keywords": ["marketing", "digital", "growth"],
                    "target_length": 1500
                },
                {
                    "action": "change_tone",
                    "new_tone": random.choice(["professional", "casual", "urgent"]),
                    "maintain_message": True
                },
                {
                    "action": "personalize",
                    "audience_segments": ["tech_savvy", "budget_conscious"],
                    "personalization_level": "high"
                },
                {
                    "action": "translate",
                    "target_language": random.choice(["es", "fr", "de", "pt"]),
                    "maintain_tone": True
                }
            ]
            
            with self.client.post(
                f"/api/v1/ai-content/{content_id}/optimize",
                json=random.choice(optimization_requests),
                headers=self.get_headers(),
                catch_response=True,
                timeout=45
            ) as response:
                if response.status_code == 200:
                    response.success()
                else:
                    response.failure(f"Optimization failed: {response.status_code}")
    
    @task(12)
    def ai_powered_analytics(self):
        """Test AI-powered analytics and insights"""
        analytics_queries = [
            {
                "type": "sentiment_analysis",
                "data_source": "social_media",
                "time_range": "last_7_days",
                "breakdown_by": ["platform", "topic"]
            },
            {
                "type": "predictive_analytics",
                "metric": "conversion_rate",
                "forecast_days": 30,
                "confidence_interval": 0.95
            },
            {
                "type": "audience_insights",
                "segments": ["high_value", "new_users"],
                "analysis_depth": "detailed"
            },
            {
                "type": "content_performance",
                "content_types": ["email", "social", "blog"],
                "metrics": ["engagement", "conversion", "reach"]
            }
        ]
        
        with self.client.post(
            "/api/v1/ai-analytics/analyze",
            json=random.choice(analytics_queries),
            headers=self.get_headers(),
            catch_response=True,
            timeout=30
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"AI analytics failed: {response.status_code}")
    
    @task(10)
    def ai_recommendations(self):
        """Test AI recommendation engine"""
        recommendation_types = [
            {
                "type": "campaign_optimization",
                "campaign_id": f"campaign_{random.randint(1, 1000)}",
                "optimization_goals": ["increase_ctr", "reduce_cpa"]
            },
            {
                "type": "content_suggestions",
                "industry": random.choice(["ecommerce", "saas", "healthcare"]),
                "upcoming_events": ["black_friday", "new_year"]
            },
            {
                "type": "audience_targeting",
                "current_performance": {
                    "ctr": random.uniform(0.5, 5.0),
                    "conversion_rate": random.uniform(0.1, 3.0)
                }
            },
            {
                "type": "budget_allocation",
                "total_budget": random.randint(1000, 10000),
                "channels": ["facebook", "google", "email", "tiktok"]
            }
        ]
        
        self.client.post(
            "/api/v1/ai-content/recommendations",
            json=random.choice(recommendation_types),
            headers=self.get_headers(),
            timeout=30
        )
    
    @task(8)
    def ai_image_generation(self):
        """Test AI image generation for marketing materials"""
        image_requests = [
            {
                "prompt": "Modern tech startup office with diverse team",
                "style": "photorealistic",
                "dimensions": "1200x628",  # Facebook post
                "brand_colors": ["#1E90FF", "#FFFFFF"]
            },
            {
                "prompt": "Abstract background for email header",
                "style": "minimalist",
                "dimensions": "600x200",
                "mood": "professional"
            },
            {
                "prompt": "Product showcase for e-commerce",
                "style": "commercial",
                "dimensions": "1080x1080",  # Instagram
                "lighting": "studio"
            }
        ]
        
        with self.client.post(
            "/api/v1/ai-content/generate-image",
            json=random.choice(image_requests),
            headers=self.get_headers(),
            catch_response=True,
            timeout=90  # Image generation takes longer
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Image generation failed: {response.status_code}")
    
    @task(5)
    def ai_video_script_generation(self):
        """Test AI video script generation"""
        video_requests = [
            {
                "type": "product_demo",
                "duration": 60,  # seconds
                "platform": "youtube",
                "key_points": ["features", "benefits", "pricing"],
                "call_to_action": "Sign up for free trial"
            },
            {
                "type": "brand_story",
                "duration": 30,
                "platform": "instagram_reels",
                "tone": "inspirational",
                "target_audience": "gen_z"
            },
            {
                "type": "tutorial",
                "duration": 180,
                "platform": "youtube",
                "steps": 5,
                "complexity": "beginner"
            }
        ]
        
        self.client.post(
            "/api/v1/ai-content/video-script",
            json=random.choice(video_requests),
            headers=self.get_headers(),
            timeout=45
        )
    
    @task(6)
    def ai_competitor_content_analysis(self):
        """Test AI-powered competitor content analysis"""
        competitors = ["competitor1.com", "competitor2.com", "competitor3.com"]
        
        analysis_request = {
            "competitor_url": random.choice(competitors),
            "analysis_types": random.sample(
                ["content_quality", "seo_performance", "engagement_metrics", "posting_frequency"],
                k=random.randint(2, 4)
            ),
            "time_period": random.choice(["last_month", "last_quarter", "last_year"]),
            "compare_with_own": True
        }
        
        with self.client.post(
            "/api/v1/ai-content/competitor-analysis",
            json=analysis_request,
            headers=self.get_headers(),
            catch_response=True,
            timeout=60
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Competitor analysis failed: {response.status_code}")
    
    @task(4)
    def ai_content_moderation(self):
        """Test AI content moderation"""
        content_to_moderate = [
            "Check out our amazing new product! Best prices guaranteed!",
            "Limited time offer - 50% off everything! Act now!",
            "Congratulations! You've won a free iPhone! Click here to claim.",
            "Professional services for your business growth needs."
        ]
        
        self.client.post(
            "/api/v1/ai-content/moderate",
            json={
                "content": random.choice(content_to_moderate),
                "check_for": ["spam", "inappropriate", "misleading", "copyright"],
                "platform_rules": random.choice(["facebook", "google", "general"])
            },
            headers=self.get_headers()
        )
    
    @task(3)
    def ai_chatbot_interaction(self):
        """Test AI chatbot for customer support"""
        chat_messages = [
            "How do I create my first campaign?",
            "What's the difference between pro and enterprise plans?",
            "Can you help me optimize my email open rates?",
            "How do I integrate with Shopify?",
            "My campaign isn't getting conversions, what should I do?"
        ]
        
        # Start chat session
        with self.client.post(
            "/api/v1/ai-agents/chat/start",
            json={"type": "support"},
            headers=self.get_headers(),
            catch_response=True
        ) as response:
            if response.status_code == 200:
                session_id = response.json()["session_id"]
                response.success()
                
                # Send message
                self.client.post(
                    f"/api/v1/ai-agents/chat/{session_id}/message",
                    json={
                        "message": random.choice(chat_messages),
                        "context": {"user_tier": "pro", "account_age_days": 30}
                    },
                    headers=self.get_headers(),
                    name="/ai-agents/chat/[session]/message"
                )
            else:
                response.failure(f"Chat start failed: {response.status_code}")


class AIStressTestUser(HttpUser):
    """Simulates heavy AI API usage"""
    tasks = [AILoadTestBehavior]
    wait_time = between(0.5, 2)  # Aggressive usage pattern


class AINormalUser(HttpUser):
    """Simulates normal AI API usage"""
    tasks = [AILoadTestBehavior]
    wait_time = between(2, 5)


class AIBurstUser(HttpUser):
    """Simulates burst AI usage patterns"""
    tasks = [AILoadTestBehavior]
    
    def wait_time(self):
        """Custom wait time for burst patterns"""
        if random.random() < 0.1:  # 10% chance of burst
            return random.uniform(0.1, 0.5)
        else:
            return random.uniform(5, 10)


# Monitoring and reporting
@events.test_stop.add_listener
def generate_ai_performance_report(environment, **kwargs):
    """Generate AI-specific performance report"""
    stats = environment.stats
    
    ai_endpoints = [
        "/api/v1/ai-content/generate",
        "/api/v1/ai-content/batch-generate",
        "/api/v1/ai-analytics/analyze",
        "/api/v1/ai-content/generate-image"
    ]
    
    print("\n=== AI Endpoint Performance ===")
    for endpoint in ai_endpoints:
        if endpoint in stats.entries:
            entry = stats.entries[endpoint]
            print(f"\n{endpoint}:")
            print(f"  Requests: {entry.num_requests}")
            print(f"  Failures: {entry.num_failures}")
            print(f"  Median: {entry.median_response_time}ms")
            print(f"  95%ile: {entry.get_response_time_percentile(0.95)}ms")
            print(f"  99%ile: {entry.get_response_time_percentile(0.99)}ms")