"""
Analytics Heavy Load Testing for HODOS Marketing
Tests analytics, reporting, and real-time data endpoints under heavy load
"""

import json
import random
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from locust import HttpUser, TaskSet, between, events, task
from locust.exception import RescheduleTask


class AnalyticsLoadBehavior(TaskSet):
    """Heavy analytics load testing behaviors"""
    
    def on_start(self):
        """Initialize analytics testing session"""
        self.token = None
        self.user_campaigns = []
        self.dashboard_widgets = []
        self.report_ids = []
        self.login()
        self.setup_test_data()
    
    def login(self):
        """Authenticate for analytics testing"""
        with self.client.post(
            "/api/v1/auth/login",
            json={
                "email": f"analytics_user_{random.randint(1, 50)}@test.com",
                "password": "analytics123"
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
    
    def setup_test_data(self):
        """Setup initial test data for consistent analytics queries"""
        # Get existing campaigns for testing
        response = self.client.get(
            "/api/v1/campaigns?limit=20",
            headers=self.get_headers()
        )
        if response.status_code == 200:
            campaigns = response.json().get("campaigns", [])
            self.user_campaigns = [c["id"] for c in campaigns[:10]]
    
    @task(40)
    def dashboard_overview(self):
        """Load main dashboard with key metrics"""
        date_ranges = [
            {"period": "today"},
            {"period": "yesterday"},
            {"period": "last_7_days"},
            {"period": "last_30_days"},
            {"period": "last_90_days"},
            {
                "start_date": (datetime.now() - timedelta(days=7)).isoformat(),
                "end_date": datetime.now().isoformat()
            }
        ]
        
        with self.client.get(
            "/api/v1/analytics/dashboard",
            params=random.choice(date_ranges),
            headers=self.get_headers(),
            catch_response=True
        ) as response:
            if response.status_code == 200:
                dashboard_data = response.json()
                self.dashboard_widgets = list(dashboard_data.keys())
                response.success()
            else:
                response.failure(f"Dashboard load failed: {response.status_code}")
    
    @task(35)
    def campaign_performance_metrics(self):
        """Query detailed campaign performance"""
        if self.user_campaigns:
            campaign_id = random.choice(self.user_campaigns)
            
            metrics = random.sample([
                "impressions", "clicks", "conversions", "revenue", 
                "ctr", "cpc", "cpa", "roas", "reach", "frequency"
            ], k=random.randint(3, 6))
            
            dimensions = random.sample([
                "date", "platform", "device", "age_group", 
                "gender", "location", "audience_segment"
            ], k=random.randint(1, 3))
            
            query_params = {
                "campaign_id": campaign_id,
                "metrics": metrics,
                "dimensions": dimensions,
                "date_range": random.choice([
                    "last_7_days", "last_30_days", "last_90_days"
                ]),
                "granularity": random.choice(["hour", "day", "week"])
            }
            
            with self.client.get(
                "/api/v1/analytics/campaigns/performance",
                params=query_params,
                headers=self.get_headers(),
                catch_response=True,
                timeout=30
            ) as response:
                if response.status_code == 200:
                    response.success()
                else:
                    response.failure(f"Campaign analytics failed: {response.status_code}")
    
    @task(25)
    def real_time_analytics(self):
        """Query real-time analytics data"""
        real_time_endpoints = [
            {
                "url": "/api/v1/analytics/realtime/active-users",
                "params": {"granularity": "minute"}
            },
            {
                "url": "/api/v1/analytics/realtime/conversions",
                "params": {"window": "last_hour"}
            },
            {
                "url": "/api/v1/analytics/realtime/revenue",
                "params": {"currency": "USD", "interval": "5min"}
            },
            {
                "url": "/api/v1/analytics/realtime/traffic-sources",
                "params": {"top_n": 10}
            },
            {
                "url": "/api/v1/analytics/realtime/campaign-performance",
                "params": {"active_only": True}
            }
        ]
        
        endpoint_config = random.choice(real_time_endpoints)
        
        with self.client.get(
            endpoint_config["url"],
            params=endpoint_config["params"],
            headers=self.get_headers(),
            catch_response=True
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Real-time analytics failed: {response.status_code}")
    
    @task(20)
    def custom_report_generation(self):
        """Generate custom analytics reports"""
        report_configs = [
            {
                "name": f"Weekly Performance Report {datetime.now().strftime('%Y-%m-%d')}",
                "type": "performance",
                "metrics": ["impressions", "clicks", "conversions", "revenue"],
                "dimensions": ["campaign", "platform", "date"],
                "filters": {
                    "campaign_status": "active",
                    "min_impressions": 1000
                },
                "date_range": {
                    "start": (datetime.now() - timedelta(days=7)).isoformat(),
                    "end": datetime.now().isoformat()
                },
                "format": "json"
            },
            {
                "name": f"Audience Analysis {datetime.now().strftime('%Y-%m-%d')}",
                "type": "audience",
                "metrics": ["users", "sessions", "bounce_rate", "avg_session_duration"],
                "dimensions": ["age_group", "gender", "location", "device"],
                "date_range": {
                    "start": (datetime.now() - timedelta(days=30)).isoformat(),
                    "end": datetime.now().isoformat()
                },
                "format": "csv"
            },
            {
                "name": f"ROI Analysis {datetime.now().strftime('%Y-%m-%d')}",
                "type": "financial",
                "metrics": ["spend", "revenue", "profit", "roas", "roi"],
                "dimensions": ["campaign", "platform", "week"],
                "filters": {
                    "min_spend": 100
                },
                "date_range": {
                    "start": (datetime.now() - timedelta(days=90)).isoformat(),
                    "end": datetime.now().isoformat()
                }
            }
        ]
        
        report_config = random.choice(report_configs)
        
        with self.client.post(
            "/api/v1/analytics/reports/generate",
            json=report_config,
            headers=self.get_headers(),
            catch_response=True,
            timeout=60
        ) as response:
            if response.status_code == 202:  # Accepted for processing
                report_id = response.json().get("report_id")
                if report_id:
                    self.report_ids.append(report_id)
                response.success()
            else:
                response.failure(f"Report generation failed: {response.status_code}")
    
    @task(15)
    def funnel_analysis(self):
        """Analyze conversion funnels"""
        funnel_configs = [
            {
                "name": "Email Campaign Funnel",
                "steps": [
                    {"event": "email_sent", "name": "Email Sent"},
                    {"event": "email_opened", "name": "Email Opened"},
                    {"event": "link_clicked", "name": "Link Clicked"},
                    {"event": "landing_page_view", "name": "Landing Page View"},
                    {"event": "form_submitted", "name": "Form Submitted"},
                    {"event": "purchase", "name": "Purchase"}
                ],
                "date_range": "last_30_days",
                "segment_by": ["traffic_source", "device"]
            },
            {
                "name": "Social Media Funnel",
                "steps": [
                    {"event": "ad_impression", "name": "Ad Seen"},
                    {"event": "ad_click", "name": "Ad Clicked"},
                    {"event": "product_view", "name": "Product Viewed"},
                    {"event": "add_to_cart", "name": "Added to Cart"},
                    {"event": "checkout_start", "name": "Checkout Started"},
                    {"event": "purchase", "name": "Purchase Completed"}
                ],
                "date_range": "last_7_days",
                "platform": random.choice(["facebook", "instagram", "tiktok"])
            },
            {
                "name": "Website Conversion Funnel",
                "steps": [
                    {"event": "page_view", "name": "Page View"},
                    {"event": "signup_button_click", "name": "Signup Clicked"},
                    {"event": "form_start", "name": "Form Started"},
                    {"event": "form_complete", "name": "Form Completed"},
                    {"event": "email_verified", "name": "Email Verified"},
                    {"event": "first_purchase", "name": "First Purchase"}
                ],
                "date_range": "last_14_days"
            }
        ]
        
        with self.client.post(
            "/api/v1/analytics/funnel",
            json=random.choice(funnel_configs),
            headers=self.get_headers(),
            catch_response=True,
            timeout=30
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Funnel analysis failed: {response.status_code}")
    
    @task(18)
    def cohort_analysis(self):
        """Perform cohort analysis for user retention"""
        cohort_configs = [
            {
                "type": "retention",
                "cohort_by": "registration_date",
                "return_event": "login",
                "periods": 12,  # 12 weeks
                "period_type": "week"
            },
            {
                "type": "revenue",
                "cohort_by": "first_purchase_date", 
                "value_event": "purchase_amount",
                "periods": 6,  # 6 months
                "period_type": "month"
            },
            {
                "type": "engagement",
                "cohort_by": "signup_date",
                "return_event": "campaign_created",
                "periods": 30,  # 30 days
                "period_type": "day",
                "segment_by": ["acquisition_channel", "user_tier"]
            }
        ]
        
        self.client.post(
            "/api/v1/analytics/cohort",
            json=random.choice(cohort_configs),
            headers=self.get_headers(),
            timeout=45
        )
    
    @task(12)
    def attribution_analysis(self):
        """Analyze marketing attribution"""
        attribution_models = [
            {
                "model": "first_touch",
                "conversion_window": 30,
                "lookback_window": 90
            },
            {
                "model": "last_touch", 
                "conversion_window": 7,
                "lookback_window": 30
            },
            {
                "model": "linear",
                "conversion_window": 14,
                "lookback_window": 60
            },
            {
                "model": "position_based",
                "conversion_window": 30,
                "lookback_window": 90,
                "first_touch_weight": 0.4,
                "last_touch_weight": 0.4
            },
            {
                "model": "time_decay",
                "conversion_window": 30,
                "lookback_window": 90,
                "decay_days": 7
            }
        ]
        
        attribution_request = random.choice(attribution_models)
        attribution_request.update({
            "date_range": {
                "start": (datetime.now() - timedelta(days=30)).isoformat(),
                "end": datetime.now().isoformat()
            },
            "touchpoints": ["paid_search", "social_media", "email", "direct", "referral"],
            "conversions": ["purchase", "signup", "demo_request"]
        })
        
        with self.client.post(
            "/api/v1/analytics/attribution",
            json=attribution_request,
            headers=self.get_headers(),
            catch_response=True,
            timeout=45
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Attribution analysis failed: {response.status_code}")
    
    @task(10)
    def advanced_segmentation(self):
        """Create and analyze advanced user segments"""
        segmentation_queries = [
            {
                "name": f"High Value Users {datetime.now().strftime('%Y%m%d')}",
                "criteria": [
                    {"field": "total_revenue", "operator": "gte", "value": 1000},
                    {"field": "orders_count", "operator": "gte", "value": 5},
                    {"field": "days_since_last_order", "operator": "lte", "value": 30}
                ],
                "time_window": "last_90_days"
            },
            {
                "name": f"At-Risk Customers {datetime.now().strftime('%Y%m%d')}",
                "criteria": [
                    {"field": "days_since_last_login", "operator": "gte", "value": 14},
                    {"field": "email_engagement", "operator": "lt", "value": 0.1},
                    {"field": "total_campaigns", "operator": "gte", "value": 3}
                ],
                "time_window": "last_60_days"
            },
            {
                "name": f"Power Users {datetime.now().strftime('%Y%m%d')}",
                "criteria": [
                    {"field": "daily_active_days", "operator": "gte", "value": 20},
                    {"field": "features_used", "operator": "gte", "value": 8},
                    {"field": "support_tickets", "operator": "lte", "value": 2}
                ],
                "time_window": "last_30_days"
            }
        ]
        
        segment_config = random.choice(segmentation_queries)
        
        with self.client.post(
            "/api/v1/analytics/segments/create",
            json=segment_config,
            headers=self.get_headers(),
            catch_response=True,
            timeout=30
        ) as response:
            if response.status_code == 201:
                segment_id = response.json().get("segment_id")
                response.success()
                
                # Analyze the segment
                if segment_id:
                    self.client.get(
                        f"/api/v1/analytics/segments/{segment_id}/analysis",
                        headers=self.get_headers(),
                        name="/analytics/segments/[id]/analysis"
                    )
            else:
                response.failure(f"Segment creation failed: {response.status_code}")
    
    @task(8)
    def predictive_analytics(self):
        """Run predictive analytics models"""
        prediction_types = [
            {
                "model": "churn_prediction",
                "prediction_window": 30,  # days
                "features": ["engagement_score", "days_since_last_login", "support_tickets"],
                "segment": "active_users"
            },
            {
                "model": "lifetime_value",
                "prediction_window": 365,  # days
                "features": ["order_frequency", "avg_order_value", "account_age"],
                "segment": "paying_customers"
            },
            {
                "model": "conversion_probability",
                "prediction_window": 7,  # days
                "features": ["email_engagement", "website_activity", "ad_interactions"],
                "segment": "prospects"
            },
            {
                "model": "optimal_send_time",
                "prediction_for": "email_campaigns",
                "features": ["timezone", "past_open_times", "user_activity_pattern"],
                "segment": "email_subscribers"
            }
        ]
        
        with self.client.post(
            "/api/v1/analytics/predict",
            json=random.choice(prediction_types),
            headers=self.get_headers(),
            catch_response=True,
            timeout=60
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Prediction failed: {response.status_code}")
    
    @task(6)
    def report_status_check(self):
        """Check status of generated reports"""
        if self.report_ids:
            report_id = random.choice(self.report_ids)
            
            with self.client.get(
                f"/api/v1/analytics/reports/{report_id}/status",
                headers=self.get_headers(),
                catch_response=True
            ) as response:
                if response.status_code == 200:
                    status = response.json().get("status")
                    response.success()
                    
                    # If report is ready, download it
                    if status == "completed":
                        self.client.get(
                            f"/api/v1/analytics/reports/{report_id}/download",
                            headers=self.get_headers(),
                            name="/analytics/reports/[id]/download"
                        )
                else:
                    response.failure(f"Report status check failed: {response.status_code}")
    
    @task(5)
    def data_export_requests(self):
        """Request large data exports"""
        export_configs = [
            {
                "type": "raw_events",
                "date_range": {
                    "start": (datetime.now() - timedelta(days=7)).isoformat(),
                    "end": datetime.now().isoformat()
                },
                "events": ["page_view", "click", "conversion"],
                "format": "json",
                "compression": "gzip"
            },
            {
                "type": "user_profiles",
                "segments": ["active_users", "high_value"],
                "fields": ["user_id", "registration_date", "total_revenue", "last_activity"],
                "format": "csv"
            },
            {
                "type": "campaign_data",
                "date_range": {
                    "start": (datetime.now() - timedelta(days=30)).isoformat(),
                    "end": datetime.now().isoformat()
                },
                "include_performance": True,
                "format": "excel"
            }
        ]
        
        with self.client.post(
            "/api/v1/analytics/export/request",
            json=random.choice(export_configs),
            headers=self.get_headers(),
            catch_response=True,
            timeout=30
        ) as response:
            if response.status_code == 202:  # Accepted for processing
                response.success()
            else:
                response.failure(f"Export request failed: {response.status_code}")
    
    @task(3)
    def streaming_analytics_connection(self):
        """Simulate real-time streaming analytics connection"""
        # Note: This simulates WebSocket connection with polling
        stream_types = ["real_time_conversions", "live_campaign_metrics", "active_user_count"]
        
        for _ in range(10):  # Simulate 10 streaming updates
            self.client.get(
                f"/api/v1/analytics/stream/{random.choice(stream_types)}",
                headers=self.get_headers(),
                name="/analytics/stream/[type]"
            )
            time.sleep(0.5)  # Real-time polling interval


class AnalyticsHeavyUser(HttpUser):
    """Simulates users doing heavy analytics work"""
    tasks = [AnalyticsLoadBehavior]
    wait_time = between(0.5, 2)
    weight = 40


class AnalyticsNormalUser(HttpUser):
    """Simulates normal analytics usage"""
    tasks = [AnalyticsLoadBehavior]
    wait_time = between(2, 5)
    weight = 60


# Performance monitoring
@events.test_stop.add_listener
def generate_analytics_report(environment, **kwargs):
    """Generate analytics-specific performance report"""
    stats = environment.stats
    
    analytics_endpoints = [
        "/api/v1/analytics/dashboard",
        "/api/v1/analytics/campaigns/performance", 
        "/api/v1/analytics/realtime/active-users",
        "/api/v1/analytics/reports/generate",
        "/api/v1/analytics/funnel",
        "/api/v1/analytics/cohort"
    ]
    
    print("\n=== Analytics Endpoint Performance ===")
    slow_endpoints = []
    
    for endpoint in analytics_endpoints:
        if endpoint in stats.entries:
            entry = stats.entries[endpoint]
            p95 = entry.get_response_time_percentile(0.95)
            
            print(f"\n{endpoint}:")
            print(f"  Requests: {entry.num_requests}")
            print(f"  Failures: {entry.num_failures}")
            print(f"  Median: {entry.median_response_time}ms")
            print(f"  95%ile: {p95}ms")
            
            if p95 > 5000:  # Flag endpoints slower than 5s at 95th percentile
                slow_endpoints.append(endpoint)
    
    if slow_endpoints:
        print(f"\n⚠️  Slow Analytics Endpoints (>5s at 95%ile): {slow_endpoints}")
    
    print(f"\nTotal Analytics Requests: {sum(entry.num_requests for entry in stats.entries.values())}")
    print(f"Total Analytics Failures: {sum(entry.num_failures for entry in stats.entries.values())}")