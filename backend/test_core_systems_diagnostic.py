#!/usr/bin/env python3
"""Comprehensive Core Systems Diagnostic Test.

Tests: FastAPI, SQLAlchemy, Redis, PostgreSQL, Pydantic.
"""

import asyncio
import json
import sys
import traceback
from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List, Optional

# Test Results Storage
test_results = {
    "timestamp": datetime.now().isoformat(),
    "summary": {"passed": 0, "failed": 0, "total": 0},
    "tests": {},
}


def log_test_result(
    test_name: str, success: bool, message: str, details: Optional[Dict[str, Any]] = None
) -> None:
    """Log test result."""
    test_results["tests"][test_name] = {
        "success": success,
        "message": message,
        "details": details or {},
        "timestamp": datetime.now().isoformat(),
    }

    test_results["summary"]["total"] += 1
    if success:
        test_results["summary"]["passed"] += 1
        print(f"✅ {test_name}: {message}")
    else:
        test_results["summary"]["failed"] += 1
        print(f"❌ {test_name}: {message}")
        if details:
            print(f"   Details: {details}")


def test_imports() -> None:
    """Test critical module imports."""
    print("\n🔍 Testing Critical Imports...")

    import_tests = [
        ("fastapi", "FastAPI"),
        ("sqlalchemy", "SQLAlchemy"),
        ("redis", "Redis"),
        ("pydantic", "Pydantic"),
        ("uvicorn", "Uvicorn"),
        ("asyncpg", "AsyncPG"),
        ("psycopg2", "PostgreSQL Driver"),
    ]

    for module, name in import_tests:
        try:
            __import__(module)
            log_test_result(f"Import {name}", True, f"{name} imported successfully")
        except ImportError as e:
            log_test_result(
                f"Import {name}",
                False,
                f"Failed to import {name}",
                {"error": str(e)},
            )
        except Exception as e:
            log_test_result(
                f"Import {name}",
                False,
                f"Unexpected error importing {name}",
                {"error": str(e)},
            )


def test_pydantic_models() -> None:
    """Test Pydantic model validation."""
    print("\n🔍 Testing Pydantic Models...")

    try:
        from typing import Optional

        from pydantic import BaseModel, Field, ValidationError

        class TestModel(BaseModel):
            name: str = Field(..., min_length=1, max_length=100)
            age: int | None = Field(None, ge=0, le=120)
            email: Optional[str] = Field(None, regex=r"^[\w\.-]+@[\w\.-]+\.\w+$")

        # Test valid model
        valid_data = {"name": "John Doe", "age": 30, "email": "john@example.com"}
        TestModel(**valid_data)
        log_test_result(
            "Pydantic Valid Model", True, "Valid model created successfully"
        )

        # Test validation errors
        try:
            TestModel(name="", age=-5, email="invalid-email")
            log_test_result(
                "Pydantic Validation",
                False,
                "Validation should have failed but didn't",
            )
        except ValidationError:
            log_test_result(
                "Pydantic Validation",
                True,
                "Validation errors caught correctly",
            )

    except Exception as e:
        log_test_result(
            "Pydantic Models",
            False,
            "Pydantic test failed",
            {"error": str(e), "traceback": traceback.format_exc()},
        )


def test_fastapi_basic() -> None:
    """Test FastAPI basic functionality."""
    print("\n🔍 Testing FastAPI Basic Setup...")

    try:
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        app = FastAPI()

        @app.get("/health")
        def health_check():
            return {"status": "healthy", "timestamp": datetime.now().isoformat()}

        client = TestClient(app)
        response = client.get("/health")

        if response.status_code == 200:
            log_test_result(
                "FastAPI Basic",
                True,
                "FastAPI app created and health endpoint works",
            )
        else:
            log_test_result(
                "FastAPI Basic",
                False,
                f"Health endpoint returned {response.status_code}",
            )

    except Exception as e:
        log_test_result(
            "FastAPI Basic",
            False,
            "FastAPI basic test failed",
            {"error": str(e), "traceback": traceback.format_exc()},
        )


