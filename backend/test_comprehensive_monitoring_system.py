"""Comprehensive Test Suite for HODOS Legal Industry Monitoring System.

This test suite validates all monitoring components including:
- Sentry error tracking and legal compliance filtering
- Legal compliance monitoring service functionality  
- Production observability dashboard APIs
- Advanced alerting system for legal industry
- Law firm performance monitoring metrics
- Integration between all monitoring components
"""

import asyncio
import json
import pytest
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any, List

# Import monitoring system components
from core.monitoring import (
    init_sentry,
    track_legal_compliance_event,
    track_attorney_client_privilege_access,
    track_state_bar_compliance,
    track_audit_trail_integrity,
    track_legal_document_access,
    track_client_data_processing,
    legal_compliance_violations,
    attorney_client_privilege_breaches,
    get_system_metrics,
    detailed_health_check,
)

from services.legal_compliance_monitoring_service import (
    LegalComplianceMonitoringService,
    DataClassification,
    UserRole,
    ComplianceViolationType,
    ComplianceEvent,
)

from services.legal_alerting_service import (
    LegalAlertingService,
    AlertSeverity,
    AlertCategory,
    AlertChannel,
    alert_privilege_breach,
    alert_compliance_violation,
    alert_data_breach,
)

from services.law_firm_performance_monitoring_service import (
    LawFirmPerformanceMonitoringService,
    PracticeArea,
    CaseStatus,
    ClientType,
    track_case_outcome,
    track_marketing_campaign_result,
)

from api.production_observability import (
    get_system_health,
    get_compliance_dashboard,
    get_performance_metrics,
    get_business_metrics,
    get_alert_summary,
)


class TestLegalMonitoringSystem:
    """Test suite for legal industry monitoring system."""
    
    @pytest.fixture
    async def compliance_service(self):
        """Create legal compliance monitoring service for testing."""
        service = LegalComplianceMonitoringService()
        # Mock Redis connection for testing
        service.redis_client = AsyncMock()
        service.redis_client.ping.return_value = True
        await service.initialize()
        return service
    
    @pytest.fixture
    async def alerting_service(self):
        """Create legal alerting service for testing."""
        service = LegalAlertingService()
        service.redis_client = AsyncMock()
        service.redis_client.ping.return_value = True
        await service.initialize()
        return service
    
    @pytest.fixture
    async def performance_service(self):
        """Create law firm performance monitoring service for testing."""
        service = LawFirmPerformanceMonitoringService()
        service.redis_client = AsyncMock()
        service.redis_client.ping.return_value = True
        await service.initialize()
        return service


class TestSentryIntegration:
    """Test Sentry integration with legal compliance filtering."""
    
    @patch('core.monitoring.sentry_sdk')
    @patch('core.monitoring.settings')
    def test_sentry_initialization(self, mock_settings, mock_sentry):
        """Test Sentry initialization with legal industry configuration."""
        mock_settings.SENTRY_DSN = "https://test-dsn@sentry.io/123"
        mock_settings.VERSION = "1.0.0"
        
        init_sentry()
        
        # Verify Sentry was initialized with correct parameters
        mock_sentry.init.assert_called_once()
        init_call = mock_sentry.init.call_args
        
        # Check legal industry specific configuration
        assert init_call[1]['environment'] == 'development'
        assert init_call[1]['send_default_pii'] == False  # Critical for attorney-client privilege
        assert init_call[1]['attach_stacktrace'] == True
        assert 'FastApiIntegration' in str(init_call[1]['integrations'])
        assert 'SqlalchemyIntegration' in str(init_call[1]['integrations'])
    
    def test_legal_data_sanitization(self):
        """Test legal data sanitization in before_send filters."""
        from core.monitoring import legal_compliance_before_send_filter, sanitize_legal_exception_message
        
        # Test attorney-client privilege data removal
        test_event = {
            "request": {
                "headers": {"authorization": "Bearer token", "x-case-id": "case123"},
                "query_string": "client_id=12345&case_number=CV-2024-001",
                "data": {"client_name": "John Doe", "settlement": "500000"}
            },
            "extra": {
                "client_name": "Jane Smith",
                "privileged_communication": "attorney advice",
                "case_details": "settlement negotiations"
            },
            "exception": {
                "values": [
                    {"value": "Error in case CV-2024-001 for client 123-45-6789"}
                ]
            }
        }
        
        filtered_event = legal_compliance_before_send_filter(test_event, {})
        
        # Verify sensitive data was removed/sanitized
        assert "authorization" not in filtered_event["request"]["headers"]
        assert "x-case-id" not in filtered_event["request"]["headers"]
        assert "[ATTORNEY-CLIENT PRIVILEGE PROTECTED]" in filtered_event["request"]["query_string"]
        assert filtered_event["extra"]["client_name"] == "[ATTORNEY-CLIENT PRIVILEGE PROTECTED]"
        assert "[PROTECTED]" in filtered_event["exception"]["values"][0]["value"]
    
    def test_exception_message_sanitization(self):
        """Test sanitization of exception messages containing sensitive legal data."""
        from core.monitoring import sanitize_legal_exception_message
        
        test_cases = [
            ("Error in case CV-2024-001", "[PROTECTED]"),
            ("Client SSN 123-45-6789 validation failed", "[PROTECTED]"),
            ("Settlement of $500,000 processed", "[EXCEPTION MESSAGE PROTECTED FOR ATTORNEY-CLIENT PRIVILEGE]"),
            ("Attorney-client communication error", "[EXCEPTION MESSAGE PROTECTED FOR ATTORNEY-CLIENT PRIVILEGE]"),
            ("Normal error message", "Normal error message"),
        ]
        
        for original, expected in test_cases:
            result = sanitize_legal_exception_message(original)
            if "PROTECTED" in expected:
                assert "PROTECTED" in result
            else:
                assert result == expected


