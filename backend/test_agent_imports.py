#!/usr/bin/env python3
"""Test script to verify all new agent imports work correctly"""

import sys
import traceback
from typing import List, Tuple

def test_import(module_name: str, class_name: str) -> Tuple[bool, str]:
    """Test importing a specific agent class"""
    try:
        module = __import__(f"agents.{module_name}", fromlist=[class_name])
        agent_class = getattr(module, class_name)
        return True, f"✅ {class_name} imported successfully"
    except ImportError as e:
        return False, f"❌ ImportError in {class_name}: {e}"
    except AttributeError as e:
        return False, f"❌ AttributeError in {class_name}: {e}"
    except Exception as e:
        return False, f"❌ Error in {class_name}: {e}"

def main():
    """Test all new agent imports"""
    agents_to_test = [
        ("brand_foundation_agent", "BrandFoundationAgent"),
        ("law_firm_marketing_agent", "LawFirmMarketingAgent"),
        ("multi_platform_orchestrator", "MultiPlatformOrchestrator"),
        ("enhanced_budget_optimizer", "EnhancedBudgetOptimizer"),
        ("agent_registry", "AgentRegistry")
    ]
    
    print("🔍 Testing Agent Imports")
    print("=" * 50)
    
    results: List[Tuple[bool, str]] = []
    
    for module_name, class_name in agents_to_test:
        success, message = test_import(module_name, class_name)
        results.append((success, message))
        print(message)
    
    print("\n" + "=" * 50)
    print("📊 SUMMARY:")
    
    successful = sum(1 for success, _ in results if success)
    total = len(results)
    
    print(f"Successful imports: {successful}/{total}")
    
    if successful == total:
        print("🎉 All imports successful!")
        return 0
    else:
        print("⚠️  Some imports failed!")
        return 1

if __name__ == "__main__":
    sys.exit(main())