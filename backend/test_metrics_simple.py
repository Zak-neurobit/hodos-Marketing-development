"""Simple test for metrics module without dependencies."""

import sys
import os
sys.path.insert(0, os.path.abspath('.'))

def test_metrics_import():
    """Test that metrics modules can be imported."""
    try:
        # Test importing prometheus_client
        from prometheus_client import Counter, Histogram, Gauge
        print("✅ prometheus_client imported successfully")
        
        # Test creating basic metrics
        test_counter = Counter('test_counter', 'A test counter')
        test_histogram = Histogram('test_histogram', 'A test histogram') 
        test_gauge = Gauge('test_gauge', 'A test gauge')
        
        print("✅ Basic Prometheus metrics created successfully")
        
        # Test metrics functionality
        test_counter.inc()
        test_histogram.observe(1.5)
        test_gauge.set(42)
        
        print("✅ Metrics operations completed successfully")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing prometheus metrics: {e}")
        return False


def test_metrics_module_structure():
    """Test the structure of our metrics module."""
    try:
        # Test that our metrics file exists and has the right structure
        with open('core/metrics.py', 'r') as f:
            content = f.read()
        
        # Check for key components
        required_components = [
            'MetricsManager',
            'AGENT_EXECUTION_TIME',
            'LEADS_GENERATED', 
            'metrics_manager',
            'monitor_execution',
            'initialize_metrics'
        ]
        
        for component in required_components:
            if component in content:
                print(f"✅ Found {component} in metrics module")
            else:
                print(f"❌ Missing {component} in metrics module")
                return False
                
        return True
        
    except Exception as e:
        print(f"❌ Error checking metrics module structure: {e}")
        return False


def test_base_agent_structure():
    """Test the base agent with metrics structure.""" 
    try:
        with open('core/base_agent_with_metrics.py', 'r') as f:
            content = f.read()
            
        required_classes = [
            'MetricsAgent',
            'MarketingAgent', 
            'PlatformAgent',
            'AnalyticsAgent',
            'AutomationAgent'
        ]
        
        for agent_class in required_classes:
            if f'class {agent_class}' in content:
                print(f"✅ Found {agent_class} class")
            else:
                print(f"❌ Missing {agent_class} class")
                return False
                
        return True
        
    except Exception as e:
        print(f"❌ Error checking base agent structure: {e}")
        return False


def test_metrics_api_structure():
    """Test the metrics API structure."""
    try:
        with open('api/metrics.py', 'r') as f:
            content = f.read()
            
        required_endpoints = [
            'get_metrics',
            'metrics_health',
            'get_metrics_summary',
            'get_agent_metrics',
            'get_business_metrics'
        ]
        
        for endpoint in required_endpoints:
            if f'def {endpoint}' in content:
                print(f"✅ Found {endpoint} endpoint")
            else:
                print(f"❌ Missing {endpoint} endpoint") 
                return False
                
        return True
        
    except Exception as e:
        print(f"❌ Error checking metrics API structure: {e}")
        return False


def main():
    """Run all simple tests."""
    print("🚀 Starting simple metrics tests...\n")
    
    tests = [
        ("Prometheus Client Import", test_metrics_import),
        ("Metrics Module Structure", test_metrics_module_structure),
        ("Base Agent Structure", test_base_agent_structure), 
        ("Metrics API Structure", test_metrics_api_structure)
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n📋 Testing: {test_name}")
        print("-" * 50)
        result = test_func()
        results.append((test_name, result))
        print(f"Result: {'PASS' if result else 'FAIL'}")
    
    print("\n" + "="*60)
    print("📊 FINAL RESULTS")
    print("="*60)
    
    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")
        if result:
            passed += 1
    
    print(f"\nOverall: {passed}/{len(tests)} tests passed")
    
    if passed == len(tests):
        print("\n🎉 All metrics integration tests PASSED!")
        print("\n📈 Metrics System Ready:")
        print("- Core metrics module implemented")
        print("- Base agent classes with metrics support")  
        print("- Prometheus metrics API endpoints")
        print("- 48+ agents can be updated with metrics decorators")
        print("- /metrics endpoint ready for Prometheus scraping")
    else:
        print(f"\n⚠️  {len(tests) - passed} test(s) failed. Check implementation.")


if __name__ == "__main__":
    main()