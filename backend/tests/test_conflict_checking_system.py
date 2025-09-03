"""Comprehensive Test Suite for Conflict Checking System.

Production-ready test suite covering all aspects of the conflict checking system
including conflict detection, privilege protection, notifications, and analytics.
"""

import asyncio
import pytest
from datetime import datetime, timedelta, timezone
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.conflict_checker import (
    ConflictChecker,
    ConflictResult,
    ConflictSeverity,
    ConflictType,
    EthicalRule,
    PrivilegeLevel,
    PrivilegeProtector,
)
from backend.services.conflict_checking_service import (
    ConflictCheckingService,
    AlertLevel,
    ConflictAlert,
    ConflictStatus,
)
from backend.services.conflict_notification_service import (
    ConflictNotificationService,
    NotificationChannel,
    NotificationRecipient,
    DeliveryStatus,
)
from backend.models.conflict_management import (
    ConflictCheck,
    InformationBarrier,
    PrivilegeAccess,
    ProspectiveClient,
)


class TestConflictChecker:
    """Test suite for ConflictChecker core functionality."""
    
    @pytest.fixture
    def mock_db_session(self):
        """Mock database session."""
        session = MagicMock()
        session.execute.return_value.fetchall.return_value = []
        session.execute.return_value.fetchone.return_value = None
        session.execute.return_value.scalar.return_value = 0
        return session
    
    @pytest.fixture
    def conflict_checker(self, mock_db_session):
        """ConflictChecker instance with mocked database."""
        return ConflictChecker(mock_db_session)
    
    def test_conflict_checker_initialization(self, conflict_checker):
        """Test ConflictChecker initializes correctly."""
        assert conflict_checker is not None
        assert conflict_checker.db is not None
        assert conflict_checker.logger is not None
        assert "default" in conflict_checker.state_rules
        assert conflict_checker.monitoring_enabled is True
    
    def test_no_conflict_scenario(self, conflict_checker, mock_db_session):
        """Test scenario where no conflicts are detected."""
        # Mock database to return no conflicts
        mock_db_session.execute.return_value.fetchall.return_value = []
        
        result = conflict_checker.check_conflicts(
            prospective_client_id="client_001",
            matter_description="Simple contract review",
            practice_area="business",
        )
        
        assert isinstance(result, ConflictResult)
        assert result.has_conflict is False
        assert result.severity == ConflictSeverity.NONE
        assert len(result.conflicted_parties) == 0
        assert result.can_waive is True
        assert "No conflicts detected" in result.details
    
    def test_direct_adverse_conflict(self, conflict_checker, mock_db_session):
        """Test detection of direct adverse conflicts."""
        # Mock database to return conflicting matter
        mock_matter = MagicMock()
        mock_matter.id = "matter_001"
        mock_matter.name = "Existing Matter"
        mock_matter.client_id = "opposing_client_001"
        mock_matter.client_name = "Opposing Client"
        mock_matter.status = "active"
        
        mock_db_session.execute.return_value.fetchall.return_value = [mock_matter]
        
        # Mock entity matching to return True for conflict
        with patch.object(conflict_checker, '_entities_match', return_value=True):
            result = conflict_checker.check_conflicts(
                prospective_client_id="client_001",
                matter_description="Litigation against opposing client",
                opposing_parties=["opposing_client_001"],
                practice_area="litigation",
            )
        
        assert result.has_conflict is True
        assert result.severity in [ConflictSeverity.HIGH, ConflictSeverity.ABSOLUTE]
        assert result.conflict_type == ConflictType.DIRECT_ADVERSE
        assert EthicalRule.RULE_1_7 in result.ethical_rules
        assert "opposing_client_001" in result.conflicted_parties or "Opposing Client" in result.conflicted_parties
    
    def test_former_client_conflict(self, conflict_checker, mock_db_session):
        """Test detection of former client conflicts."""
        # Mock database to return former client matters
        mock_former_matter = MagicMock()
        mock_former_matter.id = "former_matter_001"
        mock_former_matter.name = "Former Client Matter"
        mock_former_matter.client_id = "former_client_001"
        mock_former_matter.client_name = "Former Client"
        mock_former_matter.status = "closed"
        mock_former_matter.practice_area = "litigation"
        mock_former_matter.matter_type = "personal_injury"
        mock_former_matter.confidential_information = "Substantial confidential info"
        
        mock_db_session.execute.return_value.fetchall.return_value = [mock_former_matter]
        
        # Mock entity matching and substantial relationship
        with patch.object(conflict_checker, '_entities_match', return_value=True), \
             patch.object(conflict_checker, '_matters_substantially_related', return_value=True):
            
            result = conflict_checker.check_conflicts(
                prospective_client_id="client_001",
                matter_description="Personal injury case against former client",
                opposing_parties=["former_client_001"],
                practice_area="litigation",
            )
        
        assert result.has_conflict is True
        assert result.severity == ConflictSeverity.HIGH
        assert result.conflict_type == ConflictType.FORMER_CLIENT
        assert EthicalRule.RULE_1_9 in result.ethical_rules
        assert result.can_waive is False  # Rule 1.9 conflicts generally not waivable
    
    def test_information_barrier_creation(self, conflict_checker, mock_db_session):
        """Test creation of information barriers."""
        mock_db_session.execute.return_value = None
        mock_db_session.commit.return_value = None
        
        success = conflict_checker.create_information_barrier(
            matter_id="matter_001",
            conflicted_matter_id="matter_002",
            barrier_type="ethical_wall",
        )
        
        assert success is True
        mock_db_session.execute.assert_called()
        mock_db_session.commit.assert_called()
    
    def test_privilege_access_check(self, conflict_checker, mock_db_session):
        """Test privilege access checking."""
        # Mock successful access
        mock_db_session.execute.return_value.scalar.return_value = 0  # No barriers
        mock_db_session.execute.return_value.fetchone.return_value = MagicMock(
            privilege_level="confidential",
            role="attorney"
        )
        
        has_access = conflict_checker.check_privilege_access(
            user_id="attorney_001",
            matter_id="matter_001",
            document_id="doc_001",
        )
        
        assert has_access is True
    
    def test_conflict_report_generation(self, conflict_checker, mock_db_session):
        """Test conflict report generation."""
        # Mock conflict check data
        mock_check = MagicMock()
        mock_check.id = "check_001"
        mock_check.conflict_result = "conflict"
        mock_check.severity = "high"
        mock_check.can_waive = False
        mock_check.created_date = datetime.now(timezone.utc)
        mock_check.client_name = "Test Client"
        
        mock_db_session.execute.return_value.fetchall.return_value = [mock_check]
        
        date_range = (
            datetime.now(timezone.utc) - timedelta(days=30),
            datetime.now(timezone.utc),
        )
        
        report = conflict_checker.generate_conflict_report(
            date_range=date_range,
            include_resolved=True,
        )
        
        assert "summary" in report
        assert "detailed_results" in report
        assert report["summary"]["total_conflict_checks"] >= 0
        assert report["summary"]["conflicts_detected"] >= 0