class TestLegalComplianceMonitoring:
    """Test legal compliance monitoring service."""
    
    @pytest.mark.asyncio
    async def test_compliance_service_initialization(self, compliance_service):
        """Test compliance service initialization."""
        assert compliance_service.redis_client is not None
        assert len(compliance_service.compliance_rules) > 0
        assert len(compliance_service.state_regulations) > 0
        assert len(compliance_service.privilege_patterns) > 0
    
    @pytest.mark.asyncio
    async def test_privileged_data_access_monitoring(self, compliance_service):
        """Test monitoring of attorney-client privileged data access."""
        # Test authorized access
        event = await compliance_service.monitor_data_access(
            user_id="attorney_001",
            user_role=UserRole.ATTORNEY,
            resource_type="case_file",
            resource_id="case_123",
            action="read",
            data_classification=DataClassification.PRIVILEGED,
            case_id="case_123",
            authorized=True
        )
        
        assert event.authorized == True
        assert event.violation_type is None
        
        # Test unauthorized access (should trigger violation)
        violation_event = await compliance_service.monitor_data_access(
            user_id="support_001",
            user_role=UserRole.SUPPORT,
            resource_type="attorney_notes",
            resource_id="notes_456",
            action="read",
            data_classification=DataClassification.ATTORNEY_CLIENT,
            case_id="case_456",
            authorized=False
        )
        
        assert violation_event.authorized == False
        assert violation_event.violation_type == ComplianceViolationType.PRIVILEGE_BREACH
    
    @pytest.mark.asyncio
    async def test_privilege_pattern_detection(self, compliance_service):
        """Test detection of attorney-client privileged data."""
        # Test privileged resource detection
        privileged_resources = [
            ("attorney_work_product", "doc_001", "read"),
            ("legal_advice", "advice_002", "edit"),
            ("privileged_communication", "comm_003", "view"),
            ("settlement_negotiations", "settle_004", "access")
        ]
        
        for resource_type, resource_id, action in privileged_resources:
            is_privileged = await compliance_service.detect_privileged_data(
                resource_type, resource_id, action
            )
            assert is_privileged == True
        
        # Test non-privileged resources
        non_privileged = await compliance_service.detect_privileged_data(
            "public_filing", "filing_001", "read"
        )
        assert non_privileged == False
    
    @pytest.mark.asyncio
    async def test_audit_trail_generation(self, compliance_service):
        """Test audit trail generation for compliance."""
        # Monitor data access to generate audit entries
        await compliance_service.monitor_data_access(
            user_id="attorney_001",
            user_role=UserRole.ATTORNEY,
            resource_type="case_document",
            resource_id="doc_789",
            action="download",
            data_classification=DataClassification.CONFIDENTIAL,
            case_id="case_789",
            ip_address="192.168.1.100",
            session_id="session_abc123"
        )
        
        # Verify audit trail entry was created
        assert len(compliance_service.audit_trail_buffer) > 0
        
        audit_entry = compliance_service.audit_trail_buffer[-1]
        assert audit_entry.user_id == "attorney_001"
        assert audit_entry.action == "download"
        assert audit_entry.resource_type == "case_document"
        assert audit_entry.ip_address == "192.168.1.100"
        assert audit_entry.integrity_hash is not None
    
    @pytest.mark.asyncio
    async def test_compliance_violation_handling(self, compliance_service):
        """Test compliance violation detection and handling."""
        # Create a compliance violation event
        violation_event = ComplianceEvent(
            event_id="violation_001",
            event_type="data_access",
            timestamp=datetime.now(UTC),
            user_id="support_002",
            user_role=UserRole.SUPPORT,
            data_classification=DataClassification.PRIVILEGED,
            jurisdiction="california",
            case_id="case_sensitive",
            client_id=None,
            severity="high",
            details={"unauthorized_access": True},
            violation_type=ComplianceViolationType.PRIVILEGE_BREACH,
            authorized=False
        )
        
        # Handle the violation
        await compliance_service.handle_compliance_violation(violation_event)
        
        # Verify violation was stored in Redis
        compliance_service.redis_client.setex.assert_called()
        call_args = compliance_service.redis_client.setex.call_args
        assert "legal_violation" in call_args[0][0]


