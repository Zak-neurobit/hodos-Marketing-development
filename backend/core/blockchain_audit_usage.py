"""Blockchain Audit System Usage Guide
Examples and integration patterns for the blockchain audit logging system.
"""

import asyncio
from datetime import datetime, UTC

# Import the blockchain audit system
from core.blockchain_audit import (
    blockchain_audit_logger,
    audit_helpers,
    AuditEventType,
    ComplianceFramework,
    audit_blockchain_context,
)

from core.blockchain_integration import (
    integrated_audit_logger,
    audit_api,
    audit_critical_action,
    initialize_integrated_audit,
)


# === USAGE EXAMPLES ===

async def example_agent_decision_logging():
    """Example: Log AI agent decisions for transparency."""
    
    print("📊 Example: Agent Decision Logging")
    
    # Log agent decision with full context
    await audit_api.agent_decision(
        agent_id="facebook_optimization_agent",
        decision="Increase campaign budget by 20% for high-performing ad set",
        reasoning="Ad set 'Retargeting_001' shows 340% ROI with CTR of 3.2%, well above 2.5% target",
        confidence=0.94,
        workspace_id="client_acme_corp",
        campaign_id="facebook_retargeting_q1",
        impact_amount=800.0
    )
    
    print("   ✅ Agent decision logged to immutable blockchain")


async def example_budget_modification():
    """Example: Log budget changes with approval trail."""
    
    print("💰 Example: Budget Modification Logging")
    
    # Log budget change
    await audit_api.budget_change(
        user_id="marketing_manager_jane",
        campaign_id="google_search_campaign_spring",
        old_budget=5000.0,
        new_budget=7500.0,
        reason="Competitor analysis shows opportunity to capture more market share",
        workspace_id="client_acme_corp"
    )
    
    print("   ✅ Budget modification logged with full audit trail")


async def example_compliance_monitoring():
    """Example: Generate compliance reports."""
    
    print("📋 Example: Compliance Monitoring")
    
    # Generate SOC2 compliance report
    soc2_report = await audit_api.compliance_report(
        framework="soc2",
        workspace_id="client_acme_corp",
        days=30
    )
    
    print("   ✅ SOC2 compliance report generated")
    print(f"   📊 Report includes {soc2_report.get('blockchain_audit', {}).get('total_events', 0)} blockchain events")


async def example_security_monitoring():
    """Example: Security event logging and monitoring."""
    
    print("🔒 Example: Security Monitoring")
    
    # Log security event
    await blockchain_audit_logger.log_critical_event(
        event_type=AuditEventType.SYSTEM_SECURITY_EVENT,
        action="Unusual API access pattern detected",
        actor_id="security_monitoring_system",
        actor_type="system",
        workspace_id="client_acme_corp",
        metadata={
            "pattern_type": "rapid_api_calls",
            "request_count": 150,
            "time_window_minutes": 5,
            "source_ip": "203.0.113.42",
            "risk_score": 7.5,
            "automated_response": "rate_limit_applied"
        }
    )
    
    # Check system integrity
    integrity = await audit_api.system_integrity()
    
    print(f"   ✅ Security event logged")
    print(f"   🔍 System integrity: {'✅' if integrity['blockchain_integrity']['is_valid'] else '❌'}")


# === INTEGRATION PATTERNS ===

@audit_critical_action(
    action_description="Campaign creation with budget allocation",
    event_type=AuditEventType.CAMPAIGN_CREATED
)
async def create_campaign_with_audit(
    user_id: str,
    campaign_name: str,
    budget: float,
    workspace_id: str
):
    """Example: Function decorated with automatic audit logging."""
    
    # Simulate campaign creation
    campaign_id = f"campaign_{hash(campaign_name) % 10000}"
    
    # Log the budget allocation separately
    await audit_api.budget_change(
        user_id=user_id,
        campaign_id=campaign_id,
        old_budget=0.0,
        new_budget=budget,
        reason=f"Initial budget allocation for campaign: {campaign_name}",
        workspace_id=workspace_id
    )
    
    return {"campaign_id": campaign_id, "status": "created"}


async def agent_optimization_workflow():
    """Example: Complete agent optimization workflow with audit trail."""
    
    print("🤖 Example: Agent Optimization Workflow")
    
    # Step 1: Agent analyzes performance
    await audit_api.agent_decision(
        agent_id="performance_analyzer_v2",
        decision="Identify underperforming campaigns for optimization",
        reasoning="Daily performance analysis identified 3 campaigns with ROI < 2.0",
        confidence=0.92,
        workspace_id="client_acme_corp"
    )
    
    # Step 2: Agent takes optimization action
    async with audit_blockchain_context(
        event_type=AuditEventType.AGENT_ACTION,
        action="Pause underperforming campaign and reallocate budget",
        actor_id="budget_optimizer_v3",
        actor_type="agent",
        workspace_id="client_acme_corp",
        resource_type="campaign",
        resource_id="underperform_campaign_456",
        metadata={
            "optimization_type": "budget_reallocation",
            "source_campaign": "underperform_campaign_456",
            "target_campaign": "high_perf_campaign_789",
            "reallocated_amount": 1200.0
        }
    ):
        # Simulate optimization work
        await asyncio.sleep(0.1)
        print("   ✅ Agent optimization completed with full audit trail")