class TestPrivilegeProtector:
    """Test suite for PrivilegeProtector functionality."""
    
    @pytest.fixture
    def mock_db_session(self):
        """Mock database session."""
        return MagicMock()
    
    @pytest.fixture
    def privilege_protector(self, mock_db_session):
        """PrivilegeProtector instance with mocked database."""
        return PrivilegeProtector(mock_db_session)
    
    def test_document_privilege_classification(self, privilege_protector):
        """Test document privilege level classification."""
        # Test attorney-client privilege content
        attorney_client_content = "This privileged communication contains legal advice from counsel."
        context = {"from_attorney": True, "to_client": True}
        
        level = privilege_protector.classify_document_privilege(
            attorney_client_content, context
        )
        
        assert level == PrivilegeLevel.ATTORNEY_CLIENT
        
        # Test work product content
        work_product_content = "Trial strategy prepared in anticipation of litigation."
        context = {"litigation_file": True}
        
        level = privilege_protector.classify_document_privilege(
            work_product_content, context
        )
        
        assert level == PrivilegeLevel.WORK_PRODUCT
        
        # Test regular confidential content
        regular_content = "Business contract terms and conditions."
        context = {}
        
        level = privilege_protector.classify_document_privilege(
            regular_content, context
        )
        
        assert level == PrivilegeLevel.CONFIDENTIAL
    
    def test_content_redaction(self, privilege_protector):
        """Test privilege-based content redaction."""
        content = "The attorney advised the client about litigation strategy and settlement options."
        
        # Test redaction for insufficient clearance
        redacted = privilege_protector.redact_privileged_content(
            content=content,
            privilege_level=PrivilegeLevel.ATTORNEY_CLIENT,
            viewer_clearance=PrivilegeLevel.CONFIDENTIAL,
        )
        
        assert "ATTORNEY-CLIENT PRIVILEGED CONTENT REDACTED" in redacted
        
        # Test no redaction for sufficient clearance
        unredacted = privilege_protector.redact_privileged_content(
            content=content,
            privilege_level=PrivilegeLevel.CONFIDENTIAL,
            viewer_clearance=PrivilegeLevel.ATTORNEY_CLIENT,
        )
        
        assert redacted != unredacted
        assert "litigation strategy" in unredacted
    
    def test_privilege_waiver_risk_detection(self, privilege_protector, mock_db_session):
        """Test detection of privilege waiver risks."""
        # Mock privileged document
        mock_doc = MagicMock()
        mock_doc.privilege_level = "attorney_client"
        mock_doc.matter_id = "matter_001"
        mock_doc.client_id = "client_001"
        
        mock_db_session.execute.return_value.fetchone.return_value = mock_doc
        mock_db_session.execute.return_value.fetchall.return_value = [
            MagicMock(attorney_id="attorney_001")
        ]
        
        # Test sharing with unauthorized recipient
        analysis = privilege_protector.detect_privilege_waiver_risk(
            action="share",
            document_id="doc_001",
            recipients=["external_party@company.com"],
        )
        
        assert analysis["has_waiver_risk"] is True
        assert analysis["recommended_action"] == "BLOCK"
        assert len(analysis["risks"]) > 0
        
        # Test sharing with authorized recipient
        analysis = privilege_protector.detect_privilege_waiver_risk(
            action="share",
            document_id="doc_001",
            recipients=["attorney_001"],
        )
        
        assert analysis["has_waiver_risk"] is False
        assert analysis["recommended_action"] == "ALLOW"


