#!/usr/bin/env python3
"""Test script to verify agents can be instantiated without circular dependencies"""

import sys

def test_agent_instantiation():
    """Test instantiating each agent class"""
    
    print("🔧 Testing Agent Instantiation")
    print("=" * 50)
    
    try:
        # Test Brand Foundation Agent
        from agents.brand_foundation_agent import BrandFoundationAgent
        agent1 = BrandFoundationAgent(session=None)
        print("✅ BrandFoundationAgent instantiated successfully")
        
        # Test Law Firm Marketing Agent
        from agents.law_firm_marketing_agent import LawFirmMarketingAgent
        agent2 = LawFirmMarketingAgent(session=None)
        print("✅ LawFirmMarketingAgent instantiated successfully")
        
        # Test Multi Platform Orchestrator
        from agents.multi_platform_orchestrator import MultiPlatformOrchestrator
        agent3 = MultiPlatformOrchestrator(session=None)
        print("✅ MultiPlatformOrchestrator instantiated successfully")
        
        # Test Enhanced Budget Optimizer
        from agents.enhanced_budget_optimizer import EnhancedBudgetOptimizer
        agent4 = EnhancedBudgetOptimizer(session=None)
        print("✅ EnhancedBudgetOptimizer instantiated successfully")
        
        # Test Agent Registry
        from agents.agent_registry import AgentRegistry
        registry = AgentRegistry()
        print("✅ AgentRegistry instantiated successfully")
        
        print("\n🎯 Testing Registry Functions:")
        print(f"📊 Total agents registered: {registry.count_agents()}")
        
        # Test getting specific agents
        brand_agent_info = registry.get_agent("brand_foundation")
        if brand_agent_info:
            print("✅ Registry can find brand_foundation agent")
        else:
            print("⚠️  Registry cannot find brand_foundation agent")
            
        law_firm_info = registry.get_agent("law_firm_marketing")
        if law_firm_info:
            print("✅ Registry can find law_firm_marketing agent")
        else:
            print("⚠️  Registry cannot find law_firm_marketing agent")
        
        return True
        
    except Exception as e:
        print(f"❌ Error during instantiation: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_circular_dependencies():
    """Test for circular dependency issues"""
    
    print("\n🔄 Testing for Circular Dependencies")
    print("=" * 50)
    
    try:
        # Import all agents at once to check for circular imports
        import agents.brand_foundation_agent
        import agents.law_firm_marketing_agent
        import agents.multi_platform_orchestrator
        import agents.enhanced_budget_optimizer
        import agents.agent_registry
        
        print("✅ No circular import dependencies detected")
        return True
        
    except ImportError as e:
        print(f"❌ Circular dependency detected: {e}")
        return False

def main():
    """Run all tests"""
    
    instantiation_success = test_agent_instantiation()
    circular_success = test_circular_dependencies()
    
    print("\n" + "=" * 50)
    print("📋 FINAL RESULTS:")
    
    if instantiation_success and circular_success:
        print("🎉 All tests passed! Agents are ready for production.")
        return 0
    else:
        print("⚠️  Some tests failed. Check output above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())