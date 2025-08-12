"""
Performance and Load Testing Suite for HODOS Marketing API
Uses Locust for simulating realistic user behavior and load patterns
"""

import json
import random
import time
from datetime import datetime, timedelta
from locust import HttpUser, task, between, events
from locust.runners import MasterRunner
import jwt

# Configuration
API_BASE_URL = "http://localhost:8000/api/v1"
JWT_SECRET = "your-secret-key"  # Should match backend settings


class AuthenticatedUser:
    """Mixin for authenticated API requests"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.token = None
        self.user_id = None
        self.workspace_id = None
        self.campaign_ids = []
        
    def on_start(self):
        """Called when a user starts - handles authentication"""
        self.login()
        self.create_workspace()
        
    def login(self):
        """Authenticate and get JWT token"""
        response = self.client.post(
            f"{API_BASE_URL}/auth/login",
            json={
                "email": f"test_{self.environment.runner.user_count}@example.com",
                "password": "TestPassword123!"
            }
        )
        
        if response.status_code == 200:
            data = response.json()
            self.token = data["access_token"]
            self.user_id = data["user"]["id"]
            self.client.headers.update({"Authorization": f"Bearer {self.token}"})
        else:
            # Register new user if login fails
            self.register()
            
    def register(self):
        """Register a new test user"""
        response = self.client.post(
            f"{API_BASE_URL}/auth/register",
            json={
                "email": f"test_{self.environment.runner.user_count}@example.com",
                "password": "TestPassword123!",
                "name": f"Test User {self.environment.runner.user_count}"
            }
        )
        
        if response.status_code in [200, 201]:
            data = response.json()
            self.token = data["access_token"]
            self.user_id = data["user"]["id"]
            self.client.headers.update({"Authorization": f"Bearer {self.token}"})
            
    def create_workspace(self):
        """Create a test workspace"""
        response = self.client.post(
            f"{API_BASE_URL}/workspaces",
            json={
                "name": f"Test Workspace {self.environment.runner.user_count}",
                "description": "Performance testing workspace"
            }
        )
        
        if response.status_code in [200, 201]:
            self.workspace_id = response.json()["id"]


class MarketingAPIUser(AuthenticatedUser, HttpUser):
    """Simulates a typical marketing platform user"""
    
    wait_time = between(1, 5)  # Wait 1-5 seconds between tasks
    
    @task(3)
    def view_campaigns(self):
        """View campaign list - most common operation"""
        if self.workspace_id:
            self.client.get(
                f"{API_BASE_URL}/campaigns",
                params={"workspace_id": self.workspace_id},
                name="/campaigns [LIST]"
            )
    
    @task(2)
    def create_campaign(self):
        """Create a new campaign"""
        if self.workspace_id:
            response = self.client.post(
                f"{API_BASE_URL}/campaigns",
                json={
                    "workspace_id": self.workspace_id,
                    "name": f"Performance Test Campaign {random.randint(1000, 9999)}",
                    "platform": random.choice(["facebook", "google", "tiktok"]),
                    "budget": random.randint(100, 10000),
                    "start_date": datetime.utcnow().isoformat(),
                    "end_date": (datetime.utcnow() + timedelta(days=30)).isoformat()
                },
                name="/campaigns [CREATE]"
            )
            
            if response.status_code in [200, 201]:
                campaign_id = response.json()["id"]
                self.campaign_ids.append(campaign_id)
    
    @task(4)
    def view_analytics(self):
        """View analytics dashboard"""
        if self.workspace_id:
            self.client.get(
                f"{API_BASE_URL}/analytics/dashboard",
                params={
                    "workspace_id": self.workspace_id,
                    "period": "last_30_days"
                },
                name="/analytics/dashboard"
            )
    
    @task(2)
    def generate_ai_content(self):
        """Generate AI content"""
        if self.workspace_id and self.campaign_ids:
            self.client.post(
                f"{API_BASE_URL}/ai/generate",
                json={
                    "campaign_id": random.choice(self.campaign_ids),
                    "content_type": random.choice(["ad_copy", "image", "video"]),
                    "prompt": "Create engaging content for our product launch",
                    "platform": random.choice(["facebook", "instagram", "tiktok"])
                },
                name="/ai/generate"
            )
    
    @task(1)
    def optimize_campaign(self):
        """Run campaign optimization"""
        if self.campaign_ids:
            campaign_id = random.choice(self.campaign_ids)
            self.client.post(
                f"{API_BASE_URL}/optimization/campaigns/{campaign_id}/optimize",
                json={"optimization_type": "budget"},
                name="/optimization/campaigns/optimize"
            )
    
    @task(3)
    def view_platform_accounts(self):
        """View connected platform accounts"""
        if self.workspace_id:
            self.client.get(
                f"{API_BASE_URL}/platforms/accounts",
                params={"workspace_id": self.workspace_id},
                name="/platforms/accounts"
            )
    
    @task(1)
    def create_retargeting_campaign(self):
        """Create retargeting campaign"""
        if self.workspace_id:
            self.client.post(
                f"{API_BASE_URL}/retargeting/campaigns",
                json={
                    "workspace_id": self.workspace_id,
                    "name": f"Retargeting Test {random.randint(1000, 9999)}",
                    "strategy_type": "cart_abandonment",
                    "audience_size": random.randint(1000, 50000),
                    "budget": random.randint(500, 5000)
                },
                name="/retargeting/campaigns [CREATE]"
            )


class HeavyAPIUser(AuthenticatedUser, HttpUser):
    """Simulates heavy API usage - data exports, bulk operations"""
    
    wait_time = between(2, 10)
    
    @task(1)
    def export_analytics_data(self):
        """Export large analytics dataset"""
        if self.workspace_id:
            self.client.get(
                f"{API_BASE_URL}/analytics/export",
                params={
                    "workspace_id": self.workspace_id,
                    "start_date": (datetime.utcnow() - timedelta(days=90)).isoformat(),
                    "end_date": datetime.utcnow().isoformat(),
                    "format": "csv"
                },
                name="/analytics/export"
            )
    
    @task(2)
    def bulk_campaign_update(self):
        """Bulk update campaigns"""
        if self.workspace_id and len(self.campaign_ids) > 5:
            self.client.post(
                f"{API_BASE_URL}/campaigns/bulk-update",
                json={
                    "campaign_ids": self.campaign_ids[:5],
                    "updates": {
                        "status": "paused",
                        "budget_increase": 10
                    }
                },
                name="/campaigns/bulk-update"
            )
    
    @task(1)
    def generate_comprehensive_report(self):
        """Generate comprehensive marketing report"""
        if self.workspace_id:
            self.client.post(
                f"{API_BASE_URL}/reports/generate",
                json={
                    "workspace_id": self.workspace_id,
                    "report_type": "comprehensive",
                    "include_ai_insights": True,
                    "include_predictions": True
                },
                name="/reports/generate"
            )
    
    @task(3)
    def search_customers(self):
        """Search through customer database"""
        if self.workspace_id:
            self.client.get(
                f"{API_BASE_URL}/cdp/customers/search",
                params={
                    "workspace_id": self.workspace_id,
                    "query": random.choice(["john", "smith", "test@example.com"]),
                    "limit": 100
                },
                name="/cdp/customers/search"
            )


class AudioAdvertisingUser(AuthenticatedUser, HttpUser):
    """Simulates audio advertising platform usage"""
    
    wait_time = between(3, 8)
    
    @task(2)
    def create_audio_campaign(self):
        """Create audio advertising campaign"""
        if self.workspace_id:
            response = self.client.post(
                f"{API_BASE_URL}/audio/campaigns",
                json={
                    "workspace_id": self.workspace_id,
                    "name": f"Audio Campaign {random.randint(1000, 9999)}",
                    "platforms": ["spotify", "podcast"],
                    "budget": random.randint(1000, 10000),
                    "targeting": {
                        "genres": ["pop", "rock"],
                        "demographics": {"age_range": "25-34"}
                    }
                },
                name="/audio/campaigns [CREATE]"
            )
    
    @task(3)
    def generate_voice_over(self):
        """Generate AI voice over"""
        if self.workspace_id:
            self.client.post(
                f"{API_BASE_URL}/audio/voice/generate",
                json={
                    "script": "Discover the future of marketing with HODOS",
                    "voice_style": random.choice(["conversational", "professional", "energetic"]),
                    "language": "en-US",
                    "provider": "elevenlabs"
                },
                name="/audio/voice/generate"
            )


class WebSocketUser(HttpUser):
    """Simulates WebSocket connections for real-time features"""
    
    wait_time = between(5, 15)
    
    def on_start(self):
        """Establish WebSocket connection"""
        # Note: Locust doesn't natively support WebSocket
        # This simulates HTTP polling as alternative
        pass
    
    @task
    def poll_notifications(self):
        """Poll for real-time notifications"""
        self.client.get(
            f"{API_BASE_URL}/notifications/poll",
            name="/notifications/poll"
        )


# Event handlers for test metrics
@events.init.add_listener
def on_locust_init(environment, **kwargs):
    """Initialize test environment"""
    if isinstance(environment.runner, MasterRunner):
        print("Running in distributed mode with master runner")
    else:
        print("Running in standalone mode")


@events.request.add_listener
def on_request(request_type, name, response_time, response_length, response, **kwargs):
    """Log slow requests for analysis"""
    if response_time > 1000:  # Log requests taking more than 1 second
        print(f"Slow request detected: {name} took {response_time}ms")


# Custom scenarios for different load patterns
class SpikeTestUser(MarketingAPIUser):
    """Simulates sudden traffic spikes"""
    wait_time = between(0.1, 0.5)  # Much faster requests


class SteadyLoadUser(MarketingAPIUser):
    """Simulates steady, predictable load"""
    wait_time = between(5, 10)  # Consistent spacing


# Monitoring and metrics collection
class MetricsCollector:
    """Collects custom metrics during load tests"""
    
    def __init__(self):
        self.custom_metrics = {
            "ai_generation_times": [],
            "campaign_creation_times": [],
            "analytics_query_times": []
        }
    
    def record_metric(self, metric_type, value):
        """Record a custom metric"""
        if metric_type in self.custom_metrics:
            self.custom_metrics[metric_type].append(value)
    
    def get_summary(self):
        """Get summary of custom metrics"""
        summary = {}
        for metric, values in self.custom_metrics.items():
            if values:
                summary[metric] = {
                    "count": len(values),
                    "avg": sum(values) / len(values),
                    "min": min(values),
                    "max": max(values),
                    "p95": sorted(values)[int(len(values) * 0.95)]
                }
        return summary


# Global metrics collector
metrics_collector = MetricsCollector()