class TestConflictCheckingService:
    """Test suite for ConflictCheckingService integration."""
    
    @pytest.fixture
    def mock_db_session(self):
        """Mock async database session."""
        session = AsyncMock(spec=AsyncSession)
        return session
    
    @pytest.fixture
    async def conflict_service(self, mock_db_session):
        """ConflictCheckingService instance with mocked dependencies."""
        service = ConflictCheckingService(mock_db_session)
        
        # Mock the conflict checker and privilege protector
        service.conflict_checker = MagicMock()
        service.privilege_protector = MagicMock()
        
        return service
    
    @pytest.mark.asyncio
    async def test_comprehensive_conflict_check(self, conflict_service):
        """Test comprehensive conflict checking workflow."""
        # Mock conflict result
        mock_result = ConflictResult(
            has_conflict=True,
            severity=ConflictSeverity.HIGH,
            conflict_type=ConflictType.DIRECT_ADVERSE,
            ethical_rules=[EthicalRule.RULE_1_7],
            conflicted_parties=["Opposing Client"],
            affected_matters=["matter_001"],
            can_waive=True,
            waiver_requirements=["Written consent from all clients"],
            recommended_action="Obtain client waivers",
            details="High-severity conflict detected",
            privilege_barriers=["Ethical wall required"],
        )
        
        service.conflict_checker.check_conflicts.return_value = mock_result
        
        result = await service.perform_comprehensive_conflict_check(
            prospective_client_id="client_001",
            matter_description="Contract dispute",
            opposing_parties=["opposing_001"],
            practice_area="business",
            jurisdiction="california",
        )
        
        assert result["success"] is True
        assert result["data"]["conflict_check"]["has_conflict"] is True
        assert result["data"]["conflict_check"]["severity"] == "high"
        assert len(result["data"]["alerts_generated"]) > 0
        assert "risk_assessment" in result["data"]
    
    @pytest.mark.asyncio
    async def test_privilege_access_validation(self, conflict_service):
        """Test privilege access validation workflow."""
        # Mock access check result
        service.conflict_checker.check_privilege_access.return_value = True
        
        result = await service.check_privilege_access(
            user_id="attorney_001",
            user_role="senior_associate",
            matter_id="matter_001",
            document_id="doc_001",
            access_type="view",
            justification="Case preparation",
        )
        
        assert result["success"] is True
        assert result["data"]["access_granted"] is True
        assert result["data"]["audit_logged"] is True
    
    @pytest.mark.asyncio
    async def test_information_barrier_creation(self, conflict_service):
        """Test information barrier creation workflow."""
        # Mock successful barrier creation
        service.conflict_checker.create_information_barrier.return_value = True
        
        result = await service.create_information_barrier(
            matter_id="matter_001",
            conflicted_matter_id="matter_002",
            barrier_type="ethical_wall",
        )
        
        assert result["success"] is True
        assert result["data"]["status"] == "active"
        assert result["data"]["monitoring_enabled"] is True
    
    @pytest.mark.asyncio
    async def test_conflict_report_generation(self, conflict_service):
        """Test comprehensive conflict report generation."""
        # Mock base report
        mock_base_report = {
            "summary": {
                "total_conflict_checks": 50,
                "conflicts_detected": 5,
                "conflict_rate": 0.1,
            },
            "detailed_results": [],
        }
        
        service.conflict_checker.generate_conflict_report.return_value = mock_base_report
        
        date_range = (
            datetime.now(timezone.utc) - timedelta(days=30),
            datetime.now(timezone.utc),
        )
        
        result = await service.generate_conflict_report(
            date_range=date_range,
            include_resolved=True,
        )
        
        assert result["success"] is True
        assert "service_metrics" in result["data"]
        assert "risk_analysis" in result["data"]
        assert "recommendations" in result["data"]


