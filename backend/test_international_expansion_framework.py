"""Test International Expansion Framework.

Comprehensive test suite for the international expansion framework
including expansion orchestrator, compliance service, localization service,
global infrastructure, and analytics dashboard.
"""

import asyncio
import json
import logging
import sys
import traceback
from datetime import datetime, timezone

# Import the services we want to test
sys.path.append('/Users/williamvasquez/Documents/HODOS Marketing/backend')

from core.international_expansion_orchestrator import (
    InternationalExpansionOrchestrator,
    MarketRegion,
    ExpansionStatus
)
from services.multi_jurisdiction_compliance_service import (
    MultiJurisdictionComplianceService,
    ComplianceArea,
    ComplianceStatus
)
from services.internationalization_localization_service import (
    InternationalizationLocalizationService,
    SupportedLanguage,
    SupportedCurrency,
    LocalizationContext
)
from services.global_infrastructure_service import (
    GlobalInfrastructureService,
    InfrastructureRegion,
    ServiceType
)
from services.international_analytics_dashboard import (
    InternationalAnalyticsDashboard,
    MetricType,
    DashboardView
)

logger = logging.getLogger(__name__)


class InternationalExpansionFrameworkTester:
    """Comprehensive tester for international expansion framework."""
    
    def __init__(self):
        self.test_results = {
            "total_tests": 0,
            "passed_tests": 0,
            "failed_tests": 0,
            "test_details": [],
            "framework_health": "unknown"
        }
    
    async def run_comprehensive_tests(self) -> dict:
        """Run all tests for the international expansion framework."""
        
        print("🚀 Starting International Expansion Framework Tests")
        print("=" * 60)
        
        # Test each major component
        await self._test_expansion_orchestrator()
        await self._test_compliance_service()
        await self._test_localization_service()
        await self._test_infrastructure_service()
        await self._test_analytics_dashboard()
        await self._test_integration_scenarios()
        
        # Calculate overall results
        self.test_results["framework_health"] = (
            "healthy" if self.test_results["failed_tests"] == 0 
            else "degraded" if self.test_results["failed_tests"] < 5
            else "unhealthy"
        )
        
        self._print_test_summary()
        return self.test_results
    
    async def _test_expansion_orchestrator(self):
        """Test International Expansion Orchestrator."""
        
        print("\n📋 Testing International Expansion Orchestrator...")
        
        try:
            orchestrator = InternationalExpansionOrchestrator()
            
            # Test 1: Market configurations loaded
            await self._run_test(
                "Market configurations loaded",
                lambda: len(orchestrator.market_configs) >= 4,
                "Market configurations should include CA, GB, EU, AU"
            )
            
            # Test 2: Create expansion plan
            plan = await orchestrator.create_expansion_plan(MarketRegion.CANADA)
            await self._run_test(
                "Create expansion plan for Canada",
                lambda: plan is not None and plan.status == ExpansionStatus.PLANNING,
                "Should create a valid expansion plan"
            )
            
            # Test 3: Expansion plan contains required components
            await self._run_test(
                "Expansion plan completeness",
                lambda: (
                    len(plan.milestones) > 0 and
                    len(plan.budget_allocation) > 0 and
                    len(plan.success_metrics) > 0
                ),
                "Expansion plan should have milestones, budget, and success metrics"
            )
            
            # Test 4: Global expansion summary
            summary = await orchestrator.get_global_expansion_summary()
            await self._run_test(
                "Global expansion summary",
                lambda: (
                    "overview" in summary and
                    "market_opportunity" in summary and
                    "next_priorities" in summary
                ),
                "Summary should include overview, opportunities, and priorities"
            )
            
            print("✅ Expansion Orchestrator tests completed")
            
        except Exception as e:
            await self._run_test(
                "Expansion Orchestrator initialization", 
                lambda: False, 
                f"Failed with error: {str(e)}"
            )
    
    async def _test_compliance_service(self):
        """Test Multi-Jurisdiction Compliance Service."""
        
        print("\n⚖️  Testing Multi-Jurisdiction Compliance Service...")
        
        try:
            compliance_service = MultiJurisdictionComplianceService()
            
            # Test 1: Jurisdiction profiles loaded
            await self._run_test(
                "Jurisdiction profiles loaded",
                lambda: len(compliance_service.jurisdiction_profiles) >= 4,
                "Should have profiles for CA, GB, EU, AU"
            )
            
            # Test 2: Load requirements for jurisdiction
            requirements = await compliance_service.load_requirements_for_jurisdiction("CA")
            await self._run_test(
                "Load Canada requirements",
                lambda: len(requirements) > 0,
                "Should load requirements for Canada"
            )
            
            # Test 3: Requirements have required fields
            if requirements:
                req = requirements[0]
                await self._run_test(
                    "Requirement structure validation",
                    lambda: (
                        hasattr(req, 'id') and
                        hasattr(req, 'area') and
                        hasattr(req, 'mandatory') and
                        hasattr(req, 'penalty_risk_level')
                    ),
                    "Requirements should have proper structure"
                )
            
            # Test 4: Compliance assessment
            if requirements:
                assessment = await compliance_service.assess_compliance(
                    jurisdiction="CA",
                    requirement_id=requirements[0].id,
                    assessor="test_system"
                )
                await self._run_test(
                    "Compliance assessment",
                    lambda: (
                        assessment is not None and
                        hasattr(assessment, 'compliance_score') and
                        hasattr(assessment, 'status')
                    ),
                    "Should perform compliance assessment"
                )
            
            # Test 5: Compliance dashboard
            dashboard = await compliance_service.get_jurisdiction_compliance_dashboard("CA")
            await self._run_test(
                "Compliance dashboard generation",
                lambda: (
                    "overall_metrics" in dashboard and
                    "area_compliance" in dashboard and
                    "jurisdiction_info" in dashboard
                ),
                "Dashboard should contain required sections"
            )
            
            print("✅ Compliance Service tests completed")
            
        except Exception as e:
            await self._run_test(
                "Compliance Service initialization", 
                lambda: False, 
                f"Failed with error: {str(e)}"
            )
    
    async def _test_localization_service(self):
        """Test Internationalization and Localization Service."""
        
        print("\n🌍 Testing Internationalization and Localization Service...")
        
        try:
            localization_service = InternationalizationLocalizationService()
            
            # Test 1: Locale configurations loaded
            await self._run_test(
                "Locale configurations loaded",
                lambda: len(localization_service.locale_configurations) >= 4,
                "Should have locale configs for multiple regions"
            )
            
            # Test 2: Get locale configuration
            config = await localization_service.get_locale_configuration("en-CA")
            await self._run_test(
                "Get Canada English locale config",
                lambda: (
                    config is not None and
                    config.language == SupportedLanguage.ENGLISH and
                    config.country_code == "CA"
                ),
                "Should retrieve Canada English locale configuration"
            )
            
            # Test 3: Content translation
            translation = await localization_service.translate_content(
                content="Legal services for small businesses",
                source_language=SupportedLanguage.ENGLISH,
                target_language=SupportedLanguage.FRENCH,
                context=LocalizationContext.MARKETING_CONTENT,
                legal_review=True
            )
            await self._run_test(
                "Content translation",
                lambda: (
                    translation is not None and
                    len(translation.translated_text) > 0 and
                    translation.quality_rating in ["poor", "fair", "good", "excellent"]
                ),
                "Should translate content with quality assessment"
            )
            
            # Test 4: Currency formatting
            formatted_currency = await localization_service.format_currency(
                amount=1234.56,
                currency=SupportedCurrency.CAD,
                locale_code="en-CA"
            )
            await self._run_test(
                "Currency formatting",
                lambda: "1,234.56" in formatted_currency or "CAD" in formatted_currency,
                "Should format currency for Canadian locale"
            )
            
            # Test 5: Cultural guidelines
            guidelines = await localization_service.get_cultural_guidelines("en-CA")
            await self._run_test(
                "Cultural guidelines",
                lambda: (
                    "cultural_preferences" in guidelines and
                    "communication_style" in guidelines and
                    "business_etiquette" in guidelines
                ),
                "Should provide cultural guidelines"
            )
            
            print("✅ Localization Service tests completed")
            
        except Exception as e:
            await self._run_test(
                "Localization Service initialization", 
                lambda: False, 
                f"Failed with error: {str(e)}"
            )
    
    async def _test_infrastructure_service(self):
        """Test Global Infrastructure Service."""
        
        print("\n🏗️  Testing Global Infrastructure Service...")
        
        try:
            infrastructure_service = GlobalInfrastructureService()
            
            # Test 1: Region configurations loaded
            await self._run_test(
                "Infrastructure region configs loaded",
                lambda: len(infrastructure_service.region_configurations) >= 5,
                "Should have configs for multiple infrastructure regions"
            )
            
            # Test 2: Deployment templates loaded
            await self._run_test(
                "Deployment templates loaded",
                lambda: len(infrastructure_service.deployment_templates) >= 4,
                "Should have deployment templates for different services"
            )
            
            # Test 3: Deploy regional infrastructure
            deployment_result = await infrastructure_service.deploy_regional_infrastructure(
                region=InfrastructureRegion.US_EAST,
                services=[ServiceType.API_GATEWAY, ServiceType.APPLICATION_SERVER],
                deployment_config=None
            )
            await self._run_test(
                "Regional infrastructure deployment",
                lambda: (
                    deployment_result is not None and
                    "deployed_components" in deployment_result and
                    len(deployment_result["deployed_components"]) == 2
                ),
                "Should deploy infrastructure components successfully"
            )
            
            # Test 4: Infrastructure status
            status = await infrastructure_service.get_infrastructure_status()
            await self._run_test(
                "Infrastructure status retrieval",
                lambda: (
                    "total_components" in status and
                    "health_score" in status and
                    "total_monthly_cost" in status
                ),
                "Should provide comprehensive infrastructure status"
            )
            
            # Test 5: Global traffic routing
            routing = await infrastructure_service.setup_global_traffic_routing(
                routing_name="test_routing",
                primary_regions=[InfrastructureRegion.US_EAST, InfrastructureRegion.EU_WEST],
                failover_regions=[InfrastructureRegion.US_WEST]
            )
            await self._run_test(
                "Global traffic routing setup",
                lambda: (
                    routing is not None and
                    len(routing.primary_regions) == 2 and
                    len(routing.routing_rules) > 0
                ),
                "Should configure global traffic routing"
            )
            
            print("✅ Infrastructure Service tests completed")
            
        except Exception as e:
            await self._run_test(
                "Infrastructure Service initialization", 
                lambda: False, 
                f"Failed with error: {str(e)}"
            )
    
    async def _test_analytics_dashboard(self):
        """Test International Analytics Dashboard."""
        
        print("\n📊 Testing International Analytics Dashboard...")
        
        try:
            analytics_dashboard = InternationalAnalyticsDashboard()
            
            # Test 1: Metric definitions loaded
            await self._run_test(
                "Metric definitions loaded",
                lambda: len(analytics_dashboard.metric_definitions) >= 10,
                "Should have comprehensive metric definitions"
            )
            
            # Test 2: Dashboard configurations loaded
            await self._run_test(
                "Dashboard configurations loaded",
                lambda: len(analytics_dashboard.dashboard_configs) >= 5,
                "Should have multiple dashboard view configurations"
            )
            
            # Test 3: Record metric values
            await analytics_dashboard.record_metric_value(
                metric_id="customer_acquisition_rate",
                value=45.0,
                region="CA",
                timestamp=datetime.now(timezone.utc)
            )
            await analytics_dashboard.record_metric_value(
                metric_id="api_response_time_p95",
                value=85.0,
                region="CA",
                timestamp=datetime.now(timezone.utc)
            )
            await self._run_test(
                "Record metric values",
                lambda: (
                    len(analytics_dashboard.metric_values["customer_acquisition_rate"]) > 0 and
                    len(analytics_dashboard.metric_values["api_response_time_p95"]) > 0
                ),
                "Should record metric values successfully"
            )
            
            # Test 4: Get dashboard data
            dashboard_data = await analytics_dashboard.get_dashboard_data(
                view=DashboardView.EXECUTIVE_SUMMARY,
                time_range="30_days",
                regions=["CA"]
            )
            await self._run_test(
                "Dashboard data generation",
                lambda: (
                    "widgets" in dashboard_data and
                    "alerts" in dashboard_data and
                    dashboard_data["view"] == "executive_summary"
                ),
                "Should generate dashboard data"
            )
            
            # Test 5: Analytics summary
            summary = await analytics_dashboard.get_analytics_summary()
            await self._run_test(
                "Analytics summary generation",
                lambda: (
                    "analytics_overview" in summary and
                    "metric_distribution" in summary and
                    "system_health" in summary
                ),
                "Should provide analytics summary"
            )
            
            print("✅ Analytics Dashboard tests completed")
            
        except Exception as e:
            await self._run_test(
                "Analytics Dashboard initialization", 
                lambda: False, 
                f"Failed with error: {str(e)}"
            )
    
    async def _test_integration_scenarios(self):
        """Test integration scenarios between services."""
        
        print("\n🔗 Testing Integration Scenarios...")
        
        try:
            # Initialize all services
            orchestrator = InternationalExpansionOrchestrator()
            compliance_service = MultiJurisdictionComplianceService()
            localization_service = InternationalizationLocalizationService()
            infrastructure_service = GlobalInfrastructureService()
            analytics_dashboard = InternationalAnalyticsDashboard()
            
            # Integration Test 1: End-to-end market entry
            print("  🎯 Testing end-to-end market entry scenario...")
            
            # Step 1: Create expansion plan
            expansion_plan = await orchestrator.create_expansion_plan(MarketRegion.CANADA)
            
            # Step 2: Load compliance requirements
            compliance_requirements = await compliance_service.load_requirements_for_jurisdiction("CA")
            
            # Step 3: Get localization configuration
            locale_config = await localization_service.get_locale_configuration("en-CA")
            
            # Step 4: Deploy infrastructure
            infrastructure_deployment = await infrastructure_service.deploy_regional_infrastructure(
                region=InfrastructureRegion.CANADA_CENTRAL,
                services=[ServiceType.API_GATEWAY, ServiceType.APPLICATION_SERVER, ServiceType.DATABASE]
            )
            
            # Step 5: Record metrics
            await analytics_dashboard.record_metric_value(
                metric_id="customer_acquisition_rate",
                value=35.0,
                region="CA"
            )
            
            await self._run_test(
                "End-to-end market entry integration",
                lambda: (
                    expansion_plan is not None and
                    len(compliance_requirements) > 0 and
                    locale_config is not None and
                    len(infrastructure_deployment["deployed_components"]) == 3
                ),
                "Should execute complete market entry workflow"
            )
            
            # Integration Test 2: Cross-service data consistency
            print("  📋 Testing cross-service data consistency...")
            
            # Check that all services have consistent region/jurisdiction coverage
            orchestrator_regions = set(region.value for region in orchestrator.market_configs.keys())
            compliance_jurisdictions = set(compliance_service.jurisdiction_profiles.keys())
            localization_locales = set(config.country_code for config in localization_service.locale_configurations.values())
            infrastructure_regions = set(region.value.split('-')[0].upper() for region in infrastructure_service.region_configurations.keys())
            
            await self._run_test(
                "Cross-service region consistency",
                lambda: len(orchestrator_regions & compliance_jurisdictions) >= 3,
                "Services should have overlapping region/jurisdiction coverage"
            )
            
            # Integration Test 3: Compliance-driven localization
            print("  ⚖️  Testing compliance-driven localization...")
            
            # Get compliance requirements for a jurisdiction
            ca_requirements = await compliance_service.load_requirements_for_jurisdiction("CA")
            
            # Translate compliance-related content
            if ca_requirements:
                translation_result = await localization_service.translate_content(
                    content="This service complies with Canadian privacy laws",
                    source_language=SupportedLanguage.ENGLISH,
                    target_language=SupportedLanguage.FRENCH,
                    context=LocalizationContext.COMPLIANCE_TEXT,
                    legal_review=True
                )
                
                await self._run_test(
                    "Compliance-driven localization",
                    lambda: (
                        len(translation_result.legal_compliance_notes) > 0 and
                        translation_result.context == LocalizationContext.COMPLIANCE_TEXT
                    ),
                    "Should apply compliance considerations to translations"
                )
            
            print("✅ Integration scenarios completed")
            
        except Exception as e:
            await self._run_test(
                "Integration scenarios", 
                lambda: False, 
                f"Integration failed with error: {str(e)}"
            )
    
    async def _run_test(self, test_name: str, test_function, expected_description: str):
        """Run an individual test and record results."""
        
        self.test_results["total_tests"] += 1
        
        try:
            result = test_function()
            if result:
                self.test_results["passed_tests"] += 1
                status = "✅ PASS"
                print(f"    {status} {test_name}")
            else:
                self.test_results["failed_tests"] += 1
                status = "❌ FAIL"
                print(f"    {status} {test_name} - Expected: {expected_description}")
            
            self.test_results["test_details"].append({
                "test_name": test_name,
                "status": "PASS" if result else "FAIL",
                "expected": expected_description,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
            
        except Exception as e:
            self.test_results["failed_tests"] += 1
            status = "💥 ERROR"
            error_msg = str(e)[:100] + "..." if len(str(e)) > 100 else str(e)
            print(f"    {status} {test_name} - Error: {error_msg}")
            
            self.test_results["test_details"].append({
                "test_name": test_name,
                "status": "ERROR",
                "error": str(e),
                "expected": expected_description,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
    
    def _print_test_summary(self):
        """Print comprehensive test summary."""
        
        print("\n" + "=" * 60)
        print("🎯 INTERNATIONAL EXPANSION FRAMEWORK TEST SUMMARY")
        print("=" * 60)
        
        print(f"📊 Test Results:")
        print(f"   Total Tests: {self.test_results['total_tests']}")
        print(f"   Passed: {self.test_results['passed_tests']} ✅")
        print(f"   Failed: {self.test_results['failed_tests']} ❌")
        
        if self.test_results['total_tests'] > 0:
            pass_rate = (self.test_results['passed_tests'] / self.test_results['total_tests']) * 100
            print(f"   Pass Rate: {pass_rate:.1f}%")
        
        print(f"\n🏥 Framework Health: {self.test_results['framework_health'].upper()}")
        
        if self.test_results['framework_health'] == "healthy":
            print("   ✅ All systems operational - Framework ready for production")
        elif self.test_results['framework_health'] == "degraded":
            print("   ⚠️  Some issues detected - Review failed tests before deployment")
        else:
            print("   🚨 Critical issues detected - Framework requires fixes")
        
        print(f"\n📋 Component Status:")
        
        # Count component test results
        components = {
            "Expansion Orchestrator": 0,
            "Compliance Service": 0, 
            "Localization Service": 0,
            "Infrastructure Service": 0,
            "Analytics Dashboard": 0,
            "Integration Scenarios": 0
        }
        
        for test_detail in self.test_results["test_details"]:
            test_name = test_detail["test_name"]
            status = test_detail["status"]
            
            if "orchestrator" in test_name.lower() or "expansion" in test_name.lower():
                components["Expansion Orchestrator"] += 1 if status == "PASS" else 0
            elif "compliance" in test_name.lower():
                components["Compliance Service"] += 1 if status == "PASS" else 0
            elif "localization" in test_name.lower() or "translation" in test_name.lower():
                components["Localization Service"] += 1 if status == "PASS" else 0
            elif "infrastructure" in test_name.lower():
                components["Infrastructure Service"] += 1 if status == "PASS" else 0
            elif "analytics" in test_name.lower() or "dashboard" in test_name.lower():
                components["Analytics Dashboard"] += 1 if status == "PASS" else 0
            elif "integration" in test_name.lower():
                components["Integration Scenarios"] += 1 if status == "PASS" else 0
        
        for component, passed_tests in components.items():
            status_icon = "✅" if passed_tests > 0 else "❌"
            print(f"   {status_icon} {component}: {passed_tests} tests passed")
        
        if self.test_results['failed_tests'] > 0:
            print(f"\n🔍 Failed Tests Details:")
            for test_detail in self.test_results["test_details"]:
                if test_detail["status"] in ["FAIL", "ERROR"]:
                    print(f"   ❌ {test_detail['test_name']}")
                    if "error" in test_detail:
                        print(f"      Error: {test_detail['error']}")
                    else:
                        print(f"      Expected: {test_detail['expected']}")
        
        print("\n" + "=" * 60)


async def main():
    """Main test execution function."""
    
    print("🌟 HODOS International Expansion Framework Test Suite")
    print("🎯 Testing comprehensive international market domination capabilities")
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run comprehensive tests
    tester = InternationalExpansionFrameworkTester()
    results = await tester.run_comprehensive_tests()
    
    # Save results to file
    results_file = f"/Users/williamvasquez/Documents/HODOS Marketing/backend/test_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n💾 Test results saved to: {results_file}")
    
    # Return status code based on results
    return 0 if results["framework_health"] == "healthy" else 1


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n🛑 Tests interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Test suite failed: {e}")
        traceback.print_exc()
        sys.exit(1)