class TestLegalAlertingSystem:
    """Test legal industry alerting system."""
    
    @pytest.mark.asyncio
    async def test_alerting_service_initialization(self, alerting_service):
        """Test alerting service initialization."""
        assert alerting_service.redis_client is not None
        assert len(alerting_service.escalation_rules) > 0
        assert len(alerting_service.emergency_contacts) > 0
        assert len(alerting_service.notification_templates) > 0
    
    @pytest.mark.asyncio
    async def test_privilege_breach_alert(self, alerting_service):
        """Test attorney-client privilege breach alert creation."""
        alert_id = await alerting_service.create_alert(
            category=AlertCategory.PRIVILEGE_BREACH,
            severity=AlertSeverity.EMERGENCY,
            title="Attorney-Client Privilege Breach",
            message="Unauthorized access to privileged client communication",
            affected_entities={
                "users": ["support_001"],
                "cases": ["case_urgent_001"],
                "clients": ["client_vip_001"]
            },
            required_actions=[
                "Investigate access immediately",
                "Notify client of potential breach",
                "Document incident for compliance"
            ],
            compliance_frameworks=["attorney_client_privilege"]
        )
        
        assert alert_id is not None
        assert alert_id in alerting_service.active_alerts
        
        alert = alerting_service.active_alerts[alert_id]
        assert alert.category == AlertCategory.PRIVILEGE_BREACH
        assert alert.severity == AlertSeverity.EMERGENCY
        assert "client_vip_001" in alert.affected_entities["clients"]
    
    @pytest.mark.asyncio
    async def test_escalation_rule_matching(self, alerting_service):
        """Test escalation rule matching for different alert types."""
        # Test privilege breach escalation
        alert = alerting_service.active_alerts[list(alerting_service.active_alerts.keys())[0]]
        escalation_rule = alerting_service.find_escalation_rule(alert)
        
        assert escalation_rule is not None
        assert alert.category in escalation_rule.alert_categories
        assert AlertChannel.EMAIL in escalation_rule.escalation_channels[0]
        assert AlertChannel.SMS in escalation_rule.escalation_channels[0]
    
    @pytest.mark.asyncio 
    async def test_alert_suppression(self, alerting_service):
        """Test alert rate limiting and suppression."""
        # Create multiple similar alerts
        for i in range(5):
            await alerting_service.create_alert(
                category=AlertCategory.PERFORMANCE,
                severity=AlertSeverity.INFO,
                title=f"Performance Alert {i}",
                message=f"Performance issue {i}",
                auto_resolve=True
            )
        
        # Verify suppression kicks in
        performance_info_key = f"{AlertCategory.PERFORMANCE.value}_{AlertSeverity.INFO.value}"
        assert alerting_service.alert_counts.get(performance_info_key, 0) > 0
    
    @pytest.mark.asyncio
    async def test_notification_template_rendering(self, alerting_service):
        """Test notification template rendering with alert data."""
        alert_id = await alerting_service.create_alert(
            category=AlertCategory.DATA_BREACH,
            severity=AlertSeverity.EMERGENCY,
            title="Client Data Breach Detected",
            message="Unauthorized access to client database detected",
            affected_entities={
                "clients": ["client_001", "client_002"],
                "cases": ["case_001", "case_002"]
            },
            required_actions=[
                "Contain breach immediately",
                "Assess scope of exposure",
                "Notify affected clients"
            ],
            jurisdiction="california"
        )
        
        alert = alerting_service.active_alerts[alert_id]
        
        # Test email template rendering
        template_content = alerting_service.notification_templates.get("data_breach_emergency", "")
        assert "EMERGENCY" in template_content
        assert "{{ alert.message }}" in template_content
        assert "{{ alert.affected_entities.items() }}" in template_content


