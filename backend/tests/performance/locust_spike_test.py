"""
Spike Testing for HODOS Marketing API
Tests system behavior under sudden traffic spikes and load variations
"""

import json
import random
import time
from datetime import datetime, timedelta
from typing import Dict, List

from locust import HttpUser, TaskSet, between, events, task
from locust.env import Environment
from locust.exception import RescheduleTask


class SpikeTestBehavior(TaskSet):
    """Base behavior for spike testing scenarios"""
    
    def on_start(self):
        """Initialize spike test session"""
        self.token = None
        self.test_data = {}
        self.login()
    
    def login(self):
        """Quick authentication for spike tests"""
        with self.client.post(
            "/api/v1/auth/login",
            json={
                "email": f"spike_user_{random.randint(1, 10000)}@test.com",
                "password": "spikeuserpass"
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


class LoginSpikeBehavior(SpikeTestBehavior):
    """Test authentication system under spike load"""
    
    @task(100)
    def rapid_login_attempts(self):
        """Simulate rapid login attempts during traffic spikes"""
        # Mix of valid and invalid credentials to test auth resilience
        if random.random() < 0.8:  # 80% valid logins
            email = f"valid_user_{random.randint(1, 1000)}@test.com"
            password = "validpass123"
        else:  # 20% invalid logins
            email = f"invalid_{random.randint(1, 1000)}@test.com"
            password = "wrongpass"
        
        with self.client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
            catch_response=True,
            name="auth/login-spike"
        ) as response:
            if response.status_code in [200, 401]:  # Both are acceptable
                response.success()
            else:
                response.failure(f"Unexpected status: {response.status_code}")
    
    @task(30)
    def password_reset_spike(self):
        """Test password reset under load"""
        self.client.post(
            "/api/v1/auth/forgot-password",
            json={"email": f"user_{random.randint(1, 10000)}@test.com"},
            name="auth/password-reset-spike"
        )
    
    @task(20)
    def token_refresh_spike(self):
        """Test token refresh under spike conditions"""
        if self.token:
            self.client.post(
                "/api/v1/auth/refresh",
                headers=self.get_headers(),
                name="auth/refresh-spike"
            )


class CampaignCreationSpike(SpikeTestBehavior):
    """Test campaign creation system under sudden load"""
    
    @task(80)
    def rapid_campaign_creation(self):
        """Create campaigns rapidly during spike"""
        campaign_templates = [
            {
                "name": f"Spike Campaign {datetime.now().microsecond}",
                "type": "email",
                "quick_setup": True,
                "budget": random.randint(100, 1000)
            },
            {
                "name": f"Social Spike {datetime.now().microsecond}",
                "type": "social",
                "platforms": ["facebook"],
                "budget": random.randint(50, 500)
            },
            {
                "name": f"Multi Spike {datetime.now().microsecond}",
                "type": "multi-channel",
                "platforms": ["email", "social"],
                "budget": random.randint(200, 2000)
            }
        ]
        
        with self.client.post(
            "/api/v1/campaigns",
            json=random.choice(campaign_templates),
            headers=self.get_headers(),
            catch_response=True,
            name="campaigns/create-spike"
        ) as response:
            if response.status_code == 201:
                campaign = response.json()
                self.test_data["last_campaign"] = campaign["id"]
                response.success()
            else:
                response.failure(f"Campaign creation failed: {response.status_code}")
    
    @task(40)
    def bulk_campaign_operations(self):
        """Perform bulk operations during spike"""
        bulk_data = {
            "campaigns": []
        }
        
        for i in range(random.randint(3, 8)):
            bulk_data["campaigns"].append({
                "name": f"Bulk Spike {i}-{datetime.now().microsecond}",
                "type": random.choice(["email", "social"]),
                "budget": random.randint(100, 500)
            })
        
        with self.client.post(
            "/api/v1/campaigns/bulk",
            json=bulk_data,
            headers=self.get_headers(),
            catch_response=True,
            timeout=30,
            name="campaigns/bulk-spike"
        ) as response:
            if response.status_code in [201, 207]:  # 207 for partial success
                response.success()
            else:
                response.failure(f"Bulk creation failed: {response.status_code}")
    
    @task(30)
    def campaign_status_updates(self):
        """Rapid campaign status changes"""
        if "last_campaign" in self.test_data:
            campaign_id = self.test_data["last_campaign"]
            new_status = random.choice(["paused", "active", "stopped"])
            
            self.client.patch(
                f"/api/v1/campaigns/{campaign_id}/status",
                json={"status": new_status},
                headers=self.get_headers(),
                name="campaigns/status-spike"
            )


class AnalyticsQuerySpike(SpikeTestBehavior):
    """Test analytics system under query spike load"""
    
    @task(60)
    def dashboard_refresh_storm(self):
        """Simulate many users refreshing dashboards simultaneously"""
        dashboard_types = [
            {"endpoint": "/api/v1/analytics/dashboard", "params": {"period": "today"}},
            {"endpoint": "/api/v1/analytics/dashboard", "params": {"period": "yesterday"}},
            {"endpoint": "/api/v1/analytics/overview", "params": {"quick": True}},
            {"endpoint": "/api/v1/analytics/summary", "params": {"metrics": "key"}}
        ]
        
        config = random.choice(dashboard_types)
        
        with self.client.get(
            config["endpoint"],
            params=config["params"],
            headers=self.get_headers(),
            catch_response=True,
            timeout=15,
            name="analytics/dashboard-spike"
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Dashboard query failed: {response.status_code}")
    
    @task(40)
    def real_time_data_requests(self):
        """Flood real-time analytics endpoints"""
        real_time_endpoints = [
            "/api/v1/analytics/realtime/active-users",
            "/api/v1/analytics/realtime/conversions",  
            "/api/v1/analytics/realtime/revenue",
            "/api/v1/analytics/realtime/traffic-sources"
        ]
        
        endpoint = random.choice(real_time_endpoints)
        
        with self.client.get(
            endpoint,
            headers=self.get_headers(),
            catch_response=True,
            timeout=10,
            name="analytics/realtime-spike"
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Real-time query failed: {response.status_code}")
    
    @task(50)
    def report_generation_burst(self):
        """Burst of report generation requests"""
        quick_reports = [
            {
                "name": f"Quick Report {datetime.now().microsecond}",
                "type": "summary",
                "date_range": "last_7_days",
                "format": "json",
                "priority": "high"
            },
            {
                "name": f"Performance Report {datetime.now().microsecond}",
                "type": "performance",
                "date_range": "last_30_days",
                "format": "csv",
                "quick_metrics": True
            }
        ]
        
        with self.client.post(
            "/api/v1/analytics/reports/generate",
            json=random.choice(quick_reports),
            headers=self.get_headers(),
            catch_response=True,
            timeout=20,
            name="analytics/reports-spike"
        ) as response:
            if response.status_code == 202:  # Accepted
                response.success()
            else:
                response.failure(f"Report generation failed: {response.status_code}")


class AIContentSpike(SpikeTestBehavior):
    """Test AI content generation under spike load"""
    
    @task(70)
    def ai_generation_burst(self):
        """Burst AI content generation requests"""
        quick_requests = [
            {
                "type": "social_post",
                "prompt": "Quick social media post about our product",
                "length": "short",
                "priority": "high"
            },
            {
                "type": "email_subject",
                "prompt": "Email subject line for newsletter",
                "length": "short",
                "variants": 3
            },
            {
                "type": "ad_copy",
                "prompt": "Short ad copy for facebook ads",
                "length": "short",
                "platform": "facebook"
            }
        ]
        
        with self.client.post(
            "/api/v1/ai-content/generate",
            json=random.choice(quick_requests),
            headers=self.get_headers(),
            catch_response=True,
            timeout=30,
            name="ai-content/generate-spike"
        ) as response:
            if response.status_code == 200:
                response.success()
            elif response.status_code == 429:  # Rate limited
                response.success()  # Expected during spike
            else:
                response.failure(f"AI generation failed: {response.status_code}")
    
    @task(30)
    def ai_optimization_requests(self):
        """Burst of content optimization requests"""
        self.client.post(
            "/api/v1/ai-content/quick-optimize",
            json={
                "content": "Sample content to optimize quickly",
                "optimization": random.choice(["seo", "engagement", "conversion"])
            },
            headers=self.get_headers(),
            timeout=20,
            name="ai-content/optimize-spike"
        )


class DatabaseIntensiveSpike(SpikeTestBehavior):
    """Test database-intensive operations under spike"""
    
    @task(50)
    def search_operations_spike(self):
        """Heavy search operations during spike"""
        search_queries = [
            {"q": "marketing", "type": "campaigns"},
            {"q": "email", "type": "templates"},
            {"q": "analytics", "type": "reports"},
            {"q": "social", "type": "content"}
        ]
        
        with self.client.get(
            "/api/v1/search",
            params=random.choice(search_queries),
            headers=self.get_headers(),
            catch_response=True,
            timeout=15,
            name="search/spike"
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Search failed: {response.status_code}")
    
    @task(40)
    def data_aggregation_spike(self):
        """Heavy data aggregation during spike"""
        aggregation_types = [
            {"metric": "conversions", "group_by": "campaign"},
            {"metric": "revenue", "group_by": "platform"},
            {"metric": "users", "group_by": "date"},
            {"metric": "engagement", "group_by": "content_type"}
        ]
        
        self.client.post(
            "/api/v1/analytics/aggregate",
            json=random.choice(aggregation_types),
            headers=self.get_headers(),
            timeout=20,
            name="analytics/aggregate-spike"
        )
    
    @task(60)
    def list_operations_spike(self):
        """Heavy listing operations during spike"""
        list_endpoints = [
            {"url": "/api/v1/campaigns", "params": {"limit": 50, "sort": "created_at"}},
            {"url": "/api/v1/analytics/reports", "params": {"limit": 20, "status": "completed"}},
            {"url": "/api/v1/content/library", "params": {"limit": 30, "type": "all"}},
            {"url": "/api/v1/integrations", "params": {"limit": 10, "active": True}}
        ]
        
        config = random.choice(list_endpoints)
        
        with self.client.get(
            config["url"],
            params=config["params"],
            headers=self.get_headers(),
            catch_response=True,
            timeout=10,
            name="list/spike"
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"List operation failed: {response.status_code}")


# User classes with different spike patterns
class SuddenSpikeUser(HttpUser):
    """Simulates sudden traffic spikes - very aggressive"""
    tasks = [LoginSpikeBehavior]
    wait_time = between(0.1, 0.5)
    weight = 30


class CampaignSpikeUser(HttpUser):
    """Simulates campaign creation spikes"""
    tasks = [CampaignCreationSpike]
    wait_time = between(0.2, 1)
    weight = 25


class AnalyticsSpikeUser(HttpUser):
    """Simulates analytics query spikes"""
    tasks = [AnalyticsQuerySpike]
    wait_time = between(0.1, 0.8)
    weight = 20


class AISpikeUser(HttpUser):
    """Simulates AI service spikes"""
    tasks = [AIContentSpike]
    wait_time = between(0.3, 1.5)
    weight = 15


class DatabaseSpikeUser(HttpUser):
    """Simulates database-intensive spikes"""
    tasks = [DatabaseIntensiveSpike]
    wait_time = between(0.2, 1)
    weight = 10


# Spike test monitoring and custom events
spike_metrics = {
    "response_times": [],
    "error_rates": [],
    "concurrent_users": [],
    "timestamp": []
}


@events.request.add_listener
def record_spike_metrics(request_type, name, response_time, response_length, exception, **kwargs):
    """Record detailed metrics during spike test"""
    current_time = time.time()
    spike_metrics["response_times"].append(response_time)
    spike_metrics["timestamp"].append(current_time)
    
    if exception:
        spike_metrics["error_rates"].append(1)
    else:
        spike_metrics["error_rates"].append(0)


@events.user_add.add_listener
def on_user_spawn(user_instance, **kwargs):
    """Track user spawn events"""
    current_time = time.time()
    user_count = len(user_instance.environment.runner.user_greenlets)
    spike_metrics["concurrent_users"].append(user_count)
    spike_metrics["timestamp"].append(current_time)


@events.test_stop.add_listener
def generate_spike_report(environment, **kwargs):
    """Generate comprehensive spike test report"""
    stats = environment.stats
    
    print("\n=== SPIKE TEST RESULTS ===")
    print(f"Peak Concurrent Users: {max(spike_metrics['concurrent_users']) if spike_metrics['concurrent_users'] else 0}")
    
    # Calculate metrics during peak load
    if spike_metrics["response_times"]:
        peak_response_times = sorted(spike_metrics["response_times"])
        percentiles = [50, 90, 95, 99]
        
        print("\nResponse Time Percentiles During Spike:")
        for p in percentiles:
            idx = int((p / 100.0) * len(peak_response_times))
            if idx < len(peak_response_times):
                print(f"  {p}th percentile: {peak_response_times[idx]:.2f}ms")
    
    # Error rate analysis
    if spike_metrics["error_rates"]:
        error_rate = (sum(spike_metrics["error_rates"]) / len(spike_metrics["error_rates"])) * 100
        print(f"\nOverall Error Rate During Spike: {error_rate:.2f}%")
    
    # Identify bottleneck endpoints
    print("\nSlowest Endpoints During Spike:")
    endpoint_times = {}
    
    for endpoint, entry in stats.entries.items():
        if entry.num_requests > 0:
            endpoint_times[endpoint] = entry.get_response_time_percentile(0.95)
    
    sorted_endpoints = sorted(endpoint_times.items(), key=lambda x: x[1], reverse=True)[:10]
    for endpoint, time_95p in sorted_endpoints:
        print(f"  {endpoint}: {time_95p:.2f}ms (95th percentile)")
    
    # System stability indicators
    total_requests = stats.num_requests
    total_failures = stats.num_failures
    if total_requests > 0:
        failure_rate = (total_failures / total_requests) * 100
        print(f"\nSystem Stability:")
        print(f"  Total Requests: {total_requests}")
        print(f"  Total Failures: {total_failures}")
        print(f"  Failure Rate: {failure_rate:.2f}%")
        
        if failure_rate < 1:
            print("  🟢 System handled spike well")
        elif failure_rate < 5:
            print("  🟡 System showed some strain")
        else:
            print("  🔴 System struggled under spike load")
    
    # Save detailed spike report
    spike_report = {
        "timestamp": datetime.now().isoformat(),
        "peak_users": max(spike_metrics['concurrent_users']) if spike_metrics['concurrent_users'] else 0,
        "total_requests": total_requests,
        "total_failures": total_failures,
        "failure_rate": (total_failures / total_requests * 100) if total_requests > 0 else 0,
        "endpoint_performance": dict(sorted_endpoints),
        "test_duration": stats.last_request_timestamp - stats.start_time if stats.last_request_timestamp else 0
    }
    
    with open(f"spike_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json", "w") as f:
        json.dump(spike_report, f, indent=2)
    
    print(f"\nDetailed spike test report saved to: spike_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")