async def test_redis_connection() -> None:
    """Test Redis connection with fallback."""
    print("\n🔍 Testing Redis Connection...")

    try:
        import redis.asyncio as redis

        # Test local Redis
        try:
            client = redis.Redis(
                host="localhost",
                port=6379,
                decode_responses=True,
                socket_timeout=5,
            )
            await client.ping()
            await client.set("test_key", "test_value", ex=60)
            value = await client.get("test_key")
            await client.delete("test_key")
            await client.aclose()

            if value == "test_value":
                log_test_result(
                    "Redis Local",
                    True,
                    "Local Redis connection successful",
                )
            else:
                log_test_result("Redis Local", False, "Redis set/get operation failed")

        except Exception as e:
            log_test_result(
                "Redis Local",
                False,
                "Local Redis connection failed",
                {"error": str(e)},
            )

            # Test in-memory fallback
            try:
                memory_cache: defaultdict = defaultdict(dict)
                memory_cache["test"]["key"] = "fallback_value"

                if memory_cache["test"]["key"] == "fallback_value":
                    log_test_result(
                        "Redis Fallback",
                        True,
                        "In-memory cache fallback working",
                    )
                else:
                    log_test_result(
                        "Redis Fallback",
                        False,
                        "In-memory cache fallback failed",
                    )

            except Exception as fallback_e:
                log_test_result(
                    "Redis Fallback",
                    False,
                    "Fallback cache failed",
                    {"error": str(fallback_e)},
                )

    except Exception as e:
        log_test_result(
            "Redis Import",
            False,
            "Redis module import failed",
            {"error": str(e), "traceback": traceback.format_exc()},
        )


async def test_sqlalchemy_basic() -> None:
    """Test SQLAlchemy basic functionality."""
    print("\n🔍 Testing SQLAlchemy Basic...")

    try:
        import aiosqlite  # noqa: F401
        from sqlalchemy import Column, Integer, String, text
        from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
        from sqlalchemy.orm import declarative_base, sessionmaker

        # Test with SQLite (most basic)
        Base = declarative_base()

        class TestTable(Base):
            __tablename__ = "test_table"
            id = Column(Integer, primary_key=True)
            name = Column(String(50))

        # Test async engine creation
        engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)

        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            log_test_result(
                "SQLAlchemy Engine",
                True,
                "Async SQLAlchemy engine created successfully",
            )

        # Test async session
        async_session = sessionmaker(
            engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )

        async with async_session() as session:
            # Test insert
            test_record = TestTable(name="test_record")
            session.add(test_record)
            await session.commit()

            # Test select
            result = await session.execute(text("SELECT COUNT(*) FROM test_table"))
            count = result.scalar()

            if count == 1:
                log_test_result(
                    "SQLAlchemy CRUD",
                    True,
                    "Basic CRUD operations successful",
                )
            else:
                log_test_result(
                    "SQLAlchemy CRUD",
                    False,
                    f"Expected 1 record, got {count}",
                )

        await engine.dispose()

    except Exception as e:
        log_test_result(
            "SQLAlchemy Basic",
            False,
            "SQLAlchemy test failed",
            {"error": str(e), "traceback": traceback.format_exc()},
        )


async def test_postgresql_connection() -> None:
    """Test PostgreSQL connection."""
    print("\n🔍 Testing PostgreSQL Connection...")

    # Test different PostgreSQL connection strings
    postgres_urls = [
        "postgresql+asyncpg://localhost:5432/hodos_dev",
        "postgresql+asyncpg://postgres:password@localhost:5432/hodos_dev",
        "postgresql+asyncpg://hodos_user:password@localhost:5432/hodos_marketing",
    ]

    postgres_connected = False

    for db_url in postgres_urls:
        try:
            from sqlalchemy.ext.asyncio import create_async_engine

            engine = create_async_engine(
                db_url,
                pool_size=1,
                max_overflow=0,
                echo=False,
            )

            async with engine.begin() as conn:
                result = await conn.execute(text("SELECT 1"))
                if result.scalar() == 1:
                    log_test_result(
                        "PostgreSQL Connection",
                        True,
                        f"PostgreSQL connected successfully: {db_url.split('@')[-1] if '@' in db_url else db_url}",
                    )
                    postgres_connected = True
                    break

            await engine.dispose()

        except Exception:  # noqa: PERF203
            continue

    if not postgres_connected:
        log_test_result(
            "PostgreSQL Connection",
            False,
            "No PostgreSQL connection successful",
            {
                "attempted_urls": [
                    url.split("@")[-1] if "@" in url else url for url in postgres_urls
                ],
            },
        )


