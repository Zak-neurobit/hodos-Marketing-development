#!/usr/bin/env python3
"""Quick Core Systems Diagnostic."""

import sys
import traceback


def test_basic_imports():
    """Test critical imports quickly."""
    print("🔍 Testing Critical Imports...")

    results = {"working": [], "broken": []}

    imports = [
        ("fastapi", "FastAPI"),
        ("sqlalchemy", "SQLAlchemy"),
        ("pydantic", "Pydantic"),
        ("redis", "Redis"),
        ("uvicorn", "Uvicorn"),
        ("asyncpg", "AsyncPG"),
        ("psycopg2", "PostgreSQL Driver"),
        ("openai", "OpenAI"),
    ]

    for module, name in imports:
        try:
            __import__(module)
            results["working"].append(name)
            print(f"✅ {name} - OK")
        except ImportError as e:
            results["broken"].append((name, str(e)))
            print(f"❌ {name} - Failed: {e}")

    return results


def test_config():
    """Test configuration loading."""
    print("\n🔍 Testing Configuration...")

    try:
        from core.config import Settings

        settings = Settings()
        print(f"✅ Config loaded - Project: {settings.PROJECT_NAME}")
        print(f"   Environment: {settings.ENVIRONMENT}")
        print(f"   Database: {settings.DATABASE_URL[:50]}...")
        return True
    except Exception as e:
        print(f"❌ Config failed: {e}")
        return False


def test_simple_fastapi():
    """Test FastAPI basic functionality."""
    print("\n🔍 Testing FastAPI...")

    try:
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        app = FastAPI()

        @app.get("/test")
        def test_endpoint():
            return {"status": "ok"}

        client = TestClient(app)
        response = client.get("/test")

        HTTP_OK = 200
        if response.status_code == HTTP_OK:
            print("✅ FastAPI - Basic functionality works")
            return True
        else:
            print(f"❌ FastAPI - Test endpoint returned {response.status_code}")
            return False

    except Exception as e:
        print(f"❌ FastAPI - Failed: {e}")
        return False


def test_database():
    """Test database connection."""
    print("\n🔍 Testing Database...")

    try:
        import asyncio

        from sqlalchemy import text
        from sqlalchemy.ext.asyncio import create_async_engine

        async def test_db():
            # Test SQLite first (simplest)
            engine = create_async_engine("sqlite+aiosqlite:///:memory:")
            async with engine.begin() as conn:
                result = await conn.execute(text("SELECT 1"))
                return result.scalar() == 1

        result = asyncio.run(test_db())
        if result:
            print("✅ Database - SQLite connection works")
            return True
        else:
            print("❌ Database - SQLite test failed")
            return False

    except Exception as e:
        print(f"❌ Database - Failed: {e}")
        return False


def test_redis():
    """Test Redis connection with fallback."""
    print("\n🔍 Testing Redis...")

    try:
        import asyncio

        import redis.asyncio as redis

        async def test_redis_connection():
            try:
                client = redis.Redis(host="localhost", port=6379, socket_timeout=2)
                await client.ping()
                await client.aclose()
                return True
            except Exception:
                return False

        result = asyncio.run(test_redis_connection())
        if result:
            print("✅ Redis - Connection works")
            return True
        else:
            print("⚠️  Redis - Connection failed, fallback available")
            return "fallback"

    except Exception as e:
        print(f"❌ Redis - Import failed: {e}")
        return False


def test_main_app():
    """Test main app import."""
    print("\n🔍 Testing Main App...")

    try:
        from main import app

        if app and hasattr(app, "routes"):
            route_count = len(app.routes)
            print(f"✅ Main App - Imported successfully ({route_count} routes)")
            return True
        else:
            print("❌ Main App - No routes found")
            return False

    except Exception as e:
        print(f"❌ Main App - Import failed: {e}")
        return False


def main():
    """Run quick diagnostic."""
    print("🚀 Quick Core Systems Diagnostic")
    print("=" * 50)

    # Run tests
    import_results = test_basic_imports()
    config_ok = test_config()
    fastapi_ok = test_simple_fastapi()
    db_ok = test_database()
    redis_ok = test_redis()
    app_ok = test_main_app()

    # Summary
    print("\n" + "=" * 50)
    print("📊 DIAGNOSTIC SUMMARY")
    print("=" * 50)

    print(f"\n✅ Working Dependencies ({len(import_results['working'])}):")
    for dep in import_results["working"]:
        print(f"   - {dep}")

    if import_results["broken"]:
        print(f"\n❌ Broken Dependencies ({len(import_results['broken'])}):")
        for dep, error in import_results["broken"]:
            print(f"   - {dep}: {error}")

    print("\n🔧 System Status:")
    print(f"   Config: {'✅ OK' if config_ok else '❌ Failed'}")
    print(f"   FastAPI: {'✅ OK' if fastapi_ok else '❌ Failed'}")
    print(f"   Database: {'✅ OK' if db_ok else '❌ Failed'}")
    redis_status = (
        "✅ OK" if redis_ok is True 
        else "⚠️ Fallback" if redis_ok == "fallback" 
        else "❌ Failed"
    )
    print(f"   Redis: {redis_status}")
    print(f"   Main App: {'✅ OK' if app_ok else '❌ Failed'}")

    # Quick fixes
    print("\n🛠️ QUICK FIXES:")
    if not config_ok:
        print("   - Check .env file and environment variables")
    if not fastapi_ok:
        print("   - Install FastAPI: pip install fastapi")
    if not db_ok:
        print("   - Install database deps: pip install sqlalchemy aiosqlite")
    if redis_ok is False:
        print("   - Install Redis: brew install redis && brew services start redis")
    if not app_ok:
        print("   - Check main.py imports and dependencies")

    redis_working = redis_ok in [True, "fallback"]
    working_systems = sum([config_ok, fastapi_ok, db_ok, redis_working, app_ok])
    total_systems = 5

    print(f"\n🎯 RESULT: {working_systems}/{total_systems} core systems functional")

    if working_systems >= 4:
        print("✅ System is mostly functional - ready for development")
        return 0
    elif working_systems >= 2:
        print("⚠️  System has issues but core functionality available")
        return 1
    else:
        print("❌ System has critical issues - needs fixes before use")
        return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n❌ Diagnostic interrupted")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Diagnostic failed: {e}")
        print(traceback.format_exc())
        sys.exit(1)