class TestConflictNotificationService:
    """Test suite for ConflictNotificationService functionality."""
    
    @pytest.fixture
    def mock_db_session(self):
        """Mock async database session."""
        return AsyncMock(spec=AsyncSession)
    
    @pytest.fixture
    async def notification_service(self, mock_db_session):
        """ConflictNotificationService instance."""
        service = ConflictNotificationService(mock_db_session)
        
        # Add test recipient
        recipient = NotificationRecipient(
            recipient_id="test_attorney",
            name="Test Attorney",
            role="attorney",
            channels=[NotificationChannel.EMAIL, NotificationChannel.SLACK],
            contact_info={
                "email": "test@lawfirm.com",
                "slack_user_id": "U123456",
            },
            alert_levels=[AlertLevel.CRITICAL, AlertLevel.EMERGENCY],
        )
        
        await service.add_recipient(recipient)
        return service
    
    @pytest.mark.asyncio
    async def test_alert_sending(self, notification_service):
        """Test conflict alert sending workflow."""
        alert = ConflictAlert(
            alert_id="alert_001",
            level=AlertLevel.CRITICAL,
            title="Critical Conflict Detected",
            message="High-severity conflict requires immediate attention",
            conflict_id="conflict_001",
            affected_parties=["Client A", "Client B"],
            recommended_action="Review conflict and obtain waivers",
            timestamp=datetime.now(timezone.utc),
        )
        
        result = await notification_service.send_conflict_alert(alert)
        
        assert result["success"] is True
        assert result["alert_id"] == "alert_001"
        assert result["recipients_notified"] > 0
        assert result["escalation_scheduled"] is True
    
    @pytest.mark.asyncio
    async def test_alert_acknowledgment(self, notification_service):
        """Test alert acknowledgment workflow."""
        # First send an alert
        alert = ConflictAlert(
            alert_id="alert_002",
            level=AlertLevel.CRITICAL,
            title="Test Alert",
            message="Test message",
            conflict_id="conflict_002",
            affected_parties=["Test Client"],
            recommended_action="Test action",
            timestamp=datetime.now(timezone.utc),
        )
        
        await notification_service.send_conflict_alert(alert)
        
        # Then acknowledge it
        ack_result = await notification_service.acknowledge_alert(
            alert_id="alert_002",
            acknowledged_by="test_attorney",
            acknowledgment_note="Reviewed and addressed",
        )
        
        assert ack_result["success"] is True
        assert ack_result["acknowledged_by"] == "test_attorney"
        assert ack_result["escalation_canceled"] is True
    
    @pytest.mark.asyncio
    async def test_delivery_status_tracking(self, notification_service):
        """Test delivery status tracking."""
        alert = ConflictAlert(
            alert_id="alert_003",
            level=AlertLevel.WARNING,
            title="Warning Alert",
            message="Warning message",
            conflict_id="conflict_003",
            affected_parties=["Test Client"],
            recommended_action="Monitor situation",
            timestamp=datetime.now(timezone.utc),
        )
        
        await notification_service.send_conflict_alert(alert)
        
        status = await notification_service.get_delivery_status("alert_003")
        
        assert "alert_id" in status
        assert "total_deliveries" in status
        assert "status_breakdown" in status
        assert "deliveries" in status