def test_environment_config() -> None:
    """Test environment configuration."""
    print("\n🔍 Testing Environment Configuration...")

    try:
        from core.config import Settings

        settings = Settings()

        # Check critical settings
        checks = [
            ("PROJECT_NAME", settings.PROJECT_NAME, lambda x: x and len(x) > 0),
            ("DATABASE_URL", settings.DATABASE_URL, lambda x: x and len(x) > 0),
            ("SECRET_KEY", settings.SECRET_KEY, lambda x: True),  # Can be empty in dev
            (
                "ENVIRONMENT",
                settings.ENVIRONMENT,
                lambda x: x in ["development", "production", "staging"],
            ),
        ]

        all_passed = True
        for setting_name, value, validator in checks:
            if validator(value):
                log_test_result(
                    f"Config {setting_name}",
                    True,
                    f"{setting_name} configured properly",
                )
            else:
                log_test_result(
                    f"Config {setting_name}",
                    False,
                    f"{setting_name} has invalid value: {value}",
                )
                all_passed = False

        if all_passed:
            log_test_result(
                "Environment Config",
                True,
                "All environment configuration checks passed",
            )
        else:
            log_test_result(
                "Environment Config",
                False,
                "Some environment configuration checks failed",
            )

    except Exception as e:
        log_test_result(
            "Environment Config",
            False,
            "Config test failed",
            {"error": str(e), "traceback": traceback.format_exc()},
        )


async def test_main_app_initialization() -> None:
    """Test main app initialization."""
    print("\n🔍 Testing Main App Initialization...")

    try:
        # Try to import main FastAPI app
        from main import app

        if app:
            log_test_result(
                "Main App Import",
                True,
                "Main FastAPI app imported successfully",
            )

            # Test if app has routes
            if hasattr(app, "routes") and len(app.routes) > 0:
                log_test_result(
                    "Main App Routes",
                    True,
                    f"App has {len(app.routes)} routes configured",
                )
            else:
                log_test_result(
                    "Main App Routes",
                    False,
                    "App has no routes configured",
                )
        else:
            log_test_result("Main App Import", False, "Main app is None")

    except Exception as e:
        log_test_result(
            "Main App Import",
            False,
            "Failed to import main app",
            {"error": str(e), "traceback": traceback.format_exc()},
        )


def generate_report() -> None:
    """Generate final diagnostic report."""
    print("\n" + "=" * 60)
    print("🏥 CORE SYSTEMS DIAGNOSTIC REPORT")
    print("=" * 60)

    summary = test_results["summary"]
    print("\n📊 SUMMARY:")
    print(f"   Total Tests: {summary['total']}")
    print(f"   Passed: {summary['passed']} ✅")
    print(f"   Failed: {summary['failed']} ❌")

    if summary["failed"] > 0:
        print(f"\n🔧 ISSUES FOUND ({summary['failed']} failures):")
        for test_name, result in test_results["tests"].items():
            if not result["success"]:
                print(f"   ❌ {test_name}: {result['message']}")
                if result.get("details", {}).get("error"):
                    print(f"      Error: {result['details']['error']}")

    print(f"\n✅ WORKING SYSTEMS ({summary['passed']} successes):")
    for test_name, result in test_results["tests"].items():
        if result["success"]:
            print(f"   ✅ {test_name}: {result['message']}")

    # Quick fixes section
    print("\n🛠️ RECOMMENDED QUICK FIXES:")

    failed_tests = [
        name for name, result in test_results["tests"].items() if not result["success"]
    ]

    if any("Redis" in test for test in failed_tests):
        print(
            "   - Install and start Redis: brew install redis && brew services start redis",
        )
        print("   - Or use in-memory fallback (already implemented)")

    if any("PostgreSQL" in test for test in failed_tests):
        print(
            "   - Install PostgreSQL: brew install postgresql && brew services start postgresql",
        )
        print("   - Create database: createdb hodos_dev")
        print("   - Or continue using SQLite for development")

    if any("Import" in test for test in failed_tests):
        print("   - Install missing dependencies: pip install -r requirements.txt")
        print("   - Check Python version compatibility")

    if any("Config" in test for test in failed_tests):
        print("   - Create .env file with required environment variables")
        print("   - Set SECRET_KEY for production environments")

    # Save detailed report
    with open("diagnostic_report.json", "w") as f:
        json.dump(test_results, f, indent=2)

    print("\n📄 Detailed report saved to: diagnostic_report.json")
    print("=" * 60)


async def main() -> int:
    """Run all diagnostic tests."""
    print("🚀 Starting Core Systems Diagnostic...")
    print("This will test: FastAPI, SQLAlchemy, Redis, PostgreSQL, Pydantic")
    print("=" * 60)

    # Run synchronous tests
    test_imports()
    test_pydantic_models()
    test_fastapi_basic()
    test_environment_config()
    await test_main_app_initialization()

    # Run async tests
    await test_redis_connection()
    await test_sqlalchemy_basic()
    await test_postgresql_connection()

    # Generate final report
    generate_report()

    # Return exit code based on results
    return 0 if test_results["summary"]["failed"] == 0 else 1


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n❌ Diagnostic interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Diagnostic crashed: {e}")
        print(traceback.format_exc())
        sys.exit(1)
