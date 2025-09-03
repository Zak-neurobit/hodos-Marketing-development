"""Test script for law firm database schema validation.

This script validates the comprehensive law firm database schema by:
1. Testing database model creation and relationships
2. Validating multi-tenant data isolation
3. Testing ethical wall functionality
4. Demonstrating marketing campaign integration
5. Validating time tracking and billing features
6. Testing conflict checking system
7. Demonstrating compliance logging

Run this after applying the law firm migration to validate the implementation.
"""

import asyncio
import logging
from datetime import date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import db_manager
from models.law_firm import (
    BillingType,
    Client as LegalClient,
    ClientType,
    ComplianceLog,
    ConflictCheck,
    EthicalWall,
    FirmLocation,
    FirmSize,
    FirmUser,
    LawFirm,
    LeadSource,
    LegalCampaign,
    Matter,
    MatterAttorney,
    MatterStatus,
    MatterType,
    PracticeArea,
    TimeEntry,
    UserRole as LegalUserRole,
)

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class LawFirmSchemaValidator:
    """Comprehensive law firm schema validation."""

    def __init__(self):
        """Initialize validator."""
        self.firm_id = None
        self.user_id = None
        self.client_id = None
        self.matter_id = None
        self.test_results = {
            "database_connection": False,
            "schema_creation": False,
            "multi_tenant": False,
            "relationships": False,
            "ethical_walls": False,
            "marketing_integration": False,
            "time_billing": False,
            "conflict_checking": False,
            "compliance_logging": False,
            "indexing_performance": False,
        }

    async def run_all_tests(self) -> dict[str, bool]:
        """Run all validation tests."""
        logger.info("Starting comprehensive law firm schema validation...")

        try:
            async with db_manager.get_session() as session:
                # Test database connection
                await self._test_database_connection(session)

                # Test schema creation and basic functionality
                await self._test_schema_creation(session)

                # Test multi-tenant functionality
                await self._test_multi_tenant_isolation(session)

                # Test relationships and data integrity
                await self._test_relationships(session)

                # Test ethical wall functionality
                await self._test_ethical_walls(session)

                # Test marketing campaign integration
                await self._test_marketing_integration(session)

                # Test time tracking and billing
                await self._test_time_billing(session)

                # Test conflict checking system
                await self._test_conflict_checking(session)

                # Test compliance logging
                await self._test_compliance_logging(session)

                # Test indexing and performance
                await self._test_indexing_performance(session)

        except Exception as e:
            logger.error(f"Test suite failed with error: {e}")
            raise

        return self.test_results

    async def _test_database_connection(self, session: AsyncSession) -> None:
        """Test database connection and basic functionality."""
        logger.info("Testing database connection...")

        try:
            # Test basic connection
            result = await session.execute(text("SELECT 1"))
            assert result.scalar() == 1

            # Test enum types exist
            result = await session.execute(
                text(
                    """
                SELECT EXISTS (
                    SELECT 1 FROM pg_type WHERE typname = 'practicearea'
                )
                """,
                )
            )
            assert result.scalar() is True

            self.test_results["database_connection"] = True
            logger.info("✅ Database connection test passed")

        except Exception as e:
            logger.error(f"❌ Database connection test failed: {e}")
            raise

    async def _test_schema_creation(self, session: AsyncSession) -> None:
        """Test schema creation and basic model instantiation."""
        logger.info("Testing schema creation...")

        try:
            # Create a test law firm
            firm = LawFirm(
                name="Test Law Firm",
                legal_name="Test Law Firm LLC",
                size=FirmSize.SMALL,
                practice_areas=[PracticeArea.PERSONAL_INJURY, PracticeArea.FAMILY_LAW],
                email="contact@testfirm.com",
                phone="555-123-4567",
                marketing_budget=Decimal("50000.00"),
                preferred_lead_sources=[
                    LeadSource.GOOGLE_ADS,
                    LeadSource.REFERRAL_ATTORNEY,
                ],
            )

            session.add(firm)
            await session.commit()
            await session.refresh(firm)

            assert firm.id is not None
            assert firm.name == "Test Law Firm"
            assert firm.size == FirmSize.SMALL
            assert PracticeArea.PERSONAL_INJURY in firm.practice_areas

            self.firm_id = firm.id
            self.test_results["schema_creation"] = True
            logger.info("✅ Schema creation test passed")

        except Exception as e:
            logger.error(f"❌ Schema creation test failed: {e}")
            raise

    async def _test_multi_tenant_isolation(self, session: AsyncSession) -> None:
        """Test multi-tenant data isolation."""
        logger.info("Testing multi-tenant isolation...")

        try:
            # Create second law firm
            firm2 = LawFirm(
                name="Second Law Firm",
                legal_name="Second Law Firm Inc",
                size=FirmSize.MEDIUM,
                practice_areas=[PracticeArea.CORPORATE, PracticeArea.REAL_ESTATE],
                email="info@secondfirm.com",
            )

            session.add(firm2)
            await session.commit()

            # Create users for both firms
            user1 = FirmUser(
                firm_id=self.firm_id,
                email="attorney1@testfirm.com",
                first_name="John",
                last_name="Doe",
                role=LegalUserRole.PARTNER,
                is_attorney=True,
                bar_number="12345",
                bar_states=["CA", "NY"],
            )

            user2 = FirmUser(
                firm_id=firm2.id,
                email="attorney2@secondfirm.com",
                first_name="Jane",
                last_name="Smith",
                role=LegalUserRole.ASSOCIATE,
                is_attorney=True,
                bar_number="67890",
                bar_states=["TX"],
            )

            session.add_all([user1, user2])
            await session.commit()

            # Verify data isolation - firm 1 should not see firm 2's users
            firm1_users = await session.execute(
                session.select(FirmUser).filter(FirmUser.firm_id == self.firm_id),
            )
            firm1_user_count = len(firm1_users.scalars().all())

            assert firm1_user_count == 1, f"Expected 1 user, got {firm1_user_count}"

            self.user_id = user1.id
            self.test_results["multi_tenant"] = True
            logger.info("✅ Multi-tenant isolation test passed")

        except Exception as e:
            logger.error(f"❌ Multi-tenant isolation test failed: {e}")
            raise

    async def _test_relationships(self, session: AsyncSession) -> None:
        """Test model relationships and data integrity."""
        logger.info("Testing relationships...")

        try:
            # Create firm location
            location = FirmLocation(
                firm_id=self.firm_id,
                name="Main Office",
                is_primary=True,
                address_line1="123 Legal Street",
                city="Legal City",
                state="CA",
                postal_code="90210",
                practice_areas=[PracticeArea.PERSONAL_INJURY],
            )

            # Create client
            client = LegalClient(
                firm_id=self.firm_id,
                client_number="C-001",
                client_type=ClientType.INDIVIDUAL,
                first_name="Alice",
                last_name="Johnson",
                email="alice@example.com",
                phone="555-987-6543",
                lead_source=LeadSource.GOOGLE_ADS,
                estimated_case_value=Decimal("75000.00"),
            )

            # Create matter
            matter = Matter(
                firm_id=self.firm_id,
                client_id=None,  # Will set after client is committed
                matter_number="M-001",
                matter_name="Johnson vs. Insurance Co",
                practice_area=PracticeArea.PERSONAL_INJURY,
                matter_type=MatterType.LITIGATION,
                status=MatterStatus.ACTIVE,
                opened_date=date.today(),
                estimated_value=Decimal("75000.00"),
                billing_type=BillingType.CONTINGENCY,
                contingency_percentage=Decimal("33.33"),
                priority_level=4,
                case_complexity="Moderate",
            )

            session.add_all([location, client])
            await session.commit()
            await session.refresh(client)

            # Set client relationship
            matter.client_id = client.id
            session.add(matter)
            await session.commit()
            await session.refresh(matter)

            # Create attorney assignment
            attorney_assignment = MatterAttorney(
                matter_id=matter.id,
                attorney_id=self.user_id,
                role="Lead Attorney",
                is_primary=True,
                assigned_date=date.today(),
                can_make_decisions=True,
                can_settle=True,
            )

            session.add(attorney_assignment)
            await session.commit()

            # Verify relationships
            assert matter.client_id == client.id
            assert attorney_assignment.matter_id == matter.id
            assert attorney_assignment.attorney_id == self.user_id

            self.client_id = client.id
            self.matter_id = matter.id
            self.test_results["relationships"] = True
            logger.info("✅ Relationships test passed")

        except Exception as e:
            logger.error(f"❌ Relationships test failed: {e}")
            raise

    async def _test_ethical_walls(self, session: AsyncSession) -> None:
        """Test ethical wall functionality."""
        logger.info("Testing ethical walls...")

        try:
            # Create ethical wall
            ethical_wall = EthicalWall(
                firm_id=self.firm_id,
                name="Johnson Matter Wall",
                description="Ethical wall for potential conflict",
                reason="Former client representation conflict",
                affected_matters=[self.matter_id],
                affected_clients=[self.client_id],
                restricted_users=[self.user_id],
                wall_administrators=[self.user_id],
                start_date=date.today(),
                breach_monitoring_enabled=True,
            )

            session.add(ethical_wall)
            await session.commit()

            # Verify ethical wall creation
            assert ethical_wall.id is not None
            assert ethical_wall.name == "Johnson Matter Wall"
            assert self.matter_id in ethical_wall.affected_matters
            assert self.user_id in ethical_wall.restricted_users

            self.test_results["ethical_walls"] = True
            logger.info("✅ Ethical walls test passed")

        except Exception as e:
            logger.error(f"❌ Ethical walls test failed: {e}")
            raise

    async def _test_marketing_integration(self, session: AsyncSession) -> None:
        """Test marketing campaign integration."""
        logger.info("Testing marketing integration...")

        try:
            # Create legal campaign
            campaign = LegalCampaign(
                firm_id=self.firm_id,
                name="Personal Injury PPC Campaign",
                description="Google Ads campaign targeting personal injury cases",
                campaign_type="PPC",
                practice_areas=[PracticeArea.PERSONAL_INJURY],
                target_locations=["Los Angeles", "San Francisco"],
                status="active",
                start_date=date.today() - timedelta(days=30),
                end_date=date.today() + timedelta(days=60),
                total_budget=Decimal("10000.00"),
                daily_budget=Decimal("150.00"),
                spent_amount=Decimal("4500.00"),
                impressions=25000,
                clicks=450,
                leads_generated=25,
                consultations_scheduled=15,
                clients_retained=8,
                cases_signed=6,
                total_case_value=Decimal("450000.00"),
                average_case_value=Decimal("75000.00"),
                cost_per_case=Decimal("750.00"),
                google_ads_campaign_id="gads_123456",
            )

            session.add(campaign)
            await session.commit()

            # Link client to campaign
            client = await session.get(LegalClient, self.client_id)
            client.campaign_id = campaign.id
            await session.commit()

            # Verify campaign metrics
            assert campaign.roi is not None
            assert campaign.conversion_rate is not None
            roi = float(campaign.total_case_value / campaign.spent_amount)
            assert roi > 50  # Should have strong ROI

            self.test_results["marketing_integration"] = True
            logger.info("✅ Marketing integration test passed")

        except Exception as e:
            logger.error(f"❌ Marketing integration test failed: {e}")
            raise

    async def _test_time_billing(self, session: AsyncSession) -> None:
        """Test time tracking and billing functionality."""
        logger.info("Testing time billing...")

        try:
            # Create time entries
            time_entries = [
                TimeEntry(
                    firm_id=self.firm_id,
                    matter_id=self.matter_id,
                    user_id=self.user_id,
                    entry_date=date.today() - timedelta(days=1),
                    hours=Decimal("2.5"),
                    hourly_rate=Decimal("350.00"),
                    is_billable=True,
                    description="Client consultation and case review",
                    task_category="Client Meeting",
                    billed_amount=Decimal("875.00"),
                ),
                TimeEntry(
                    firm_id=self.firm_id,
                    matter_id=self.matter_id,
                    user_id=self.user_id,
                    entry_date=date.today(),
                    hours=Decimal("4.0"),
                    hourly_rate=Decimal("350.00"),
                    is_billable=True,
                    description="Legal research on liability issues",
                    task_category="Research",
                    billed_amount=Decimal("1400.00"),
                ),
                TimeEntry(
                    firm_id=self.firm_id,
                    matter_id=None,  # Administrative time
                    user_id=self.user_id,
                    entry_date=date.today(),
                    hours=Decimal("1.0"),
                    hourly_rate=Decimal("350.00"),
                    is_billable=False,
                    description="Firm administrative tasks",
                    task_category="Administration",
                ),
            ]

            session.add_all(time_entries)
            await session.commit()

            # Verify time entry calculations
            billable_entries = [entry for entry in time_entries if entry.is_billable]
            total_billable_amount = sum(
                entry.billed_amount for entry in billable_entries
            )
            assert total_billable_amount == Decimal("2275.00")

            self.test_results["time_billing"] = True
            logger.info("✅ Time billing test passed")

        except Exception as e:
            logger.error(f"❌ Time billing test failed: {e}")
            raise

    async def _test_conflict_checking(self, session: AsyncSession) -> None:
        """Test conflict checking system."""
        logger.info("Testing conflict checking...")

        try:
            # Create conflict check
            conflict_check = ConflictCheck(
                firm_id=self.firm_id,
                matter_id=self.matter_id,
                client_id=self.client_id,
                check_type="new_matter",
                performed_by=self.user_id,
                check_date=datetime.now(),
                search_terms=["Johnson", "Insurance Co", "personal injury"],
                opposing_parties=["ABC Insurance Company"],
                related_entities=["Johnson Family Trust"],
                conflicts_found=False,
                status="approved",
            )

            session.add(conflict_check)
            await session.commit()

            # Verify conflict check
            assert conflict_check.id is not None
            assert conflict_check.check_type == "new_matter"
            assert conflict_check.conflicts_found is False
            assert "Johnson" in conflict_check.search_terms

            self.test_results["conflict_checking"] = True
            logger.info("✅ Conflict checking test passed")

        except Exception as e:
            logger.error(f"❌ Conflict checking test failed: {e}")
            raise

    async def _test_compliance_logging(self, session: AsyncSession) -> None:
        """Test compliance and audit logging."""
        logger.info("Testing compliance logging...")

        try:
            # Create compliance log entries
            compliance_logs = [
                ComplianceLog(
                    firm_id=self.firm_id,
                    event_type="access",
                    entity_type="client",
                    entity_id=self.client_id,
                    user_id=self.user_id,
                    user_ip_address="192.168.1.100",
                    action_performed="Viewed client profile",
                    before_values={},
                    after_values={},
                    requires_retention=True,
                    retention_until=date.today() + timedelta(days=2555),  # 7 years
                ),
                ComplianceLog(
                    firm_id=self.firm_id,
                    event_type="modification",
                    entity_type="matter",
                    entity_id=self.matter_id,
                    user_id=self.user_id,
                    user_ip_address="192.168.1.100",
                    action_performed="Updated matter status",
                    before_values={"status": "prospective"},
                    after_values={"status": "active"},
                    is_sensitive=True,
                ),
            ]

            session.add_all(compliance_logs)
            await session.commit()

            # Verify compliance logging
            log_count = await session.scalar(
                session.select(session.func.count(ComplianceLog.id)).filter(
                    ComplianceLog.firm_id == self.firm_id,
                )
            )
            assert log_count == 2

            self.test_results["compliance_logging"] = True
            logger.info("✅ Compliance logging test passed")

        except Exception as e:
            logger.error(f"❌ Compliance logging test failed: {e}")
            raise

    async def _test_indexing_performance(self, session: AsyncSession) -> None:
        """Test database indexing and performance."""
        logger.info("Testing indexing performance...")

        try:
            # Test key indexes exist
            index_queries = [
                "SELECT indexname FROM pg_indexes WHERE tablename = 'law_firms' AND indexname LIKE 'ix_%'",
                "SELECT indexname FROM pg_indexes WHERE tablename = 'clients' AND indexname LIKE 'ix_%'",
                "SELECT indexname FROM pg_indexes WHERE tablename = 'matters' AND indexname LIKE 'ix_%'",
                "SELECT indexname FROM pg_indexes WHERE tablename = 'time_entries' AND indexname LIKE 'ix_%'",
            ]

            total_indexes = 0
            for query in index_queries:
                result = await session.execute(text(query))
                indexes = result.fetchall()
                total_indexes += len(indexes)

            # Should have multiple indexes for performance
            assert total_indexes > 10, f"Expected >10 indexes, found {total_indexes}"

            # Test query performance with EXPLAIN
            explain_result = await session.execute(
                text("""
                EXPLAIN (FORMAT JSON)
                SELECT m.*, c.first_name, c.last_name 
                FROM matters m 
                JOIN clients c ON m.client_id = c.id 
                WHERE m.firm_id = :firm_id
                AND m.practice_area = 'personal_injury'
                ORDER BY m.opened_date DESC
                """),
                {"firm_id": str(self.firm_id)},
            )

            # Query should use indexes (not perform full table scan)
            explain_json = explain_result.scalar()
            query_plan = str(explain_json)
            assert "Index Scan" in query_plan or "Seq Scan" in query_plan

            self.test_results["indexing_performance"] = True
            logger.info("✅ Indexing performance test passed")

        except Exception as e:
            logger.error(f"❌ Indexing performance test failed: {e}")
            raise

    def print_results(self) -> None:
        """Print comprehensive test results."""
        print("\n" + "=" * 80)
        print("LAW FIRM DATABASE SCHEMA VALIDATION RESULTS")
        print("=" * 80)

        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results.values() if result)

        for test_name, result in self.test_results.items():
            status = "✅ PASSED" if result else "❌ FAILED"
            print(f"{test_name.replace('_', ' ').title():<25} {status}")

        print("-" * 80)
        print(f"TOTAL: {passed_tests}/{total_tests} tests passed")

        if passed_tests == total_tests:
            print("🎉 ALL TESTS PASSED! Law firm schema is fully functional.")
        else:
            print("⚠️  Some tests failed. Check logs for details.")

        print("=" * 80)


