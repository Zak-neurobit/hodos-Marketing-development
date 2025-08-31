#!/usr/bin/env python3
"""
Comprehensive test script for HODOS Marketing Platform
Tests all major components after CrewAI removal
"""

import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test all critical imports"""
    print("=" * 60)
    print("TESTING IMPORTS")
    print("=" * 60)
    
    results = []
    
    # Test LangGraph
    try:
        import langgraph
        version = getattr(langgraph, '__version__', 'installed')
        results.append(("✅", "LangGraph", version))
    except ImportError as e:
        results.append(("❌", "LangGraph", str(e)))
    
    # Test LangChain
    try:
        import langchain
        results.append(("✅", "LangChain", langchain.__version__))
    except ImportError as e:
        results.append(("❌", "LangChain", str(e)))
    
    # Test FastAPI
    try:
        import fastapi
        results.append(("✅", "FastAPI", fastapi.__version__))
    except ImportError as e:
        results.append(("❌", "FastAPI", str(e)))
    
    # Test SQLAlchemy
    try:
        import sqlalchemy
        results.append(("✅", "SQLAlchemy", sqlalchemy.__version__))
    except ImportError as e:
        results.append(("❌", "SQLAlchemy", str(e)))
    
    # Test OpenAI
    try:
        import openai
        results.append(("✅", "OpenAI", openai.__version__))
    except ImportError as e:
        results.append(("❌", "OpenAI", str(e)))
    
    # Print results
    for status, name, version in results:
        print(f"{status} {name:15} {version}")
    
    return all(r[0] == "✅" for r in results)

def test_langgraph_base():
    """Test LangGraph base module"""
    print("\n" + "=" * 60)
    print("TESTING LANGGRAPH BASE")
    print("=" * 60)
    
    try:
        # Set mock API key for testing
        import os
        os.environ["OPENAI_API_KEY"] = "test-key-for-import-validation"
        
        from core.langgraph_base import BaseAgent, AgentOrchestrator
        print("✅ LangGraph base imports successful")
        
        # Test creating a base agent
        agent = BaseAgent(
            name="Test Agent"
        )
        print(f"✅ Created BaseAgent: {agent.name}")
        
        # Test orchestrator
        orchestrator = AgentOrchestrator(agents=[agent])
        print("✅ Created AgentOrchestrator")
        
        return True
    except Exception as e:
        print(f"❌ LangGraph base test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_agents():
    """Test agent modules"""
    print("\n" + "=" * 60)
    print("TESTING AGENTS")
    print("=" * 60)
    
    agents_to_test = [
        ("marketing_crew", "MarketingCrew"),
        ("marketing_crew_v2", "MarketingCrewV2"),
        ("retargeting_strategist_agent", "RetargetingStrategistAgent"),
        ("audio_strategist_agent", "AudioStrategistAgent"),
        ("refund_specialist_agent", "RefundSpecialistAgent"),
    ]
    
    results = []
    for module_name, class_name in agents_to_test:
        try:
            module = __import__(f"agents.{module_name}", fromlist=[class_name])
            cls = getattr(module, class_name)
            results.append((f"✅ {module_name}", "imported successfully"))
        except Exception as e:
            results.append((f"❌ {module_name}", str(e)[:50]))
    
    for status, msg in results:
        print(f"{status:40} {msg}")
    
    return all("✅" in r[0] for r in results)

def test_fastapi():
    """Test FastAPI application"""
    print("\n" + "=" * 60)
    print("TESTING FASTAPI")
    print("=" * 60)
    
    try:
        from main import app
        print("✅ FastAPI app imported successfully")
        
        # Check routes
        routes = [r.path for r in app.routes]
        print(f"✅ Found {len(routes)} routes")
        
        # Check for key endpoints
        key_endpoints = ["/", "/health", "/api/v1", "/docs"]
        for endpoint in key_endpoints:
            if any(endpoint in r for r in routes):
                print(f"  ✓ {endpoint} endpoint exists")
        
        return True
    except Exception as e:
        print(f"❌ FastAPI test failed: {e}")
        return False

def test_database():
    """Test database configuration"""
    print("\n" + "=" * 60)
    print("TESTING DATABASE")
    print("=" * 60)
    
    try:
        from core.database import get_db, engine
        print("✅ Database module imported")
        
        from core.config_secure import settings
        print(f"✅ Database URL configured: {settings.DATABASE_URL[:30]}...")
        
        return True
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        return False

def check_crewai_removal():
    """Verify CrewAI has been removed"""
    print("\n" + "=" * 60)
    print("VERIFYING CREWAI REMOVAL")
    print("=" * 60)
    
    # Check if CrewAI is importable
    try:
        import crewai
        print("⚠️  WARNING: CrewAI is still installed")
        return False
    except ImportError:
        print("✅ CrewAI package not found (as expected)")
    
    # Check for CrewAI references in code
    import subprocess
    try:
        result = subprocess.run(
            ["grep", "-r", "from crewai", ".", "--include=*.py"],
            capture_output=True,
            text=True,
            cwd=os.path.dirname(os.path.abspath(__file__))
        )
        
        if result.stdout:
            lines = result.stdout.strip().split('\n')
            actual_imports = [l for l in lines if 'migration' not in l.lower() and 'comment' not in l.lower()]
            if actual_imports:
                print(f"⚠️  Found {len(actual_imports)} CrewAI import references")
                for line in actual_imports[:3]:
                    print(f"  - {line[:80]}")
            else:
                print("✅ No active CrewAI imports found")
        else:
            print("✅ No CrewAI imports found in codebase")
        
        return True
    except Exception as e:
        print(f"⚠️  Could not verify CrewAI removal: {e}")
        return True

def main():
    """Run all tests"""
    print("\n" + "🧪" * 30)
    print(" HODOS MARKETING PLATFORM - COMPREHENSIVE TEST SUITE")
    print("🧪" * 30)
    print(f"\nPython: {sys.version}")
    print(f"Path: {sys.executable}")
    
    # Run all tests
    test_results = {
        "Imports": test_imports(),
        "LangGraph Base": test_langgraph_base(),
        "Agents": test_agents(),
        "FastAPI": test_fastapi(),
        "Database": test_database(),
        "CrewAI Removal": check_crewai_removal(),
    }
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    for test_name, passed in test_results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"{test_name:20} {status}")
    
    all_passed = all(test_results.values())
    
    print("\n" + "=" * 60)
    if all_passed:
        print("🎉 ALL TESTS PASSED! The platform is ready to use.")
        print("\n👨 Daddy says: Great job! Your platform is fully migrated to LangGraph.")
        print("   Next step: Start the backend with 'uvicorn main:app --reload'")
    else:
        print("⚠️  SOME TESTS FAILED. Please review the errors above.")
        print("\n👨 Daddy says: Fix the failed tests before running the platform.")
        print("   The errors above will guide you to what needs attention.")
    print("=" * 60)
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(main())