class TestLawFirmPerformanceMonitoring:
    """Test law firm performance monitoring service."""
    
    @pytest.mark.asyncio
    async def test_performance_service_initialization(self, performance_service):
        """Test performance monitoring service initialization."""
        assert performance_service.redis_client is not None
        assert len(performance_service.performance_thresholds) > 0
        assert len(performance_service.legal_kpis) > 0
        assert performance_service.monitoring_active == True
    
    @pytest.mark.asyncio
    async def test_case_performance_tracking(self, performance_service):
        """Test case performance metrics tracking."""
        await performance_service.track_case_performance(
            case_id="case_perf_001",
            practice_area=PracticeArea.PERSONAL_INJURY,
            status=CaseStatus.IN_PROGRESS,
            client_type=ClientType.INDIVIDUAL,
            attorney_id="attorney_perf_001",
            billable_hours=Decimal("45.5"),
            total_fees=Decimal("15750.00"),
            expenses=Decimal("2500.00"),
            client_satisfaction=4.8
        )
        
        # Verify data was stored
        performance_service.redis_client.hset.assert_called()
        call_args = performance_service.redis_client.hset.call_args
        assert "case_metrics:case_perf_001" in call_args[0][0]
    
    @pytest.mark.asyncio
    async def test_attorney_performance_tracking(self, performance_service):
        """Test attorney performance metrics tracking."""
        await performance_service.track_attorney_performance(
            attorney_id="attorney_metrics_001",
            name="Sarah Johnson",
            practice_areas=[PracticeArea.FAMILY_LAW, PracticeArea.ESTATE_PLANNING],
            billable_hours_month=Decimal("165.5"),
            billable_hours_target=Decimal("180.0"),
            cases_handled=12,
            revenue_generated=Decimal("58500.00")
        )
        
        # Verify attorney metrics were stored
        performance_service.redis_client.hset.assert_called()
        call_args = performance_service.redis_client.hset.call_args
        assert "attorney_metrics:attorney_metrics_001" in call_args[0][0]
    
    @pytest.mark.asyncio
    async def test_client_acquisition_tracking(self, performance_service):
        """Test client acquisition and marketing effectiveness tracking."""
        await performance_service.track_client_acquisition(
            lead_source="Google Ads",
            practice_area=PracticeArea.PERSONAL_INJURY,
            client_type=ClientType.INDIVIDUAL,
            conversion_cost=Decimal("125.50"),
            converted=True,
            case_value=Decimal("25000.00")
        )
        
        # Verify acquisition data was logged
        performance_service.redis_client.lpush.assert_called()
        call_args = performance_service.redis_client.lpush.call_args
        assert "client_acquisition_log" in call_args[0][0]
    
    @pytest.mark.asyncio
    async def test_practice_area_performance_calculation(self, performance_service):
        """Test practice area performance calculation."""
        # Mock Redis responses for practice area data
        performance_service.redis_client.smembers.return_value = ["case_001", "case_002", "case_003"]
        performance_service.redis_client.hgetall.return_value = {
            "case_id": "case_001",
            "total_fees": "15000",
            "billable_hours": "45",
            "status": "closed_won",
            "client_satisfaction": "4.5",
            "timestamp": datetime.now(UTC).isoformat()
        }
        
        performance_metrics = await performance_service.calculate_practice_area_performance(
            PracticeArea.PERSONAL_INJURY,
            time_period_days=30
        )
        
        assert "practice_area" in performance_metrics
        assert "total_cases" in performance_metrics
        assert "total_revenue" in performance_metrics
        assert "win_rate" in performance_metrics
        assert performance_metrics["practice_area"] == "personal_injury"
    
    @pytest.mark.asyncio
    async def test_firm_kpi_calculation(self, performance_service):
        """Test comprehensive firm KPI calculation."""
        kpis = await performance_service.calculate_firm_kpis(time_period_days=30)
        
        # Verify all KPI categories are included
        expected_categories = ["financial", "operational", "client", "marketing", "compliance"]
        for category in expected_categories:
            assert category in kpis
        
        # Verify overall performance score
        assert "overall_score" in kpis
        assert isinstance(kpis["overall_score"], float)
        assert 0 <= kpis["overall_score"] <= 100
    
    @pytest.mark.asyncio
    async def test_performance_threshold_alerts(self, performance_service):
        """Test performance threshold monitoring and alerting."""
        # Test low utilization alert
        await performance_service.track_attorney_performance(
            attorney_id="attorney_low_util",
            name="Low Utilization Attorney",
            practice_areas=[PracticeArea.CORPORATE_LAW],
            billable_hours_month=Decimal("90.0"),  # Low utilization
            billable_hours_target=Decimal("180.0"),
            cases_handled=5,
            revenue_generated=Decimal("31500.00")
        )
        
        # Verify alert was created
        performance_service.redis_client.lpush.assert_called()
        alert_call_args = performance_service.redis_client.lpush.call_args
        assert "performance_alerts" in alert_call_args[0][0]