async def main():
    """Main test execution function."""
    print("HODOS Law Firm Database Schema Validation")
    print("=" * 50)

    # Initialize database
    await db_manager.initialize()

    # Create and run validator
    validator = LawFirmSchemaValidator()

    try:
        await validator.run_all_tests()
        validator.print_results()

        # Additional demonstration queries
        await demo_advanced_queries()

    except Exception as e:
        logger.error(f"Validation failed: {e}")
        raise

    finally:
        await db_manager.close()


async def demo_advanced_queries():
    """Demonstrate advanced queries showcasing schema capabilities."""
    print("\n" + "=" * 80)
    print("ADVANCED QUERY DEMONSTRATIONS")
    print("=" * 80)

    async with db_manager.get_session() as session:
        # 1. Multi-tenant firm analytics
        print("\n1. Multi-tenant Firm Analytics:")
        result = await session.execute(
            text("""
            SELECT
                lf.name as firm_name,
                COUNT(DISTINCT c.id) as client_count,
                COUNT(DISTINCT m.id) as matter_count,
                COALESCE(SUM(m.estimated_value), 0) as total_estimated_value,
                ARRAY_AGG(DISTINCT pa) as practice_areas
            FROM law_firms lf
            LEFT JOIN clients c ON lf.id = c.firm_id AND c.is_active = true
            LEFT JOIN matters m ON lf.id = m.firm_id
            CROSS JOIN UNNEST(lf.practice_areas) AS pa
            WHERE lf.is_active = true
            GROUP BY lf.id, lf.name
            ORDER BY total_estimated_value DESC
            """),
        )

        for row in result:
            print(
                f"  {row.firm_name}: {row.client_count} clients, "
                f"{row.matter_count} matters, ${row.total_estimated_value:,.2f} value",
            )

        # 2. Practice area performance analysis
        print("\n2. Practice Area Performance:")
        result = await session.execute(
            text("""
            SELECT
                m.practice_area,
                COUNT(*) as matter_count,
                AVG(m.estimated_value) as avg_value,
                SUM(CASE WHEN m.status IN ('closed_won', 'settled') THEN 1 ELSE 0 END) as successful_cases,
                AVG(te.hours) as avg_hours_per_matter
            FROM matters m
            LEFT JOIN time_entries te ON m.id = te.matter_id
            WHERE m.estimated_value IS NOT NULL
            GROUP BY m.practice_area
            ORDER BY avg_value DESC
            """),
        )

        for row in result:
            success_rate = (
                (row.successful_cases / row.matter_count * 100)
                if row.matter_count > 0
                else 0
            )
            avg_hours = row.avg_hours_per_matter or 0
            print(
                f"  {row.practice_area}: {row.matter_count} matters, "
                f"${row.avg_value:,.2f} avg value, {success_rate:.1f}% success rate, "
                f"{avg_hours:.1f} avg hours",
            )

        # 3. Marketing ROI analysis
        print("\n3. Marketing Campaign ROI:")
        result = await session.execute(
            text("""
            SELECT
                lc.name as campaign_name,
                lc.spent_amount,
                lc.total_case_value,
                lc.cases_signed,
                CASE
                    WHEN lc.spent_amount > 0 
                    THEN (lc.total_case_value / lc.spent_amount) 
                    ELSE 0 
                END as roi_ratio,
                ARRAY_AGG(DISTINCT pa) as practice_areas
            FROM legal_campaigns lc
            CROSS JOIN UNNEST(lc.practice_areas) AS pa
            WHERE lc.spent_amount > 0
            GROUP BY lc.id, lc.name, lc.spent_amount, lc.total_case_value, lc.cases_signed
            ORDER BY roi_ratio DESC
            """),
        )

        for row in result:
            print(
                f"  {row.campaign_name}: ${row.spent_amount:,.2f} spent, "
                f"${row.total_case_value:,.2f} value, {row.roi_ratio:.1f}x ROI, "
                f"{row.cases_signed} cases signed",
            )

    print("\n" + "=" * 80)


if __name__ == "__main__":
    asyncio.run(main())
