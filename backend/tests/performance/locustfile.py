"""
Main Locust load testing file for HODOS Marketing API
Simulates realistic user behavior across different user types
"""

import json
import random
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from locust import HttpUser, TaskSet, between, events, task
from locust.exception import RescheduleTask, RescheduleTaskImmediately


# Custom metrics
response_times: Dict[str, List[float]] = {}
error_counts: Dict[str, int] = {}


@events.request.add_listener
def record_response_time(request_type, name, response_time, response_length, **kwargs):
    """Record custom response time metrics"""
    if name not in response_times:
        response_times[name] = []
    response_times[name].append(response_time)


@events.request_failure.add_listener
def record_failure(request_type, name, response_time, response_length, exception, **kwargs):
    """Record failure metrics"""
    if name not in error_counts:
        error_counts[name] = 0
    error_counts[name] += 1


class BaseUserBehavior(TaskSet):
    """Base behavior for all user types"""
    
    def on_start(self):
        """Initialize user session"""
        self.token = None
        self.user_id = None
        self.campaigns = []
        self.analytics_data = {}
        
    def login(self, email: str, password: str) -> bool:
        """Authenticate user and store token"""
        with self.client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
            catch_response=True
        ) as response:
            if response.status_code == 200:
                data = response.json()
                self.token = data.get("access_token")
                self.user_id = data.get("user_id")
                response.success()
                return True
            else:
                response.failure(f"Login failed: {response.status_code}")
                return False
    
    def get_headers(self) -> Dict[str, str]:
        """Get authorization headers"""
        if self.token:
            return {"Authorization": f"Bearer {self.token}"}
        return {}
    
    @task(5)
    def view_dashboard(self):
        """View main dashboard"""
        with self.client.get(
            "/api/v1/analytics/dashboard",
            headers=self.get_headers(),
            catch_response=True
        ) as response:
            if response.status_code == 200:
                self.analytics_data = response.json()
                response.success()
            else:
                response.failure(f"Dashboard failed: {response.status_code}")
    
    @task(3)
    def check_notifications(self):
        """Check user notifications"""
        self.client.get(
            "/api/v1/messaging/notifications",
            headers=self.get_headers(),
            name="/messaging/notifications"
        )
    
    @task(2)
    def view_profile(self):
        """View business profile"""
        self.client.get(
            "/api/v1/business-profile/me",
            headers=self.get_headers(),
            name="/business-profile/me"
        )


class FreeUserBehavior(BaseUserBehavior):
    """Behavior for free tier users - limited features"""
    
    def on_start(self):
        super().on_start()
        # Free users have pre-created test accounts
        email = f"free_user_{random.randint(1, 1000)}@test.com"
        self.login(email, "testpass123")
    
    @task(10)
    def browse_templates(self):
        """Browse available templates"""
        self.client.get(
            "/api/v1/marketplace/templates",
            headers=self.get_headers(),
            name="/marketplace/templates"
        )
    
    @task(8)
    def view_pricing(self):
        """Check pricing plans"""
        self.client.get(
            "/api/v1/billing/plans",
            name="/billing/plans"
        )
    
    @task(3)
    def limited_campaign_create(self):
        """Try to create campaign (limited for free users)"""
        with self.client.post(
            "/api/v1/campaigns",
            json={
                "name": f"Free Campaign {datetime.now().isoformat()}",
                "type": "email",
                "budget": 0,
                "target_audience": {"age": "25-34", "interests": ["marketing"]}
            },
            headers=self.get_headers(),
            catch_response=True
        ) as response:
            if response.status_code == 403:
                # Expected for free users hitting limits
                response.success()
            elif response.status_code == 201:
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")


