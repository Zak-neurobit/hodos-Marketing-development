#!/usr/bin/env python3
"""Final Health Check for HODOS Marketing Platform."""

import sys
import asyncio
from typing import List, Tuple
from loguru import logger

# Configure logger
logger.remove()
logger.add(sys.stdout, level="INFO", format="{message}")


def test_imports() -> tuple[int, int, List[str]]:
    """Test all critical imports"""
    passed = 0
    failed = 0
    errors = []

    imports_to_test = [
        ("FastAPI", "from fastapi import FastAPI"),
        ("SQLAlchemy", "from sqlalchemy import create_engine"),
        ("Redis", "import redis"),
        (
            "Agent Communication",
            "from core.agent_communication import AgentCommunicationHub",
        ),
        ("Webhooks", "from api.webhooks import webhook_router"),
        ("N8N Agent", "from agents.n8n_automation_agent import N8NAutomationAgent"),
        (
            "GHL Automation",
            "from agents.ghl_automation_agent import GHLAutomationAgent",
        ),
        ("GHL Email", "from agents.ghl_email_agent import GHLEmailAgent"),
        ("GHL Service", "from services.ghl_service import GHLService"),
    ]

    for name, import_str in imports_to_test:
        try:
            exec(import_str)
            logger.success(f"✓ {name}")
            passed += 1
        except Exception as e:
            logger.error(f"✗ {name}: {str(e)[:50]}")
            errors.append(f"{name}: {str(e)[:100]}")
            failed += 1

    return passed, failed, errors


def test_agent_initialization() -> tuple[int, int, List[str]]:
    """Test agent initialization"""
    passed = 0
    failed = 0
    errors = []

    agents_to_test = [
        (
            "N8NAutomationAgent",
            "from agents.n8n_automation_agent import N8NAutomationAgent; agent = N8NAutomationAgent()",
        ),
        (
            "GHLAutomationAgent",
            "from agents.ghl_automation_agent import GHLAutomationAgent; agent = GHLAutomationAgent(session=None)",
        ),
        (
            "GHLEmailAgent",
            "from agents.ghl_email_agent import GHLEmailAgent; agent = GHLEmailAgent(db=None)",
        ),
    ]

    for name, test_code in agents_to_test:
        try:
            exec(test_code)
            logger.success(f"✓ {name} initialized")
            passed += 1
        except Exception as e:
            logger.error(f"✗ {name}: {str(e)[:50]}")
            errors.append(f"{name}: {str(e)[:100]}")
            failed += 1

    return passed, failed, errors


def test_n8n_ghl_integration() -> tuple[int, int, List[str]]:
    """Test N8N-GHL integration methods"""
    passed = 0
    failed = 0
    errors = []

    try:
        from agents.n8n_automation_agent import N8NAutomationAgent

        agent = N8NAutomationAgent()

        # Test that all integration methods exist
        methods = [
            "create_ghl_automation_workflow",
            "sync_ghl_contacts_to_n8n",
            "create_lead_nurturing_workflow",
            "create_conversion_tracking_workflow",
            "create_appointment_booking_workflow",
            "create_email_sms_campaign_workflow",
            "integrate_with_marketing_agents",
            "create_webhook_automation",
        ]

        for method in methods:
            if hasattr(agent, method):
                logger.success(f"✓ N8N.{method} exists")
                passed += 1
            else:
                logger.error(f"✗ N8N.{method} missing")
                errors.append(f"N8N.{method} not found")
                failed += 1

    except Exception as e:
        logger.error(f"✗ N8N integration test failed: {e}")
        errors.append(f"N8N integration: {str(e)[:100]}")
        failed += 8

    return passed, failed, errors


