"""End-to-End Test Suite for HODOS Marketing Platform.

This package contains comprehensive E2E tests that verify complete user workflows
and business scenarios across the entire HODOS Marketing platform.

Test Categories:
- User Journey: Complete onboarding to campaign launch workflows
- Campaign Lifecycle: Full campaign management from creation to optimization
- Multi-Platform Integration: Cross-platform campaign management and data sync
- AI Workflow: AI-powered content generation and optimization processes  
- Analytics Dashboard: Comprehensive analytics and reporting workflows

Key Features:
- Realistic business scenarios with test data
- Mock external API services for consistent testing
- Cross-functional feature testing
- Performance and error recovery testing
- Complete user workflow validation

Usage:
    pytest backend/tests/e2e/ -v --tb=short
    
    # Run specific test categories
    pytest backend/tests/e2e/test_user_journey.py -v
    pytest backend/tests/e2e/test_campaign_lifecycle.py -v
    pytest backend/tests/e2e/test_multi_platform_integration.py -v
    pytest backend/tests/e2e/test_ai_workflow.py -v
    pytest backend/tests/e2e/test_analytics_dashboard.py -v
"""