"""End-to-End Analytics Dashboard Tests for HODOS Marketing.

Tests comprehensive analytics workflows and reporting functionality.
"""

import asyncio
import json
import time
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from .e2e_helpers import E2ETestHelper
from .test_data_manager import test_data_manager


class TestAnalyticsDashboard:
    """Test comprehensive analytics dashboard functionality."""
    
    @pytest.mark.asyncio
    async def test_real_time_analytics_workflow(
        self,
        e2e_helper: E2ETestHelper
    ):
        """Test real-time analytics dashboard with live data updates.
        
        Scenario:
        1. Set up real-time analytics for multiple campaigns
        2. Stream live performance data
        3. Configure real-time alerts and notifications
        4. Test dashboard responsiveness to data changes
        5. Verify real-time aggregations and calculations
        6. Handle high-frequency data updates
        """
        # Mock services
        e2e_helper.mock_ai_services()
        e2e_helper.mock_platform_apis()
        
        token, user = await e2e_helper.create_authenticated_client()
        workspace = await e2e_helper.create_test_workspace(user["id"])
        headers = {"Authorization": f"Bearer {token}"}
        
        # Step 1: Create multiple campaigns for analytics testing
        campaigns = []
        platforms = ["facebook", "google", "linkedin"]
        
        for i, platform in enumerate(platforms):
            campaign_data = {
                "name": f"Real-time Analytics Test - {platform.title()}",
                "platform": platform,
                "objective": "conversions",
                "budget": 500.0 + (i * 200),
                "target_audience": f"{platform}_professionals"
            }
            
            response = e2e_helper.client.post(
                "/api/v1/campaigns",
                json=campaign_data,
                headers=headers
            )
            assert response.status_code == 201
            
            campaigns.append(response.json())
        
        # Launch campaigns
        for campaign in campaigns:
            response = e2e_helper.client.post(
                f"/api/v1/campaigns/{campaign['id']}/launch",
                headers=headers
            )
            assert response.status_code == 200
        
        # Step 2: Set up real-time analytics configuration
        realtime_config = {
            "workspace_id": workspace["id"],
            "campaigns": [c["id"] for c in campaigns],
            "metrics": [
                "impressions", "clicks", "conversions", "spend",
                "ctr", "conversion_rate", "cpc", "cpa", "roas"
            ],
            "aggregation_windows": ["1_minute", "5_minutes", "1_hour", "1_day"],
            "update_frequency": "30_seconds",
            "alert_thresholds": {
                "cpa_spike": {"threshold": 50.0, "comparison": "greater_than"},
                "conversion_rate_drop": {"threshold": 1.0, "comparison": "less_than"},
                "spend_anomaly": {"threshold": 2.0, "comparison": "standard_deviations"}
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/analytics/realtime/setup",
            json=realtime_config,
            headers=headers
        )
        assert response.status_code == 200
        
        realtime_setup = response.json()
        analytics_session_id = realtime_setup["session_id"]
        
        # Step 3: Simulate streaming performance data
        streaming_scenarios = [
            {
                "timestamp": datetime.utcnow(),
                "scenario": "normal_performance",
                "data_points": [
                    {"campaign": campaigns[0]["id"], "impressions": 100, "clicks": 3, "conversions": 0, "spend": 9.0},
                    {"campaign": campaigns[1]["id"], "impressions": 80, "clicks": 4, "conversions": 1, "spend": 12.0},
                    {"campaign": campaigns[2]["id"], "impressions": 60, "clicks": 2, "conversions": 0, "spend": 8.0}
                ]
            },
            {
                "timestamp": datetime.utcnow() + timedelta(minutes=5),
                "scenario": "performance_spike",
                "data_points": [
                    {"campaign": campaigns[0]["id"], "impressions": 300, "clicks": 15, "conversions": 3, "spend": 45.0},
                    {"campaign": campaigns[1]["id"], "impressions": 250, "clicks": 12, "conversions": 2, "spend": 48.0},
                    {"campaign": campaigns[2]["id"], "impressions": 180, "clicks": 8, "conversions": 2, "spend": 32.0}
                ]
            },
            {
                "timestamp": datetime.utcnow() + timedelta(minutes=10),
                "scenario": "anomaly_detection",
                "data_points": [
                    {"campaign": campaigns[0]["id"], "impressions": 150, "clicks": 2, "conversions": 0, "spend": 25.0},  # High spend, low clicks
                    {"campaign": campaigns[1]["id"], "impressions": 200, "clicks": 20, "conversions": 0, "spend": 60.0},  # No conversions
                    {"campaign": campaigns[2]["id"], "impressions": 100, "clicks": 5, "conversions": 1, "spend": 15.0}   # Normal
                ]
            }
        ]
        
        streamed_data_points = []
        for scenario in streaming_scenarios:
            for data_point in scenario["data_points"]:
                stream_data = {
                    "session_id": analytics_session_id,
                    "timestamp": scenario["timestamp"].isoformat(),
                    "campaign_id": data_point["campaign"],
                    "metrics": {
                        "impressions": data_point["impressions"],
                        "clicks": data_point["clicks"],
                        "conversions": data_point["conversions"],
                        "spend": data_point["spend"]
                    },
                    "scenario_tag": scenario["scenario"]
                }
                
                response = e2e_helper.client.post(
                    "/api/v1/analytics/realtime/stream",
                    json=stream_data,
                    headers=headers
                )
                assert response.status_code in [200, 201]
                
                streamed_data_points.append(stream_data)
            
            # Small delay between scenarios
            await asyncio.sleep(1)
        
        # Step 4: Test real-time dashboard data retrieval
        dashboard_request = {
            "session_id": analytics_session_id,
            "time_range": "last_30_minutes",
            "aggregation": "5_minute_windows",
            "include_comparisons": True,
            "metrics": ["ctr", "conversion_rate", "cpc", "spend_rate"]
        }
        
        response = e2e_helper.client.get(
            "/api/v1/analytics/realtime/dashboard",
            params=dashboard_request,
            headers=headers
        )
        assert response.status_code == 200
        
        dashboard_data = response.json()
        assert "time_series" in dashboard_data
        assert "current_totals" in dashboard_data
        assert "campaign_breakdown" in dashboard_data
        
        # Verify data reflects streamed information
        assert len(dashboard_data["campaign_breakdown"]) == 3  # Three campaigns
        
        # Step 5: Test real-time alerts and notifications
        response = e2e_helper.client.get(
            f"/api/v1/analytics/realtime/alerts/{analytics_session_id}",
            headers=headers
        )
        assert response.status_code == 200
        
        alerts_data = response.json()
        
        # Should have some alerts from the anomaly scenario
        if "active_alerts" in alerts_data:
            assert len(alerts_data["active_alerts"]) > 0
            
            for alert in alerts_data["active_alerts"]:
                assert "alert_type" in alert
                assert "campaign_id" in alert
                assert "severity" in alert
                assert "timestamp" in alert
        
        # Step 6: Test WebSocket connection for live updates (simulation)
        websocket_simulation = {
            "session_id": analytics_session_id,
            "action": "simulate_websocket",
            "test_scenarios": [
                {"type": "metric_update", "frequency": "high"},
                {"type": "alert_trigger", "severity": "medium"},
                {"type": "campaign_status_change", "campaign_id": campaigns[0]["id"]}
            ]
        }
        
        response = e2e_helper.client.post(
            "/api/v1/analytics/realtime/websocket-simulation",
            json=websocket_simulation,
            headers=headers
        )
        assert response.status_code == 200
        
        websocket_test = response.json()
        assert websocket_test.get("simulation_status") == "completed" or "message_count" in websocket_test
    
    @pytest.mark.asyncio
    async def test_cross_platform_attribution_dashboard(
        self,
        e2e_helper: E2ETestHelper
    ):
        """Test cross-platform attribution analytics and reporting.
        
        Scenario:
        1. Set up attribution tracking across multiple platforms
        2. Generate complex customer journey data
        3. Create attribution dashboard with multiple models
        4. Test journey visualization and path analysis
        5. Generate attribution reports and insights
        6. Handle attribution conflicts and data discrepancies
        """
        # Mock services
        e2e_helper.mock_ai_services()
        e2e_helper.mock_platform_apis()
        
        token, user = await e2e_helper.create_authenticated_client()
        workspace = await e2e_helper.create_test_workspace(user["id"])
        headers = {"Authorization": f"Bearer {token}"}
        
        # Step 1: Set up comprehensive attribution tracking
        attribution_setup = {
            "workspace_id": workspace["id"],
            "attribution_config": {
                "tracking_methods": ["pixel_based", "server_to_server", "offline_conversions"],
                "identity_resolution": {
                    "primary": "email_hashing",
                    "fallback": ["device_fingerprinting", "probabilistic_matching"]
                },
                "attribution_models": [
                    "first_click", "last_click", "linear", "time_decay",
                    "position_based", "data_driven", "custom_weighted"
                ],
                "lookback_windows": {
                    "click": 30, "view": 7, "offline": 90
                },
                "platforms": ["facebook", "google", "linkedin", "email", "organic", "direct"]
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/attribution/comprehensive-setup",
            json=attribution_setup,
            headers=headers
        )
        assert response.status_code == 200
        
        attribution_config = response.json()
        attribution_system_id = attribution_config["system_id"]
        
        # Step 2: Generate complex customer journey scenarios
        customer_journeys = [
            {
                "customer_id": "customer_001",
                "journey_type": "b2b_long_cycle",
                "touchpoints": [
                    {"platform": "linkedin", "type": "impression", "timestamp": "2024-01-01T09:00:00Z", "campaign": "awareness"},
                    {"platform": "google", "type": "click", "timestamp": "2024-01-03T14:30:00Z", "campaign": "search_generic"},
                    {"platform": "email", "type": "open", "timestamp": "2024-01-05T10:15:00Z", "campaign": "nurture_sequence"},
                    {"platform": "direct", "type": "visit", "timestamp": "2024-01-07T16:45:00Z", "campaign": "website_direct"},
                    {"platform": "facebook", "type": "click", "timestamp": "2024-01-10T11:20:00Z", "campaign": "retargeting"},
                    {"platform": "google", "type": "click", "timestamp": "2024-01-12T13:00:00Z", "campaign": "search_branded"}
                ],
                "conversions": [
                    {"type": "trial_signup", "value": 0, "timestamp": "2024-01-12T13:30:00Z"},
                    {"type": "demo_booking", "value": 0, "timestamp": "2024-01-15T10:00:00Z"},
                    {"type": "purchase", "value": 2999, "timestamp": "2024-01-25T14:00:00Z"}
                ]
            },
            {
                "customer_id": "customer_002", 
                "journey_type": "b2c_quick_conversion",
                "touchpoints": [
                    {"platform": "facebook", "type": "impression", "timestamp": "2024-01-15T19:00:00Z", "campaign": "product_showcase"},
                    {"platform": "facebook", "type": "click", "timestamp": "2024-01-15T19:05:00Z", "campaign": "product_showcase"},
                    {"platform": "email", "type": "click", "timestamp": "2024-01-16T08:30:00Z", "campaign": "cart_abandonment"}
                ],
                "conversions": [
                    {"type": "add_to_cart", "value": 0, "timestamp": "2024-01-15T19:07:00Z"},
                    {"type": "purchase", "value": 299, "timestamp": "2024-01-16T08:45:00Z"}
                ]
            },
            {
                "customer_id": "customer_003",
                "journey_type": "multi_device_journey", 
                "touchpoints": [
                    {"platform": "google", "type": "click", "timestamp": "2024-01-20T12:00:00Z", "device": "mobile", "campaign": "search_mobile"},
                    {"platform": "email", "type": "open", "timestamp": "2024-01-20T18:00:00Z", "device": "mobile", "campaign": "newsletter"},
                    {"platform": "facebook", "type": "click", "timestamp": "2024-01-21T09:00:00Z", "device": "desktop", "campaign": "retargeting"},
                    {"platform": "direct", "type": "visit", "timestamp": "2024-01-21T20:00:00Z", "device": "tablet", "campaign": "website_direct"}
                ],
                "conversions": [
                    {"type": "purchase", "value": 599, "timestamp": "2024-01-21T20:15:00Z", "device": "tablet"}
                ]
            }
        ]
        
        # Submit customer journeys
        for journey in customer_journeys:
            journey_data = {
                "attribution_system_id": attribution_system_id,
                "customer_journey": journey
            }
            
            response = e2e_helper.client.post(
                "/api/v1/attribution/customer-journey",
                json=journey_data,
                headers=headers
            )
            assert response.status_code in [200, 201]
        
        # Step 3: Create attribution dashboard with multiple views
        dashboard_config = {
            "attribution_system_id": attribution_system_id,
            "dashboard_sections": [
                {
                    "section": "attribution_comparison",
                    "models": ["first_click", "last_click", "linear", "data_driven"],
                    "metrics": ["conversions", "revenue", "roas"],
                    "time_period": "last_30_days"
                },
                {
                    "section": "channel_performance",
                    "breakdown": "platform",
                    "metrics": ["assisted_conversions", "last_click_conversions", "revenue_contribution"],
                    "include_cross_device": True
                },
                {
                    "section": "path_analysis",
                    "visualization": "sankey_diagram",
                    "top_paths_count": 10,
                    "minimum_frequency": 2
                },
                {
                    "section": "time_lag_analysis", 
                    "breakdown": ["platform", "device_type"],
                    "conversion_windows": [1, 3, 7, 14, 30]
                }
            ]
        }
        
        response = e2e_helper.client.post(
            "/api/v1/analytics/attribution-dashboard",
            json=dashboard_config,
            headers=headers
        )
        assert response.status_code == 200
        
        dashboard_data = response.json()
        
        # Verify dashboard sections
        assert "attribution_comparison" in dashboard_data
        assert "channel_performance" in dashboard_data
        assert "path_analysis" in dashboard_data
        assert "time_lag_analysis" in dashboard_data
        
        # Verify attribution comparison shows different model results
        attribution_comparison = dashboard_data["attribution_comparison"]
        assert len(attribution_comparison["models"]) == 4
        
        for model in attribution_comparison["models"]:
            assert "model_name" in model
            assert "conversions" in model
            assert "revenue" in model
        
        # Step 4: Test journey visualization and path analysis
        path_analysis_request = {
            "attribution_system_id": attribution_system_id,
            "analysis_type": "detailed_paths",
            "filters": {
                "conversion_type": ["purchase"],
                "minimum_touchpoints": 2,
                "maximum_path_length": 10
            },
            "visualization_format": "interactive_flow"
        }
        
        response = e2e_helper.client.post(
            "/api/v1/analytics/path-analysis",
            json=path_analysis_request,
            headers=headers
        )
        assert response.status_code == 200
        
        path_analysis = response.json()
        assert "customer_paths" in path_analysis
        assert "path_statistics" in path_analysis
        assert "conversion_funnels" in path_analysis
        
        # Verify paths contain the expected journey data
        customer_paths = path_analysis["customer_paths"]
        assert len(customer_paths) >= 3  # At least our 3 test journeys
        
        for path in customer_paths:
            assert "touchpoints" in path
            assert "conversions" in path
            assert len(path["touchpoints"]) >= 2  # Minimum filter applied
        
        # Step 5: Generate comprehensive attribution reports
        report_request = {
            "attribution_system_id": attribution_system_id,
            "report_type": "executive_summary",
            "time_period": {
                "start_date": "2024-01-01",
                "end_date": "2024-01-31"
            },
            "include_sections": [
                "key_metrics_overview",
                "channel_contribution_analysis", 
                "customer_journey_insights",
                "attribution_model_comparison",
                "optimization_recommendations"
            ],
            "format": "detailed_json"
        }
        
        response = e2e_helper.client.post(
            "/api/v1/analytics/attribution-report",
            json=report_request,
            headers=headers
        )
        assert response.status_code == 200
        
        attribution_report = response.json()
        
        # Verify report contains all requested sections
        assert "key_metrics_overview" in attribution_report
        assert "channel_contribution_analysis" in attribution_report
        assert "customer_journey_insights" in attribution_report
        assert "attribution_model_comparison" in attribution_report
        assert "optimization_recommendations" in attribution_report
        
        # Verify key metrics make sense
        key_metrics = attribution_report["key_metrics_overview"]
        assert "total_conversions" in key_metrics
        assert "total_revenue" in key_metrics
        assert "average_path_length" in key_metrics
        assert "average_time_to_conversion" in key_metrics
        
        # Step 6: Handle attribution conflicts and data validation
        conflict_scenarios = [
            {
                "type": "platform_discrepancy",
                "description": "Facebook reports 5 conversions, server tracking shows 3",
                "platform_data": {"facebook": {"conversions": 5, "revenue": 1495}},
                "server_data": {"conversions": 3, "revenue": 897}
            },
            {
                "type": "timing_mismatch",
                "description": "Conversion attributed to different touchpoints based on timestamp precision",
                "conflicting_attributions": [
                    {"model": "last_click", "attributed_to": "google_search"},
                    {"model": "server_side", "attributed_to": "facebook_click"}
                ]
            }
        ]
        
        conflict_resolution_request = {
            "attribution_system_id": attribution_system_id,
            "conflicts": conflict_scenarios,
            "resolution_strategy": {
                "platform_discrepancy": "server_side_priority",
                "timing_mismatch": "data_driven_weighting",
                "missing_touchpoints": "probabilistic_inference"
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/attribution/resolve-conflicts",
            json=conflict_resolution_request,
            headers=headers
        )
        assert response.status_code == 200
        
        conflict_resolution = response.json()
        assert "resolved_conflicts" in conflict_resolution
        assert "reconciled_data" in conflict_resolution
        assert "confidence_scores" in conflict_resolution
        
        # Step 7: Test real-time attribution updates
        realtime_attribution_update = {
            "attribution_system_id": attribution_system_id,
            "new_touchpoint": {
                "customer_id": "customer_001",
                "platform": "email",
                "type": "click",
                "timestamp": datetime.utcnow().isoformat(),
                "campaign": "post_purchase_survey"
            },
            "immediate_recompute": True
        }
        
        response = e2e_helper.client.post(
            "/api/v1/attribution/realtime-update",
            json=realtime_attribution_update,
            headers=headers
        )
        assert response.status_code == 200
        
        realtime_update = response.json()
        assert "updated_attributions" in realtime_update or "processing_status" in realtime_update
    
    @pytest.mark.asyncio
    async def test_custom_dashboard_and_reporting(
        self,
        e2e_helper: E2ETestHelper
    ):
        """Test custom dashboard creation and automated reporting workflows.
        
        Scenario:
        1. Create custom dashboard with specific KPIs
        2. Set up automated reporting schedules
        3. Generate white-label client reports
        4. Test data export and API access
        5. Create executive summary dashboards
        6. Handle custom metrics and calculations
        """
        # Mock services
        e2e_helper.mock_ai_services()
        e2e_helper.mock_platform_apis()
        
        token, user = await e2e_helper.create_authenticated_client()
        workspace = await e2e_helper.create_test_workspace(user["id"])
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create campaigns with performance data for dashboard testing
        business_data = test_data_manager.get_complete_business_scenario("saas")
        
        # Create campaigns
        campaigns = []
        for i in range(3):
            campaign_data = {
                "name": f"Dashboard Test Campaign {i+1}",
                "platform": ["facebook", "google", "linkedin"][i],
                "budget": 1000.0 + (i * 500),
                "objective": "conversions"
            }
            
            response = e2e_helper.client.post(
                "/api/v1/campaigns", 
                json=campaign_data,
                headers=headers
            )
            assert response.status_code == 201
            campaigns.append(response.json())
        
        # Generate performance data
        performance_data = test_data_manager.performance_simulator.generate_campaign_performance(
            "lead_generation", 3000.0, 30, "technology"
        )
        
        # Step 1: Create custom dashboard configuration
        custom_dashboard_config = {
            "dashboard_name": "Executive Marketing Dashboard",
            "workspace_id": workspace["id"],
            "dashboard_layout": {
                "sections": [
                    {
                        "section_id": "kpi_overview",
                        "title": "Key Performance Indicators",
                        "type": "metrics_grid",
                        "position": {"row": 1, "col": 1, "width": 12, "height": 4},
                        "widgets": [
                            {
                                "widget_type": "metric_card",
                                "metric": "total_conversions",
                                "display_format": "large_number",
                                "comparison_period": "previous_month",
                                "target_value": 500
                            },
                            {
                                "widget_type": "metric_card",
                                "metric": "cost_per_acquisition",
                                "display_format": "currency",
                                "comparison_period": "previous_month", 
                                "target_value": 50.0
                            },
                            {
                                "widget_type": "metric_card",
                                "metric": "return_on_ad_spend",
                                "display_format": "ratio",
                                "comparison_period": "previous_month",
                                "target_value": 4.0
                            },
                            {
                                "widget_type": "metric_card",
                                "metric": "conversion_rate",
                                "display_format": "percentage",
                                "comparison_period": "previous_month",
                                "target_value": 3.5
                            }
                        ]
                    },
                    {
                        "section_id": "performance_trends",
                        "title": "Performance Trends",
                        "type": "time_series",
                        "position": {"row": 2, "col": 1, "width": 8, "height": 6},
                        "widgets": [
                            {
                                "widget_type": "line_chart",
                                "metrics": ["conversions", "spend", "revenue"],
                                "time_range": "last_90_days",
                                "granularity": "daily",
                                "show_trend_lines": True
                            }
                        ]
                    },
                    {
                        "section_id": "channel_breakdown",
                        "title": "Channel Performance",
                        "type": "categorical",
                        "position": {"row": 2, "col": 9, "width": 4, "height": 6},
                        "widgets": [
                            {
                                "widget_type": "donut_chart",
                                "metric": "conversions",
                                "breakdown_dimension": "platform",
                                "show_percentages": True,
                                "color_scheme": "platform_colors"
                            }
                        ]
                    }
                ]
            },
            "data_sources": {
                "campaigns": [c["id"] for c in campaigns],
                "time_range": "last_30_days",
                "refresh_frequency": "hourly"
            },
            "access_permissions": {
                "view_access": ["workspace_members"],
                "edit_access": ["workspace_owners"],
                "share_external": True
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/analytics/custom-dashboard",
            json=custom_dashboard_config,
            headers=headers
        )
        assert response.status_code == 200
        
        dashboard_result = response.json()
        dashboard_id = dashboard_result["dashboard_id"]
        
        # Step 2: Set up automated reporting schedules
        reporting_schedules = [
            {
                "report_name": "Daily Performance Summary",
                "schedule": {
                    "frequency": "daily",
                    "time": "08:00",
                    "timezone": "UTC",
                    "weekdays_only": True
                },
                "content": {
                    "dashboard_id": dashboard_id,
                    "format": "pdf",
                    "include_sections": ["kpi_overview", "yesterday_performance"],
                    "additional_metrics": ["spend_pacing", "budget_utilization"]
                },
                "recipients": ["user@example.com", "manager@example.com"],
                "delivery_method": "email_attachment"
            },
            {
                "report_name": "Weekly Executive Summary", 
                "schedule": {
                    "frequency": "weekly",
                    "day": "monday",
                    "time": "07:00",
                    "timezone": "UTC"
                },
                "content": {
                    "dashboard_id": dashboard_id,
                    "format": "powerpoint",
                    "include_sections": ["all"],
                    "narrative_insights": True,
                    "recommendations": True
                },
                "recipients": ["executive@example.com"],
                "delivery_method": "email_link"
            },
            {
                "report_name": "Monthly Performance Review",
                "schedule": {
                    "frequency": "monthly",
                    "day": 1,
                    "time": "09:00",
                    "timezone": "UTC"
                },
                "content": {
                    "dashboard_id": dashboard_id,
                    "format": "detailed_pdf",
                    "include_sections": ["all"],
                    "historical_comparison": "previous_3_months",
                    "goal_tracking": True,
                    "budget_analysis": True
                },
                "recipients": ["client@example.com", "account-manager@example.com"],
                "delivery_method": "secure_portal"
            }
        ]
        
        created_schedules = []
        for schedule_config in reporting_schedules:
            schedule_data = {
                "workspace_id": workspace["id"],
                **schedule_config
            }
            
            response = e2e_helper.client.post(
                "/api/v1/analytics/reporting-schedule",
                json=schedule_data,
                headers=headers
            )
            assert response.status_code == 200
            
            schedule_result = response.json()
            created_schedules.append(schedule_result)
        
        assert len(created_schedules) == 3
        
        # Step 3: Generate white-label client reports
        white_label_config = {
            "dashboard_id": dashboard_id,
            "client_branding": {
                "client_name": "Acme Corporation",
                "client_logo_url": "https://example.com/acme-logo.png",
                "brand_colors": {
                    "primary": "#1a365d",
                    "secondary": "#2d3748",
                    "accent": "#3182ce"
                },
                "custom_header": "Marketing Performance Report for Acme Corporation",
                "footer_text": "Generated by Your Marketing Agency"
            },
            "report_customization": {
                "hide_platform_specifics": True,
                "focus_on_business_metrics": True,
                "include_recommendations": True,
                "executive_summary": True,
                "hide_technical_details": True
            },
            "time_period": "last_month",
            "format": "professional_pdf"
        }
        
        response = e2e_helper.client.post(
            "/api/v1/analytics/white-label-report",
            json=white_label_config,
            headers=headers
        )
        assert response.status_code == 200
        
        white_label_report = response.json()
        assert "report_url" in white_label_report or "report_id" in white_label_report
        assert white_label_report.get("status") == "generated" or "processing" in str(white_label_report)
        
        # Step 4: Test data export and API access
        export_requests = [
            {
                "export_type": "csv",
                "data_source": "campaign_performance",
                "date_range": "last_30_days",
                "columns": ["date", "campaign_name", "impressions", "clicks", "conversions", "spend"],
                "filters": {"platform": ["facebook", "google"]}
            },
            {
                "export_type": "json",
                "data_source": "dashboard_data",
                "dashboard_id": dashboard_id,
                "include_metadata": True,
                "format_for_api": True
            },
            {
                "export_type": "excel",
                "data_source": "comprehensive_report",
                "include_sheets": ["summary", "campaigns", "audiences", "keywords"],
                "include_charts": True
            }
        ]
        
        export_results = []
        for export_request in export_requests:
            export_data = {
                "workspace_id": workspace["id"],
                **export_request
            }
            
            response = e2e_helper.client.post(
                "/api/v1/analytics/data-export",
                json=export_data,
                headers=headers
            )
            assert response.status_code in [200, 202]  # 202 for async processing
            
            export_result = response.json()
            export_results.append(export_result)
            
            # Verify export contains expected information
            assert "export_id" in export_result or "download_url" in export_result
        
        # Step 5: Create executive summary dashboard
        executive_dashboard_config = {
            "dashboard_name": "Executive Summary - High Level KPIs",
            "workspace_id": workspace["id"],
            "target_audience": "c_level_executives",
            "layout_style": "executive_summary",
            "key_sections": [
                {
                    "section": "business_impact_metrics",
                    "metrics": [
                        {"metric": "total_pipeline_value", "format": "currency", "prominence": "high"},
                        {"metric": "customer_acquisition_cost", "format": "currency", "prominence": "high"},
                        {"metric": "marketing_roi", "format": "percentage", "prominence": "high"},
                        {"metric": "pipeline_velocity", "format": "days", "prominence": "medium"}
                    ]
                },
                {
                    "section": "growth_indicators",
                    "metrics": [
                        {"metric": "month_over_month_growth", "format": "percentage", "trend": True},
                        {"metric": "lead_quality_score", "format": "score_out_of_10", "trend": True},
                        {"metric": "market_share_growth", "format": "percentage", "trend": True}
                    ]
                },
                {
                    "section": "efficiency_metrics",
                    "display_type": "comparison_table",
                    "comparisons": [
                        {"dimension": "channel", "metrics": ["cpa", "ltv_cac_ratio", "payback_period"]},
                        {"dimension": "campaign_type", "metrics": ["conversion_rate", "average_deal_size"]},
                        {"dimension": "audience_segment", "metrics": ["engagement_rate", "progression_rate"]}
                    ]
                }
            ],
            "narrative_insights": {
                "enabled": True,
                "ai_generated": True,
                "focus_areas": ["performance_highlights", "areas_for_improvement", "strategic_recommendations"]
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/analytics/executive-dashboard",
            json=executive_dashboard_config,
            headers=headers
        )
        assert response.status_code == 200
        
        executive_dashboard = response.json()
        executive_dashboard_id = executive_dashboard["dashboard_id"]
        
        # Step 6: Test custom metrics and calculations
        custom_metrics_config = [
            {
                "metric_name": "marketing_efficiency_ratio",
                "description": "Ratio of new customers acquired to marketing spend",
                "calculation": {
                    "formula": "new_customers / marketing_spend",
                    "data_sources": ["crm_conversions", "campaign_spend"],
                    "aggregation": "monthly"
                },
                "display_format": "ratio_with_trend"
            },
            {
                "metric_name": "content_engagement_velocity",
                "description": "Rate of engagement increase over time per content piece",
                "calculation": {
                    "formula": "(current_engagement - previous_engagement) / time_period",
                    "data_sources": ["social_metrics", "content_performance"],
                    "aggregation": "weekly"
                },
                "display_format": "velocity_indicator"
            },
            {
                "metric_name": "cross_platform_attribution_score",
                "description": "Weighted score of multi-touch attribution effectiveness",
                "calculation": {
                    "formula": "sum(attribution_weights * conversion_values) / total_touchpoints",
                    "data_sources": ["attribution_data", "conversion_tracking"],
                    "aggregation": "campaign_lifetime"
                },
                "display_format": "score_with_breakdown"
            }
        ]
        
        for metric_config in custom_metrics_config:
            metric_data = {
                "workspace_id": workspace["id"],
                "dashboard_id": dashboard_id,
                **metric_config
            }
            
            response = e2e_helper.client.post(
                "/api/v1/analytics/custom-metric",
                json=metric_data,
                headers=headers
            )
            assert response.status_code == 200
            
            custom_metric_result = response.json()
            assert custom_metric_result.get("status") == "created"
            assert "metric_id" in custom_metric_result
        
        # Step 7: Test dashboard access and sharing
        dashboard_sharing_config = {
            "dashboard_id": dashboard_id,
            "sharing_options": {
                "public_link": {
                    "enabled": True,
                    "password_protected": True,
                    "expiration_date": (datetime.utcnow() + timedelta(days=30)).isoformat()
                },
                "embed_code": {
                    "enabled": True,
                    "domains": ["client-website.com", "internal-portal.com"]
                },
                "api_access": {
                    "enabled": True,
                    "read_only": True,
                    "rate_limit": "1000_requests_per_hour"
                }
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/analytics/dashboard-sharing",
            json=dashboard_sharing_config,
            headers=headers
        )
        assert response.status_code == 200
        
        sharing_result = response.json()
        assert "public_url" in sharing_result
        assert "embed_code" in sharing_result
        assert "api_key" in sharing_result
        
        # Verify dashboard access works
        public_url = sharing_result["public_url"]
        
        # Test public access (simulation)
        public_access_test = {
            "url": public_url,
            "test_access": True
        }
        
        response = e2e_helper.client.post(
            "/api/v1/analytics/test-public-access",
            json=public_access_test,
            headers=headers
        )
        assert response.status_code == 200
        
        access_test_result = response.json()
        assert access_test_result.get("access_granted") is True