class ProUserBehavior(BaseUserBehavior):
    """Behavior for pro tier users - full features"""
    
    def on_start(self):
        super().on_start()
        email = f"pro_user_{random.randint(1, 500)}@test.com"
        self.login(email, "propass123")
    
    @task(15)
    def create_campaign(self):
        """Create a full campaign"""
        campaign_types = ["email", "social", "sms", "multi-channel"]
        platforms = ["facebook", "instagram", "google", "tiktok", "linkedin"]
        
        campaign_data = {
            "name": f"Campaign {datetime.now().isoformat()}",
            "type": random.choice(campaign_types),
            "platforms": random.sample(platforms, k=random.randint(1, 3)),
            "budget": random.randint(100, 5000),
            "start_date": datetime.now().isoformat(),
            "end_date": (datetime.now() + timedelta(days=30)).isoformat(),
            "target_audience": {
                "age": random.choice(["18-24", "25-34", "35-44", "45-54"]),
                "interests": random.sample(
                    ["technology", "fashion", "sports", "travel", "food"],
                    k=random.randint(1, 3)
                ),
                "location": random.choice(["US", "UK", "CA", "AU"])
            }
        }
        
        with self.client.post(
            "/api/v1/campaigns",
            json=campaign_data,
            headers=self.get_headers(),
            catch_response=True
        ) as response:
            if response.status_code == 201:
                campaign = response.json()
                self.campaigns.append(campaign["id"])
                response.success()
            else:
                response.failure(f"Campaign creation failed: {response.status_code}")
    
    @task(10)
    def generate_ai_content(self):
        """Generate content using AI"""
        content_types = ["email", "social_post", "blog", "ad_copy"]
        
        with self.client.post(
            "/api/v1/ai-content/generate",
            json={
                "type": random.choice(content_types),
                "prompt": f"Create marketing content for {random.choice(['product launch', 'sale', 'brand awareness'])}",
                "tone": random.choice(["professional", "casual", "friendly", "urgent"]),
                "length": random.choice(["short", "medium", "long"])
            },
            headers=self.get_headers(),
            catch_response=True,
            timeout=30
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"AI generation failed: {response.status_code}")
    
    @task(8)
    def view_campaign_analytics(self):
        """View analytics for existing campaigns"""
        if self.campaigns:
            campaign_id = random.choice(self.campaigns)
            self.client.get(
                f"/api/v1/analytics/campaigns/{campaign_id}",
                headers=self.get_headers(),
                name="/analytics/campaigns/[id]"
            )
    
    @task(12)
    def email_campaign_workflow(self):
        """Complete email campaign workflow"""
        # Create email campaign
        with self.client.post(
            "/api/v1/email-marketing/campaigns",
            json={
                "name": f"Email Campaign {datetime.now().isoformat()}",
                "subject": "Special Offer Just for You!",
                "from_name": "HODOS Marketing",
                "from_email": "noreply@hodos.com",
                "segments": ["active_users", "high_value"]
            },
            headers=self.get_headers(),
            catch_response=True
        ) as response:
            if response.status_code == 201:
                campaign = response.json()
                campaign_id = campaign["id"]
                response.success()
                
                # Add email content
                self.client.post(
                    f"/api/v1/email-marketing/campaigns/{campaign_id}/content",
                    json={
                        "html": "<h1>Special Offer</h1><p>Limited time only!</p>",
                        "text": "Special Offer - Limited time only!"
                    },
                    headers=self.get_headers(),
                    name="/email-marketing/campaigns/[id]/content"
                )
                
                # Schedule campaign
                self.client.post(
                    f"/api/v1/email-marketing/campaigns/{campaign_id}/schedule",
                    json={
                        "send_at": (datetime.now() + timedelta(hours=1)).isoformat()
                    },
                    headers=self.get_headers(),
                    name="/email-marketing/campaigns/[id]/schedule"
                )
            else:
                response.failure(f"Email campaign failed: {response.status_code}")
    
    @task(6)
    def social_media_post(self):
        """Create and schedule social media posts"""
        platforms = ["facebook", "instagram", "twitter", "linkedin"]
        
        with self.client.post(
            "/api/v1/platforms/schedule-post",
            json={
                "platforms": random.sample(platforms, k=random.randint(1, 2)),
                "content": {
                    "text": f"Check out our latest offer! #{random.choice(['marketing', 'business', 'growth'])}",
                    "media_urls": [f"https://example.com/image{random.randint(1, 10)}.jpg"]
                },
                "schedule_time": (datetime.now() + timedelta(hours=random.randint(1, 24))).isoformat()
            },
            headers=self.get_headers(),
            catch_response=True
        ) as response:
            if response.status_code == 201:
                response.success()
            else:
                response.failure(f"Social post failed: {response.status_code}")
    
    @task(4)
    def ab_testing(self):
        """Run A/B tests"""
        self.client.post(
            "/api/v1/optimization/ab-test",
            json={
                "name": f"AB Test {datetime.now().isoformat()}",
                "type": "email_subject",
                "variants": [
                    {"name": "A", "content": "Limited Time Offer!"},
                    {"name": "B", "content": "Special Deal Inside"}
                ],
                "traffic_split": [50, 50],
                "success_metric": "open_rate"
            },
            headers=self.get_headers()
        )
    
    @task(3)
    def competitor_analysis(self):
        """Check competitor analysis"""
        competitors = ["competitor1.com", "competitor2.com", "competitor3.com"]
        self.client.post(
            "/api/v1/competitor-analysis/analyze",
            json={
                "domain": random.choice(competitors),
                "analysis_type": random.choice(["seo", "social", "content", "full"])
            },
            headers=self.get_headers()
        )