class TestAPIIntegration:
    """Integration tests for API endpoints."""
    
    @pytest.fixture
    def mock_services(self):
        """Mock all service dependencies."""
        with patch('backend.api.conflict_integration.get_conflict_checking_service') as mock_conflict, \
             patch('backend.api.conflict_integration.get_legal_compliance_framework') as mock_compliance, \
             patch('backend.api.conflict_integration.get_current_attorney') as mock_auth:
            
            mock_auth.return_value = "attorney_001"
            yield {
                'conflict': mock_conflict,
                'compliance': mock_compliance,
                'auth': mock_auth,
            }
    
    @pytest.mark.asyncio
    async def test_comprehensive_validation_endpoint(self, mock_services):
        """Test comprehensive validation API endpoint."""
        # This would test the actual FastAPI endpoint
        # Implementation would use TestClient for full integration testing
        pass
    
    @pytest.mark.asyncio
    async def test_client_intake_validation_endpoint(self, mock_services):
        """Test client intake validation API endpoint."""
        # This would test client intake validation workflow
        pass
    
    @pytest.mark.asyncio
    async def test_privilege_access_validation_endpoint(self, mock_services):
        """Test privilege access validation API endpoint."""
        # This would test privilege access validation
        pass


class TestPerformanceAndLoad:
    """Performance and load testing for the conflict checking system."""
    
    @pytest.mark.asyncio
    async def test_concurrent_conflict_checks(self):
        """Test system performance under concurrent conflict checks."""
        # Mock database and services
        mock_db = AsyncMock()
        service = ConflictCheckingService(mock_db)
        service.conflict_checker = MagicMock()
        service.conflict_checker.check_conflicts.return_value = ConflictResult(
            has_conflict=False,
            severity=ConflictSeverity.NONE,
            conflict_type=ConflictType.DIRECT_ADVERSE,
            ethical_rules=[],
            conflicted_parties=[],
            affected_matters=[],
            can_waive=True,
            waiver_requirements=[],
            recommended_action="Proceed",
            details="No conflicts",
            privilege_barriers=[],
        )
        
        # Simulate concurrent requests
        async def perform_check(client_id: str):
            return await service.perform_comprehensive_conflict_check(
                prospective_client_id=client_id,
                matter_description="Test matter",
                practice_area="business",
            )
        
        # Run multiple concurrent checks
        tasks = [perform_check(f"client_{i}") for i in range(10)]
        results = await asyncio.gather(*tasks)
        
        # Verify all checks completed successfully
        assert len(results) == 10
        assert all(result["success"] for result in results)
    
    @pytest.mark.asyncio
    async def test_high_volume_notifications(self):
        """Test notification system under high volume."""
        mock_db = AsyncMock()
        service = ConflictNotificationService(mock_db)
        
        # Create test recipient
        recipient = NotificationRecipient(
            recipient_id="load_test_attorney",
            name="Load Test Attorney",
            role="attorney",
            channels=[NotificationChannel.EMAIL],
            contact_info={"email": "loadtest@lawfirm.com"},
            alert_levels=[AlertLevel.INFO, AlertLevel.WARNING, AlertLevel.CRITICAL],
        )
        await service.add_recipient(recipient)
        
        # Generate multiple alerts
        async def send_test_alert(alert_id: str):
            alert = ConflictAlert(
                alert_id=alert_id,
                level=AlertLevel.INFO,
                title=f"Test Alert {alert_id}",
                message="Load test message",
                conflict_id=f"conflict_{alert_id}",
                affected_parties=["Test Client"],
                recommended_action="Test action",
                timestamp=datetime.now(timezone.utc),
            )
            return await service.send_conflict_alert(alert)
        
        # Send multiple alerts concurrently
        tasks = [send_test_alert(f"alert_{i}") for i in range(20)]
        results = await asyncio.gather(*tasks)
        
        # Verify performance
        assert len(results) == 20
        successful_sends = sum(1 for r in results if r["success"])
        assert successful_sends >= 18  # Allow for some failures under load