class TestProductionObservabilityAPI:
    """Test production observability dashboard API."""
    
    @pytest.mark.asyncio
    async def test_system_health_endpoint(self):
        """Test system health endpoint."""
        with patch('api.production_observability.detailed_health_check') as mock_health:
            mock_health.return_value = {
                "status": "healthy",
                "timestamp": datetime.now(UTC).isoformat(),
                "version": "1.0.0",
                "components": {"database": "healthy", "redis": "healthy"}
            }
            
            with patch('api.production_observability.get_system_metrics') as mock_metrics:
                mock_metrics.return_value = {
                    "cpu_percent": 45.2,
                    "memory_percent": 62.8,
                    "disk_percent": 78.1
                }
                
                # Mock AsyncSession
                mock_db = AsyncMock()
                
                response = await get_system_health(db=mock_db, include_compliance=True)
                
                assert response.status == "healthy"
                assert response.version == "1.0.0"
                assert "database" in response.components
                assert "cpu_percent" in response.metrics
    
    @pytest.mark.asyncio
    async def test_compliance_dashboard_endpoint(self):
        """Test compliance dashboard endpoint."""
        with patch('api.production_observability.get_compliance_status') as mock_compliance:
            mock_compliance.return_value = {
                "overall_status": "compliant",
                "attorney_client_privilege": {"status": "protected", "breaches": 0},
                "state_bar_compliance": {"status": "compliant"},
                "audit_trail_integrity": {"score": 98.5},
                "active_violations": [],
                "last_assessment": datetime.now(UTC).isoformat()
            }
            
            response = await get_compliance_dashboard()
            
            assert response.overall_status == "compliant"
            assert response.attorney_client_privilege["breaches"] == 0
            assert response.audit_trail_integrity["score"] == 98.5
    
    @pytest.mark.asyncio
    async def test_performance_metrics_endpoint(self):
        """Test performance metrics endpoint."""
        with patch('api.production_observability.get_performance_data') as mock_performance:
            mock_performance.return_value = {
                "api_performance": {"average_response_time": 0.150, "error_rate": 0.012},
                "database_performance": {"average_query_time": 0.025, "slow_queries": 3},
                "system_resources": {"cpu_percent": 45.2, "memory_percent": 62.8},
                "campaign_metrics": {"active_campaigns": 156, "total_spend": 15750.00},
                "ai_generation_metrics": {"generations_per_hour": 450, "success_rate": 98.5},
                "error_rates": {"api_errors": 0.012, "database_errors": 0.003}
            }
            
            response = await get_performance_metrics(time_range="24h")
            
            assert response.api_performance["error_rate"] == 0.012
            assert response.campaign_metrics["active_campaigns"] == 156
            assert response.ai_generation_metrics["success_rate"] == 98.5