class EnterpriseUserBehavior(ProUserBehavior):
    """Behavior for enterprise users - heavy API usage"""
    
    def on_start(self):
        super().on_start()
        email = f"enterprise_user_{random.randint(1, 100)}@test.com"
        self.login(email, "enterprise123")
        self.team_members = []
    
    @task(20)
    def bulk_operations(self):
        """Perform bulk operations"""
        # Bulk campaign creation
        campaigns = []
        for i in range(random.randint(5, 10)):
            campaigns.append({
                "name": f"Bulk Campaign {i} - {datetime.now().isoformat()}",
                "type": "multi-channel",
                "budget": random.randint(1000, 10000),
                "platforms": ["facebook", "google", "email"],
                "auto_optimize": True
            })
        
        with self.client.post(
            "/api/v1/campaigns/bulk",
            json={"campaigns": campaigns},
            headers=self.get_headers(),
            catch_response=True,
            timeout=60
        ) as response:
            if response.status_code == 201:
                response.success()
            else:
                response.failure(f"Bulk creation failed: {response.status_code}")
    
    @task(15)
    def advanced_analytics(self):
        """Query advanced analytics"""
        # Custom report generation
        self.client.post(
            "/api/v1/analytics/custom-report",
            json={
                "metrics": ["conversions", "roi", "engagement", "reach"],
                "dimensions": ["platform", "campaign", "date"],
                "date_range": {
                    "start": (datetime.now() - timedelta(days=30)).isoformat(),
                    "end": datetime.now().isoformat()
                },
                "filters": {
                    "min_spend": 100,
                    "platforms": ["facebook", "google"]
                },
                "format": "json"
            },
            headers=self.get_headers(),
            timeout=30
        )
    
    @task(10)
    def team_management(self):
        """Manage team members"""
        # Add team member
        with self.client.post(
            "/api/v1/team/members",
            json={
                "email": f"team_member_{random.randint(1000, 9999)}@company.com",
                "role": random.choice(["analyst", "manager", "editor"]),
                "permissions": ["campaigns.read", "analytics.read", "content.write"]
            },
            headers=self.get_headers(),
            catch_response=True
        ) as response:
            if response.status_code == 201:
                member = response.json()
                self.team_members.append(member["id"])
                response.success()
            else:
                response.failure(f"Team member creation failed: {response.status_code}")
    
    @task(8)
    def api_integration_test(self):
        """Test API integrations"""
        # Test webhook
        self.client.post(
            "/api/v1/integrations/webhooks",
            json={
                "url": "https://example.com/webhook",
                "events": ["campaign.created", "campaign.completed", "conversion.tracked"],
                "active": True
            },
            headers=self.get_headers()
        )
        
        # Test API key generation
        self.client.post(
            "/api/v1/integrations/api-keys",
            json={
                "name": f"Integration Key {datetime.now().isoformat()}",
                "scopes": ["campaigns", "analytics", "content"]
            },
            headers=self.get_headers()
        )
    
    @task(12)
    def real_time_monitoring(self):
        """Monitor real-time data"""
        # Connect to WebSocket for real-time updates
        # Note: Locust doesn't natively support WebSocket, this simulates polling
        for _ in range(5):
            self.client.get(
                "/api/v1/realtime-analytics/campaigns/current",
                headers=self.get_headers(),
                name="/realtime-analytics/current"
            )
            time.sleep(2)  # Simulate real-time monitoring
    
    @task(5)
    def data_export(self):
        """Export large datasets"""
        export_types = ["campaigns", "analytics", "customers", "conversions"]
        
        with self.client.post(
            "/api/v1/export/request",
            json={
                "type": random.choice(export_types),
                "format": random.choice(["csv", "json", "excel"]),
                "date_range": {
                    "start": (datetime.now() - timedelta(days=90)).isoformat(),
                    "end": datetime.now().isoformat()
                }
            },
            headers=self.get_headers(),
            catch_response=True,
            timeout=60
        ) as response:
            if response.status_code == 202:  # Accepted for processing
                response.success()
            else:
                response.failure(f"Export request failed: {response.status_code}")


class FreeUser(HttpUser):
    """Free tier user simulation"""
    tasks = [FreeUserBehavior]
    wait_time = between(3, 8)  # Slower interaction rate
    weight = 60  # 60% of users are free tier


class ProUser(HttpUser):
    """Pro tier user simulation"""
    tasks = [ProUserBehavior]
    wait_time = between(1, 5)  # Moderate interaction rate
    weight = 30  # 30% of users are pro tier


class EnterpriseUser(HttpUser):
    """Enterprise user simulation"""
    tasks = [EnterpriseUserBehavior]
    wait_time = between(0.5, 3)  # Fast interaction rate
    weight = 10  # 10% of users are enterprise


# Performance monitoring tasks
@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Generate performance report on test completion"""
    print("\n=== Performance Summary ===")
    print("\nTop 10 Slowest Endpoints:")
    
    avg_response_times = {}
    for endpoint, times in response_times.items():
        if times:
            avg_response_times[endpoint] = sum(times) / len(times)
    
    sorted_endpoints = sorted(avg_response_times.items(), key=lambda x: x[1], reverse=True)[:10]
    for endpoint, avg_time in sorted_endpoints:
        print(f"{endpoint}: {avg_time:.2f}ms average")
    
    print("\nError Summary:")
    for endpoint, count in error_counts.items():
        print(f"{endpoint}: {count} errors")
    
    # Save detailed report
    report = {
        "timestamp": datetime.now().isoformat(),
        "duration": environment.stats.last_request_timestamp - environment.stats.start_time,
        "total_requests": environment.stats.num_requests,
        "total_failures": environment.stats.num_failures,
        "average_response_times": avg_response_times,
        "error_counts": error_counts
    }
    
    with open("performance_report.json", "w") as f:
        json.dump(report, f, indent=2)