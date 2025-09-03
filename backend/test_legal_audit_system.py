"""Test suite for the legal industry audit logging system.

This test suite validates:
- Legal audit logging functionality
- Attorney-client privilege protection
- HIPAA compliance for medical malpractice cases
- State bar association requirements
- Trust account transaction logging
- Cryptographic integrity verification
- Performance under load
- Compliance reporting
"""

import asyncio
import sys
import time
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

# Test imports
from core.audit_logging import (
    DataClassification,
    LegalAuditEventType,
    LegalAuditSeverity,
    LegalComplianceFramework,
    PrivilegeLevel,
    legal_audit_logger,
)
from middleware.audit_middleware import LegalAuditMiddleware


class TestLegalAuditSystem:
    """Test suite for legal audit logging system."""

    @pytest.fixture(autouse=True)
    async def setup(self):
        """Set up test environment."""
        # Initialize audit logger for testing
        try:
            await legal_audit_logger.initialize()
            print("✅ Legal audit logger initialized for testing")
        except Exception as e:
            print(f"⚠️ Audit logger initialization failed (using mock): {e}")
            # Continue with mock/testing mode

    async def test_attorney_client_privilege_logging(self):
        """Test attorney-client privilege access logging."""
        print("\n🔒 Testing Attorney-Client Privilege Logging...")

        # Test privileged document access
        user_id = uuid4()
        client_id = uuid4()
        matter_id = uuid4()

        event = await legal_audit_logger.log_attorney_client_privilege_access(
            user_id=user_id,
            client_id=client_id,
            matter_id=matter_id,
            document_id="privileged_doc_001",
            privilege_level=PrivilegeLevel.HIGHLY_CONFIDENTIAL,
            access_reason="Case strategy review",
            ethical_wall_applied=True,
            conflict_check_performed=True,
        )

        assert event.event_type == LegalAuditEventType.PRIVILEGE_ACCESS
        assert event.privilege_level == PrivilegeLevel.HIGHLY_CONFIDENTIAL
        assert (
            event.compliance_framework
            == LegalComplianceFramework.ATTORNEY_CLIENT_PRIVILEGE
        )
        assert event.ethical_wall_applied is True
        assert event.conflict_check_performed is True
        assert event.data_classification == DataClassification.PRIVILEGED

        print("✅ Attorney-client privilege logging working correctly")

    async def test_hipaa_phi_access_logging(self):
        """Test HIPAA PHI access logging for medical malpractice."""
        print("\n🏥 Testing HIPAA PHI Access Logging...")

        user_id = uuid4()
        patient_client_id = uuid4()

        event = await legal_audit_logger.log_hipaa_phi_access(
            user_id=user_id,
            patient_client_id=patient_client_id,
            phi_type="medical_records",
            purpose="Medical malpractice case preparation",
            client_consent_verified=True,
        )

        assert event.event_type == LegalAuditEventType.PHI_ACCESS
        assert event.compliance_framework == LegalComplianceFramework.HIPAA
        assert event.data_classification == DataClassification.PHI
        assert event.client_consent_verified is True
        assert "HIPAA Privacy Rule" in event.regulatory_requirement

        print("✅ HIPAA PHI access logging working correctly")

    async def test_trust_account_transaction_logging(self):
        """Test trust account transaction logging."""
        print("\n💰 Testing Trust Account Transaction Logging...")

        user_id = uuid4()
        client_id = uuid4()

        event = await legal_audit_logger.log_trust_account_transaction(
            user_id=user_id,
            client_id=client_id,
            transaction_type="deposit",
            amount=5000.00,
            trust_account_id="TA001",
            transaction_id="TXN123456",
            purpose="Client retainer deposit",
        )

        assert event.event_type == LegalAuditEventType.TRUST_DEPOSIT
        assert (
            event.compliance_framework == LegalComplianceFramework.TRUST_ACCOUNT_RULES
        )
        assert event.data_classification == DataClassification.RESTRICTED
        assert event.severity == LegalAuditSeverity.HIGH
        assert "$5000.00" in event.action

        print("✅ Trust account transaction logging working correctly")

    async def test_audit_event_integrity(self):
        """Test cryptographic integrity verification."""
        print("\n🔐 Testing Cryptographic Integrity...")

        user_id = uuid4()

        # Create two events to test hash chaining
        event1 = await legal_audit_logger.log_legal_event(
            event_type=LegalAuditEventType.ATTORNEY_LOGIN,
            action="Attorney login",
            description="Attorney logged into system",
            compliance_framework=LegalComplianceFramework.STATE_BAR,
            user_id=user_id,
        )

        event2 = await legal_audit_logger.log_legal_event(
            event_type=LegalAuditEventType.CLIENT_DATA_ACCESS,
            action="Client data access",
            description="Accessed client information",
            compliance_framework=LegalComplianceFramework.STATE_BAR,
            user_id=user_id,
        )

        # Verify hash integrity
        assert event1.event_hash is not None
        assert event2.event_hash is not None
        assert event1.digital_signature is not None
        assert event2.digital_signature is not None

        # Verify hash chaining (event2 should reference event1's hash)
        assert event2.previous_event_hash == event1.event_hash

        print("✅ Cryptographic integrity verification working correctly")

    async def test_compliance_report_generation(self):
        """Test compliance report generation."""
        print("\n📊 Testing Compliance Report Generation...")

        law_firm_id = uuid4()
        start_date = datetime.now(UTC) - timedelta(days=30)
        end_date = datetime.now(UTC)

        # Generate some audit events first
        await legal_audit_logger.log_legal_event(
            event_type=LegalAuditEventType.PRIVILEGE_ACCESS,
            action="Test privileged access",
            description="Test event for compliance report",
            compliance_framework=LegalComplianceFramework.ATTORNEY_CLIENT_PRIVILEGE,
            law_firm_id=law_firm_id,
            severity=LegalAuditSeverity.HIGH,
        )

        # Generate compliance report
        report = await legal_audit_logger.generate_compliance_report(
            law_firm_id=law_firm_id,
            compliance_framework=LegalComplianceFramework.ATTORNEY_CLIENT_PRIVILEGE,
            start_date=start_date,
            end_date=end_date,
            include_remediation_recommendations=True,
        )

        assert report["law_firm_id"] == str(law_firm_id)
        assert report["compliance_framework"] == "attorney_client_privilege"
        assert "summary" in report
        assert "compliance_score" in report["summary"]
        assert "remediation_recommendations" in report

        print("✅ Compliance report generation working correctly")

    async def test_audit_search_functionality(self):
        """Test audit event search and filtering."""
        print("\n🔍 Testing Audit Search Functionality...")

        law_firm_id = uuid4()
        user_id = uuid4()
        client_id = uuid4()

        # Create test events
        await legal_audit_logger.log_legal_event(
            event_type=LegalAuditEventType.PHI_ACCESS,
            action="Test PHI access",
            description="Test HIPAA event",
            compliance_framework=LegalComplianceFramework.HIPAA,
            law_firm_id=law_firm_id,
            user_id=user_id,
            client_id=client_id,
            severity=LegalAuditSeverity.HIGH,
        )

        # Search for events
        events = await legal_audit_logger.search_legal_audit_events(
            law_firm_id=law_firm_id,
            user_id=user_id,
            event_types=[LegalAuditEventType.PHI_ACCESS],
            compliance_frameworks=[LegalComplianceFramework.HIPAA],
            severity_levels=[LegalAuditSeverity.HIGH],
            limit=10,
        )

        assert len(events) >= 1
        found_event = next((e for e in events if e.client_id == client_id), None)
        assert found_event is not None
        assert found_event.event_type == LegalAuditEventType.PHI_ACCESS
        assert found_event.compliance_framework == LegalComplianceFramework.HIPAA

        print("✅ Audit search functionality working correctly")

    async def test_performance_under_load(self):
        """Test audit system performance under load."""
        print("\n⚡ Testing Performance Under Load...")

        start_time = time.time()
        num_events = 100

        # Create multiple audit events concurrently
        tasks = []
        for i in range(num_events):
            task = legal_audit_logger.log_legal_event(
                event_type=LegalAuditEventType.CLIENT_DATA_ACCESS,
                action=f"Performance test event {i}",
                description=f"Load testing event number {i}",
                compliance_framework=LegalComplianceFramework.STATE_BAR,
                user_id=uuid4(),
            )
            tasks.append(task)

        # Wait for all events to be logged
        events = await asyncio.gather(*tasks)

        end_time = time.time()
        duration = end_time - start_time
        events_per_second = num_events / duration

        assert len(events) == num_events
        assert all(event.event_hash is not None for event in events)

        print("✅ Performance test completed:")
        print(f"   - {num_events} events logged in {duration:.2f} seconds")
        print(f"   - {events_per_second:.1f} events per second")
        print(f"   - Average time per event: {(duration / num_events) * 1000:.2f}ms")

    async def test_retention_policy_compliance(self):
        """Test retention policy implementation."""
        print("\n⏰ Testing Retention Policy Compliance...")

        # Test different severity levels have appropriate retention
        test_cases = [
            (LegalAuditSeverity.INFO, 90),
            (LegalAuditSeverity.HIGH, 2555),  # 7 years
            (LegalAuditSeverity.CRITICAL, 3650),  # 10 years
            (LegalAuditSeverity.REGULATORY, 3650),  # 10 years
        ]

        for severity, expected_days in test_cases:
            event = await legal_audit_logger.log_legal_event(
                event_type=LegalAuditEventType.CLIENT_DATA_ACCESS,
                action=f"Retention test for {severity.value}",
                description=f"Testing retention policy for {severity.value} events",
                compliance_framework=LegalComplianceFramework.STATE_BAR,
                severity=severity,
            )

            assert event.retention_period_days == expected_days

        print("✅ Retention policy compliance working correctly")

    async def test_sensitive_data_sanitization(self):
        """Test sensitive data sanitization and encryption."""
        print("\n🔒 Testing Sensitive Data Sanitization...")

        # Test with sensitive metadata
        sensitive_metadata = {
            "client_ssn": "123-45-6789",
            "settlement_amount": "$500,000",
            "attorney_notes": "Confidential case strategy",
            "trust_account_number": "TA-987654321",
            "regular_field": "This should not be redacted",
        }

        event = await legal_audit_logger.log_legal_event(
            event_type=LegalAuditEventType.PRIVILEGE_ACCESS,
            action="Sensitive data test",
            description="Testing data sanitization",
            compliance_framework=LegalComplianceFramework.ATTORNEY_CLIENT_PRIVILEGE,
            metadata=sensitive_metadata,
        )

        # Check that sensitive fields were sanitized
        sanitized_metadata = event.event_metadata
        assert sanitized_metadata["client_ssn"] == "[REDACTED]"
        assert sanitized_metadata["trust_account_number"] == "[REDACTED]"
        assert sanitized_metadata["regular_field"] == "This should not be redacted"

        print("✅ Sensitive data sanitization working correctly")

    def test_middleware_initialization(self):
        """Test audit middleware initialization."""
        print("\n🔧 Testing Middleware Initialization...")

        # Create middleware instance
        middleware = LegalAuditMiddleware(None, enable_detailed_logging=True)

        # Check configuration
        assert middleware.enable_detailed_logging is True
        assert len(middleware.sensitive_endpoints) > 0
        assert "/api/v1/documents/privileged" in middleware.sensitive_endpoints
        assert "/api/v1/medical/records" in middleware.sensitive_endpoints
        assert "/api/v1/trust/accounts" in middleware.sensitive_endpoints

        print("✅ Middleware initialization working correctly")

    async def run_all_tests(self):
        """Run all audit system tests."""
        print("🧪 Starting Legal Audit System Test Suite")
        print("=" * 60)

        test_methods = [
            self.test_attorney_client_privilege_logging,
            self.test_hipaa_phi_access_logging,
            self.test_trust_account_transaction_logging,
            self.test_audit_event_integrity,
            self.test_compliance_report_generation,
            self.test_audit_search_functionality,
            self.test_performance_under_load,
            self.test_retention_policy_compliance,
            self.test_sensitive_data_sanitization,
        ]

        passed_tests = 0
        failed_tests = 0

        for test_method in test_methods:
            try:
                await test_method()
                passed_tests += 1
            except Exception as e:
                print(f"❌ {test_method.__name__} failed: {e}")
                failed_tests += 1

        # Run synchronous tests
        try:
            self.test_middleware_initialization()
            passed_tests += 1
        except Exception as e:
            print(f"❌ test_middleware_initialization failed: {e}")
            failed_tests += 1

        print("\n" + "=" * 60)
        print("🏁 Test Suite Summary:")
        print(f"   ✅ Passed: {passed_tests}")
        print(f"   ❌ Failed: {failed_tests}")
        print(
            f"   📊 Success Rate: {(passed_tests / (passed_tests + failed_tests)) * 100:.1f}%",
        )

        if failed_tests == 0:
            print("\n🎉 All tests passed! Legal audit system is ready for production.")
        else:
            print(f"\n⚠️ {failed_tests} test(s) failed. Please review and fix issues.")

        return failed_tests == 0


async def main():
    """Main test runner."""
    test_suite = TestLegalAuditSystem()
    await test_suite.setup()
    success = await test_suite.run_all_tests()
    return success


if __name__ == "__main__":
    # Run the test suite
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