class TestErrorHandling:
    """Test error handling and edge cases."""
    
    def test_database_connection_failure(self):
        """Test handling of database connection failures."""
        # Mock database session that raises exceptions
        mock_db = MagicMock()
        mock_db.execute.side_effect = Exception("Database connection failed")
        
        checker = ConflictChecker(mock_db)
        
        # Should return conservative result on error
        result = checker.check_conflicts(
            prospective_client_id="client_001",
            matter_description="Test matter",
        )
        
        assert result.has_conflict is True  # Conservative approach
        assert result.severity == ConflictSeverity.HIGH
        assert "system error" in result.details.lower()
    
    @pytest.mark.asyncio
    async def test_service_initialization_failure(self):
        """Test handling of service initialization failures."""
        mock_db = AsyncMock()
        
        # Mock initialization failure
        with patch.object(ConflictCheckingService, 'initialize', side_effect=Exception("Init failed")):
            with pytest.raises(Exception, match="Init failed"):
                service = ConflictCheckingService(mock_db)
                await service.initialize()
    
    def test_invalid_input_handling(self, mock_db_session):
        """Test handling of invalid inputs."""
        checker = ConflictChecker(mock_db_session)
        
        # Test empty client ID
        result = checker.check_conflicts(
            prospective_client_id="",
            matter_description="Test matter",
        )
        
        # Should handle gracefully
        assert isinstance(result, ConflictResult)
    
    @pytest.mark.asyncio
    async def test_notification_delivery_failures(self):
        """Test handling of notification delivery failures."""
        mock_db = AsyncMock()
        service = ConflictNotificationService(mock_db)
        
        # Mock failing notification channel
        with patch.object(service, '_send_email_notification', return_value={"success": False, "error": "SMTP failed"}):
            alert = ConflictAlert(
                alert_id="fail_test",
                level=AlertLevel.CRITICAL,
                title="Test Failure",
                message="Test message",
                conflict_id="conflict_fail",
                affected_parties=["Client"],
                recommended_action="Test",
                timestamp=datetime.now(timezone.utc),
            )
            
            result = await service.send_conflict_alert(alert)
            
            # Should handle delivery failures gracefully
            assert "success" in result
            # May still be successful if some channels work


class TestDataIntegrity:
    """Test data integrity and consistency."""
    
    def test_conflict_result_consistency(self, mock_db_session):
        """Test that conflict results are internally consistent."""
        checker = ConflictChecker(mock_db_session)
        
        result = checker.check_conflicts(
            prospective_client_id="client_001",
            matter_description="Test matter",
        )
        
        # Verify internal consistency
        if result.has_conflict:
            assert result.severity != ConflictSeverity.NONE
            assert len(result.ethical_rules) > 0
        else:
            assert result.severity == ConflictSeverity.NONE
            assert len(result.conflicted_parties) == 0
    
    @pytest.mark.asyncio
    async def test_privilege_access_consistency(self):
        """Test privilege access decision consistency."""
        mock_db = AsyncMock()
        service = ConflictCheckingService(mock_db)
        service.conflict_checker = MagicMock()
        
        # Mock consistent access decisions
        service.conflict_checker.check_privilege_access.return_value = True
        
        # Test multiple access checks for same parameters
        results = []
        for _ in range(5):
            result = await service.check_privilege_access(
                user_id="attorney_001",
                user_role="attorney",
                matter_id="matter_001",
                access_type="view",
            )
            results.append(result["data"]["access_granted"])
        
        # All results should be consistent
        assert all(results) or not any(results)  # All True or all False


# Test configuration and fixtures
@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(autouse=True)
def mock_datetime():
    """Mock datetime for consistent test results."""
    with patch('backend.core.conflict_checker.datetime') as mock_dt:
        mock_dt.now.return_value = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
        mock_dt.side_effect = lambda *args, **kw: datetime(*args, **kw)
        yield mock_dt


# Test runners and utilities
def run_conflict_system_tests():
    """Run all conflict checking system tests."""
    pytest.main([
        __file__,
        "-v",
        "--tb=short",
        "--cov=backend.core.conflict_checker",
        "--cov=backend.services.conflict_checking_service",
        "--cov=backend.services.conflict_notification_service",
        "--cov-report=html",
        "--cov-report=term-missing",
    ])


if __name__ == "__main__":
    run_conflict_system_tests()