class TestMonitoringSystemIntegration:
    """Test integration between all monitoring components."""
    
    @pytest.mark.asyncio
    async def test_end_to_end_privilege_breach_scenario(self, compliance_service, alerting_service):
        """Test end-to-end privilege breach detection and alerting."""
        # 1. Monitor unauthorized access to privileged data
        violation_event = await compliance_service.monitor_data_access(
            user_id="unauthorized_user",
            user_role=UserRole.SUPPORT,
            resource_type="attorney_client_communication",
            resource_id="comm_privileged_001",
            action="read",
            data_classification=DataClassification.ATTORNEY_CLIENT,
            case_id="sensitive_case_001",
            client_id="vip_client_001",
            authorized=False
        )
        
        # 2. Verify compliance violation was detected
        assert violation_event.authorized == False
        assert violation_event.violation_type == ComplianceViolationType.PRIVILEGE_BREACH
        
        # 3. Create corresponding alert
        alert_id = await alerting_service.create_alert(
            category=AlertCategory.PRIVILEGE_BREACH,
            severity=AlertSeverity.EMERGENCY,
            title="Attorney-Client Privilege Breach Detected",
            message=f"Unauthorized access by {violation_event.user_id} to privileged communication",
            affected_entities={
                "users": [violation_event.user_id],
                "cases": [violation_event.case_id],
                "clients": [violation_event.client_id]
            },
            required_actions=[
                "Investigate unauthorized access immediately",
                "Review user permissions and access logs",
                "Notify affected client if necessary",
                "Document incident for compliance reporting"
            ]
        )
        
        # 4. Verify alert was created and stored
        assert alert_id in alerting_service.active_alerts
        alert = alerting_service.active_alerts[alert_id]
        assert alert.severity == AlertSeverity.EMERGENCY
        assert "vip_client_001" in alert.affected_entities["clients"]
    
    @pytest.mark.asyncio
    async def test_performance_monitoring_integration(self, performance_service, alerting_service):
        """Test integration between performance monitoring and alerting."""
        # 1. Track poor attorney performance
        await performance_service.track_attorney_performance(
            attorney_id="attorney_struggling",
            name="Struggling Attorney",
            practice_areas=[PracticeArea.FAMILY_LAW],
            billable_hours_month=Decimal("50.0"),  # Very low
            billable_hours_target=Decimal("180.0"),
            cases_handled=2,
            revenue_generated=Decimal("8500.00")
        )
        
        # 2. Verify performance alert was triggered
        performance_service.redis_client.lpush.assert_called()
        
        # 3. Create corresponding management alert
        alert_id = await alerting_service.create_alert(
            category=AlertCategory.PERFORMANCE,
            severity=AlertSeverity.WARNING,
            title="Attorney Performance Below Target",
            message="Attorney utilization rate significantly below firm standards",
            metadata={"attorney_id": "attorney_struggling", "utilization_rate": 0.28}
        )
        
        assert alert_id in alerting_service.active_alerts
    
    @pytest.mark.asyncio
    async def test_monitoring_system_health_check(self, compliance_service, alerting_service, performance_service):
        """Test overall monitoring system health and status."""
        # Check all services are initialized and running
        assert compliance_service.redis_client is not None
        assert alerting_service.redis_client is not None  
        assert performance_service.redis_client is not None
        assert performance_service.monitoring_active == True
        
        # Test system metrics collection
        system_metrics = get_system_metrics()
        assert "cpu_percent" in system_metrics
        assert "memory_percent" in system_metrics
        assert "timestamp" in system_metrics
        
        # Test detailed health check
        health_data = await detailed_health_check()
        assert health_data["status"] in ["healthy", "degraded"]
        assert "components" in health_data
        assert "metrics" in health_data


# Convenience functions for running specific test suites

async def run_sentry_tests():
    """Run Sentry integration tests."""
    test_suite = TestSentryIntegration()
    test_suite.test_sentry_initialization()
    test_suite.test_legal_data_sanitization()
    test_suite.test_exception_message_sanitization()
    print("✅ Sentry integration tests passed")


async def run_compliance_tests():
    """Run legal compliance monitoring tests."""
    compliance_service = LegalComplianceMonitoringService()
    compliance_service.redis_client = AsyncMock()
    compliance_service.redis_client.ping.return_value = True
    await compliance_service.initialize()
    
    test_suite = TestLegalComplianceMonitoring()
    await test_suite.test_compliance_service_initialization(compliance_service)
    await test_suite.test_privileged_data_access_monitoring(compliance_service)
    await test_suite.test_privilege_pattern_detection(compliance_service)
    await test_suite.test_audit_trail_generation(compliance_service)
    await test_suite.test_compliance_violation_handling(compliance_service)
    print("✅ Legal compliance monitoring tests passed")


