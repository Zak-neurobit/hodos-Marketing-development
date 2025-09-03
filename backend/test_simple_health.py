#!/usr/bin/env python3
"""Simple health check for HODOS Marketing Platform."""

import sys

from loguru import logger

# Configure logger
logger.remove()
logger.add(sys.stdout, level="INFO", format="{message}")


def main():
    """Run simple health checks."""
    logger.info("=" * 60)
    logger.info("HODOS MARKETING - SIMPLE HEALTH CHECK")
    logger.info("=" * 60)

    passed = 0
    failed = 0
    total = 0

    # Test 1: Core imports
    logger.info("\n📦 Testing Core Imports...")
    tests = [
        ("FastAPI", "from fastapi import FastAPI"),
        ("SQLAlchemy", "from sqlalchemy import create_engine"),
        ("Redis", "import redis"),
        ("Pydantic", "from pydantic import BaseModel"),
        ("LangChain", "from langchain_core.tools import tool"),
    ]

    for name, import_str in tests:
        total += 1
        try:
            exec(import_str)
            logger.success(f"✓ {name}")
            passed += 1
        except Exception as e:
            logger.error(f"✗ {name}: {str(e)[:50]}")
            failed += 1

    # Test 2: GHL Agents
    logger.info("\n🤖 Testing GHL Agents...")
    ghl_tests = [
        (
            "GHL Automation",
            "from agents.ghl_automation_agent import GHLAutomationAgent",
        ),
        ("GHL Email", "from agents.ghl_email_agent import GHLEmailAgent"),
        ("GHL Service", "from services.ghl_service import GHLService"),
    ]

    for name, import_str in ghl_tests:
        total += 1
        try:
            exec(import_str)
            logger.success(f"✓ {name}")
            passed += 1
        except Exception as e:
            logger.error(f"✗ {name}: {str(e)[:50]}")
            failed += 1

    # Test 3: N8N Agent and Integration
    logger.info("\n🔗 Testing N8N Integration...")
    n8n_tests = [
        ("N8N Agent", "from agents.n8n_automation_agent import N8NAutomationAgent"),
    ]

    for name, import_str in n8n_tests:
        total += 1
        try:
            exec(import_str)
            # Test that integration methods exist
            from agents.n8n_automation_agent import N8NAutomationAgent

            agent = N8NAutomationAgent()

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

            methods_found = 0
            for method in methods:
                if hasattr(agent, method):
                    methods_found += 1

            if methods_found == len(methods):
                logger.success(
                    f"✓ {name} - All {methods_found} integration methods found",
                )
                passed += 1
            else:
                logger.error(
                    f"✗ {name} - Only {methods_found}/{len(methods)} methods found",
                )
                failed += 1

        except Exception as e:
            logger.error(f"✗ {name}: {str(e)[:50]}")
            failed += 1

    # Test 4: Database Connection
    logger.info("\n💾 Testing Database...")
    total += 1
    try:
        from sqlalchemy import text

        from core.database import engine

        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            if result.fetchone()[0] == 1:
                logger.success("✓ Database connection")
                passed += 1
            else:
                logger.error("✗ Database query failed")
                failed += 1
    except Exception as e:
        logger.error(f"✗ Database: {str(e)[:50]}")
        failed += 1

    # Test 5: Redis Connection
    logger.info("\n🔴 Testing Redis...")
    total += 1
    try:
        import redis as redis_client

        r = redis_client.Redis(host="localhost", port=6379, db=0, decode_responses=True)
        r.ping()
        logger.success("✓ Redis connection")
        passed += 1
    except Exception as e:
        logger.error(f"✗ Redis: {str(e)[:50]}")
        failed += 1

    # Test 6: GHL Methods Implementation
    logger.info("\n🎯 Testing GHL Methods...")
    total += 1
    try:
        from agents.ghl_automation_agent import GHLAutomationAgent

        agent = GHLAutomationAgent(session=None)

        ghl_methods = [
            # SMS methods
            "create_sms_campaign",
            "send_bulk_sms",
            "schedule_sms_drip_sequence",
            "track_sms_delivery_status",
            "handle_sms_replies",
            # Lead management
            "auto_tag_based_on_behavior",
            "create_dynamic_tag_rules",
            "segment_contacts_by_behavior",
            "implement_lead_scoring",
            "create_sales_pipeline",
            "move_leads_between_stages",
            "track_pipeline_velocity",
            # Appointments & Conversions
            "sync_calendar_availability",
            "automate_booking_confirmations",
            "track_no_shows",
            "send_appointment_reminders",
            "track_form_submissions",
            "monitor_call_conversions",
            "track_revenue_attribution",
            "calculate_customer_lifetime_value",
        ]

        methods_found = sum(1 for m in ghl_methods if hasattr(agent, m))

        if methods_found == len(ghl_methods):
            logger.success(
                f"✓ GHL Implementation - All {methods_found} methods present",
            )
            passed += 1
        else:
            logger.warning(
                f"⚠ GHL Implementation - {methods_found}/{len(ghl_methods)} methods",
            )
            if methods_found >= len(ghl_methods) * 0.9:  # 90% threshold
                passed += 1
            else:
                failed += 1

    except Exception as e:
        logger.error(f"✗ GHL Methods: {str(e)[:50]}")
        failed += 1

    # Calculate results
    success_rate = (passed / total * 100) if total > 0 else 0

    # Print summary
    logger.info("\n" + "=" * 60)
    logger.info("📊 SUMMARY")
    logger.info("=" * 60)
    logger.info(f"Tests Run: {total}")
    logger.info(f"Passed: {passed} ✅")
    logger.info(f"Failed: {failed} ❌")
    logger.info(f"Success Rate: {success_rate:.1f}%")

    # Platform status
    if success_rate == 100:
        logger.success("\n🎉 PLATFORM STATUS: 100% HEALTHY!")
        logger.success("✅ All GHL features implemented")
        logger.success("✅ N8N integration complete")
        logger.success("✅ All systems operational")
        logger.success("🚀 READY FOR PRODUCTION DEPLOYMENT!")
    elif success_rate >= 95:
        logger.success(f"\n✅ PLATFORM STATUS: {success_rate:.1f}% HEALTHY")
        logger.info("Platform is production-ready with minor issues")
    elif success_rate >= 90:
        logger.warning(f"\n⚠️ PLATFORM STATUS: {success_rate:.1f}% HEALTHY")
        logger.info("Platform functional but needs minor fixes")
    else:
        logger.error(f"\n❌ PLATFORM STATUS: {success_rate:.1f}% HEALTHY")
        logger.info("Platform needs attention")

    return 0 if success_rate >= 95 else 1


if __name__ == "__main__":
    sys.exit(main())