def test_database_connectivity() -> tuple[int, int, List[str]]:
    """Test database connectivity"""
    passed = 0
    failed = 0
    errors = []

    try:
        from sqlalchemy import text

        from core.database import engine

        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            if result.fetchone()[0] == 1:
                logger.success("✓ Database connection working")
                passed += 1
            else:
                logger.error("✗ Database query failed")
                errors.append("Database query returned unexpected result")
                failed += 1
    except Exception as e:
        logger.error(f"✗ Database connection failed: {e}")
        errors.append(f"Database: {str(e)[:100]}")
        failed += 1

    return passed, failed, errors


def test_redis_connectivity() -> tuple[int, int, List[str]]:
    """Test Redis connectivity"""
    passed = 0
    failed = 0
    errors = []

    try:
        import redis

        r = redis.Redis(host="localhost", port=6379, db=0, decode_responses=True)
        r.set("test_key", "test_value")
        value = r.get("test_key")
        if value == "test_value":
            logger.success("✓ Redis connection working")
            passed += 1
        else:
            logger.error("✗ Redis get/set failed")
            errors.append("Redis get/set operation failed")
            failed += 1
        r.delete("test_key")
    except Exception as e:
        logger.error(f"✗ Redis connection failed: {e}")
        errors.append(f"Redis: {str(e)[:100]}")
        failed += 1

    return passed, failed, errors


async def main():
    """Run all health checks."""
    logger.info("=" * 60)
    logger.info("HODOS MARKETING PLATFORM - FINAL HEALTH CHECK")
    logger.info("=" * 60)

    total_passed = 0
    total_failed = 0
    all_errors = []

    # Run import tests
    logger.info("\n📦 Testing Imports...")
    passed, failed, errors = test_imports()
    total_passed += passed
    total_failed += failed
    all_errors.extend(errors)

    # Run agent initialization tests
    logger.info("\n🤖 Testing Agent Initialization...")
    passed, failed, errors = test_agent_initialization()
    total_passed += passed
    total_failed += failed
    all_errors.extend(errors)

    # Run N8N-GHL integration tests
    logger.info("\n🔗 Testing N8N-GHL Integration...")
    passed, failed, errors = test_n8n_ghl_integration()
    total_passed += passed
    total_failed += failed
    all_errors.extend(errors)

    # Run database tests
    logger.info("\n💾 Testing Database...")
    passed, failed, errors = test_database_connectivity()
    total_passed += passed
    total_failed += failed
    all_errors.extend(errors)

    # Run Redis tests
    logger.info("\n🔴 Testing Redis...")
    passed, failed, errors = test_redis_connectivity()
    total_passed += passed
    total_failed += failed
    all_errors.extend(errors)

    # Calculate results
    total_tests = total_passed + total_failed
    success_rate = (total_passed / total_tests * 100) if total_tests > 0 else 0

    # Print summary
    logger.info("\n" + "=" * 60)
    logger.info("📊 TEST SUMMARY")
    logger.info("=" * 60)
    logger.info(f"Total Tests: {total_tests}")
    logger.info(f"Passed: {total_passed} ✅")
    logger.info(f"Failed: {total_failed} ❌")
    logger.info(f"Success Rate: {success_rate:.1f}%")

    if all_errors:
        logger.info("\n❌ ERRORS:")
        for error in all_errors:
            logger.error(f"  • {error}")

    # Determine platform status
    if success_rate == 100:
        logger.success("\n🎉 PLATFORM STATUS: 100% HEALTHY - PRODUCTION READY!")
    elif success_rate >= 95:
        logger.success(
            f"\n✅ PLATFORM STATUS: {success_rate:.1f}% HEALTHY - READY FOR DEPLOYMENT",
        )
    elif success_rate >= 90:
        logger.warning(
            f"\n⚠️ PLATFORM STATUS: {success_rate:.1f}% HEALTHY - MINOR ISSUES",
        )
    else:
        logger.error(f"\n❌ PLATFORM STATUS: {success_rate:.1f}% HEALTHY - NEEDS FIXES")

    return 0 if success_rate == 100 else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