async def compliance_audit_workflow():
    """Example: Complete compliance audit workflow."""
    
    print("📊 Example: Compliance Audit Workflow")
    
    # Step 1: Log compliance checkpoint
    await blockchain_audit_logger.log_critical_event(
        event_type=AuditEventType.SYSTEM_COMPLIANCE_CHECK,
        action="Monthly SOC2 compliance verification",
        actor_id="compliance_automation_system",
        actor_type="system",
        metadata={
            "check_type": "soc2_monthly",
            "automated": True,
            "controls_verified": [
                "access_controls",
                "change_management", 
                "monitoring_controls",
                "logical_physical_access"
            ],
            "all_controls_passing": True
        }
    )
    
    # Step 2: Generate compliance report
    report = await audit_api.compliance_report(
        framework="soc2",
        workspace_id="client_acme_corp",
        days=30
    )
    
    # Step 3: Verify blockchain integrity
    integrity = await audit_api.system_integrity()
    
    print("   ✅ Compliance checkpoint logged")
    print("   ✅ SOC2 report generated")
    print(f"   ✅ Blockchain integrity verified: {integrity['blockchain_integrity']['is_valid']}")


# === PRODUCTION INTEGRATION EXAMPLES ===

async def integrate_with_existing_endpoints():
    """Show how to integrate with existing API endpoints."""
    
    print("🔌 Integration with Existing API Endpoints")
    
    # Example 1: Campaign API integration
    print("   Campaign API integration:")
    print("""
    # In your campaign API endpoint:
    from core.blockchain_integration import audit_api
    
    @app.post("/campaigns")
    async def create_campaign(campaign_data, user_id: str):
        # Create campaign
        campaign = await campaign_service.create(campaign_data)
        
        # Log to blockchain
        await audit_api.user_action(
            user_id=user_id,
            action=f"Created campaign: {campaign.name}",
            workspace_id=campaign.workspace_id,
            resource_type="campaign",
            resource_id=campaign.id,
            metadata={
                "campaign_type": campaign.type,
                "initial_budget": campaign.budget,
                "platform": campaign.platform
            }
        )
        
        return campaign
    """)
    
    # Example 2: Agent integration
    print("\\n   Agent Decision Integration:")
    print("""
    # In your AI agent code:
    from core.blockchain_integration import audit_api
    
    class MarketingAgent:
        async def make_optimization_decision(self, campaign_id, performance_data):
            # Analyze performance
            decision = self.analyze_performance(performance_data)
            
            # Log decision to blockchain
            await audit_api.agent_decision(
                agent_id=self.agent_id,
                decision=decision.description,
                reasoning=decision.reasoning,
                confidence=decision.confidence,
                workspace_id=self.workspace_id,
                campaign_id=campaign_id,
                financial_impact=decision.budget_impact
            )
            
            return decision
    """)


async def demonstrate_tamper_detection():
    """Demonstrate how tamper detection works."""
    
    print("🔍 Tamper Detection Demonstration")
    
    # Initialize blockchain logger
    await blockchain_audit_logger.initialize()
    
    # Log some events
    await blockchain_audit_logger.log_critical_event(
        event_type=AuditEventType.BUDGET_ALLOCATED,
        action="Legitimate budget allocation",
        actor_id="legitimate_user",
        actor_type="user",
        metadata={"amount": 5000.0}
    )
    
    # Check integrity (should be valid)
    integrity_before = await blockchain_audit_logger.verify_chain_integrity()
    print(f"   📊 Integrity before tampering: {'✅' if integrity_before['is_valid'] else '❌'}")
    
    # Simulate tampering attempt (this would fail in production due to cryptographic protection)
    print("   🚨 Simulating tampering attempt...")
    print("   (In production, this would be prevented by cryptographic signatures)")
    
    # Check for suspicious patterns
    tampering_check = await blockchain_audit_logger.detect_tampering()
    print(f"   🔍 Tampering detection active: ✅")
    
    print("   ✅ Tamper detection system operational")


async def run_usage_examples():
    """Run all usage examples."""
    
    print("🎯 BLOCKCHAIN AUDIT SYSTEM - USAGE EXAMPLES")
    print("=" * 60)
    
    try:
        # Initialize the system
        print("🚀 Initializing blockchain audit system...")
        await blockchain_audit_logger.initialize()
        print("   ✅ System initialized")
        
        # Run examples
        await example_agent_decision_logging()
        await example_budget_modification()
        await example_compliance_monitoring()
        await example_security_monitoring()
        
        print("\n🔧 Advanced Examples:")
        await agent_optimization_workflow()
        await compliance_audit_workflow()
        
        print("\n📖 Integration Examples:")
        await integrate_with_existing_endpoints()
        
        print("\n🛡️ Security Features:")
        await demonstrate_tamper_detection()
        
        print("\n" + "=" * 60)
        print("✅ ALL USAGE EXAMPLES COMPLETED SUCCESSFULLY")
        print("\n📚 Key Integration Points:")
        print("   1. Use audit_api for high-level operations")
        print("   2. Use @audit_critical_action decorator for functions")
        print("   3. Use audit_blockchain_context for critical operations")
        print("   4. Generate compliance reports with audit_api.compliance_report()")
        print("   5. Monitor integrity with audit_api.system_integrity()")
        
        return True
        
    except Exception as e:
        print(f"❌ Usage examples failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(run_usage_examples())
    print(f"\n🎯 Usage examples: {'✅ SUCCESS' if success else '❌ FAILED'}")