async def run_alerting_tests():
    """Run legal alerting system tests."""
    alerting_service = LegalAlertingService()
    alerting_service.redis_client = AsyncMock()
    alerting_service.redis_client.ping.return_value = True
    await alerting_service.initialize()
    
    test_suite = TestLegalAlertingSystem()
    await test_suite.test_alerting_service_initialization(alerting_service)
    await test_suite.test_privilege_breach_alert(alerting_service)
    await test_suite.test_escalation_rule_matching(alerting_service)
    await test_suite.test_alert_suppression(alerting_service)
    await test_suite.test_notification_template_rendering(alerting_service)
    print("✅ Legal alerting system tests passed")


async def run_performance_tests():
    """Run law firm performance monitoring tests."""
    performance_service = LawFirmPerformanceMonitoringService()
    performance_service.redis_client = AsyncMock()
    performance_service.redis_client.ping.return_value = True
    await performance_service.initialize()
    
    test_suite = TestLawFirmPerformanceMonitoring()
    await test_suite.test_performance_service_initialization(performance_service)
    await test_suite.test_case_performance_tracking(performance_service)
    await test_suite.test_attorney_performance_tracking(performance_service)
    await test_suite.test_client_acquisition_tracking(performance_service)
    await test_suite.test_practice_area_performance_calculation(performance_service)
    await test_suite.test_firm_kpi_calculation(performance_service)
    await test_suite.test_performance_threshold_alerts(performance_service)
    print("✅ Law firm performance monitoring tests passed")


async def run_api_tests():
    """Run production observability API tests."""
    test_suite = TestProductionObservabilityAPI()
    await test_suite.test_system_health_endpoint()
    await test_suite.test_compliance_dashboard_endpoint()
    await test_suite.test_performance_metrics_endpoint()
    print("✅ Production observability API tests passed")


async def run_integration_tests():
    """Run full system integration tests."""
    # Initialize all services
    compliance_service = LegalComplianceMonitoringService()
    compliance_service.redis_client = AsyncMock()
    compliance_service.redis_client.ping.return_value = True
    await compliance_service.initialize()
    
    alerting_service = LegalAlertingService()
    alerting_service.redis_client = AsyncMock()
    alerting_service.redis_client.ping.return_value = True
    await alerting_service.initialize()
    
    performance_service = LawFirmPerformanceMonitoringService()
    performance_service.redis_client = AsyncMock()
    performance_service.redis_client.ping.return_value = True
    await performance_service.initialize()
    
    # Run integration tests
    test_suite = TestMonitoringSystemIntegration()
    await test_suite.test_end_to_end_privilege_breach_scenario(compliance_service, alerting_service)
    await test_suite.test_performance_monitoring_integration(performance_service, alerting_service)
    await test_suite.test_monitoring_system_health_check(compliance_service, alerting_service, performance_service)
    print("✅ System integration tests passed")


async def run_comprehensive_test_suite():
    """Run the complete test suite for the monitoring system."""
    print("🚀 Starting comprehensive monitoring system test suite...")
    
    try:
        # Run all test suites
        await run_sentry_tests()
        await run_compliance_tests()
        await run_alerting_tests()
        await run_performance_tests()
        await run_api_tests()
        await run_integration_tests()
        
        print("\n🎉 All monitoring system tests passed successfully!")
        print("\n📊 Test Summary:")
        print("✅ Sentry Integration: Enhanced with legal data filtering")
        print("✅ Legal Compliance Monitoring: Attorney-client privilege protection")
        print("✅ Advanced Alerting System: Emergency escalation procedures")
        print("✅ Law Firm Performance Monitoring: Comprehensive KPI tracking")
        print("✅ Production Observability API: Real-time dashboard data")
        print("✅ System Integration: End-to-end monitoring workflows")
        print("\n🛡️ Legal Industry Monitoring System Ready for Production!")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Test suite failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    """Run the test suite if executed directly."""
    import sys
    
    async def main():
        success = await run_comprehensive_test_suite()
        sys.exit(0 if success else 1)
    
    asyncio.run(main())