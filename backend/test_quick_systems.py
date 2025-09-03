"""Quick core systems test without full app initialization."""

import asyncio
import importlib.util
import os


def test_basic_imports():
    """Test basic imports work."""
    print("Testing core imports...")

    results = {}

    # Test imports using importlib
    modules_to_test = [
        ("fastapi", "FastAPI"),
        ("sqlalchemy", "SQLAlchemy"),
        ("redis", "Redis"),
        ("pydantic", "Pydantic"),
    ]

    for module_name, display_name in modules_to_test:
        spec = importlib.util.find_spec(module_name)
        if spec is not None:
            results[display_name] = True
            print(f"✅ {display_name} works")
        else:
            results[display_name] = False
            print(f"❌ {display_name} failed")

    return results


async def test_database_direct():
    """Test database connection directly."""
    print("\nTesting database connection...")

    try:
        # Get database URL from environment
        from dotenv import load_dotenv
        from sqlalchemy import text
        from sqlalchemy.ext.asyncio import create_async_engine

        load_dotenv()

        database_url = os.getenv("DATABASE_URL")
        if not database_url:
            print("❌ DATABASE_URL not set")
            return False

        # Create engine
        engine = create_async_engine(database_url, echo=False)

        # Test connection
        async with engine.begin() as conn:
            result = await conn.execute(text("SELECT 1"))
            if result.scalar() == 1:
                print("✅ Database connection works")
                return True
    except Exception as e:
        print(f"❌ Database failed: {e}")

    return False


async def test_redis_direct():
    """Test Redis connection directly."""
    print("\nTesting Redis connection...")

    try:
        import redis.asyncio as redis_async
        from dotenv import load_dotenv

        load_dotenv()

        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")

        # Test connection
        client = redis_async.from_url(redis_url)
        await client.ping()
        await client.close()
        print("✅ Redis connection works")
        return True
    except Exception as e:
        print(f"❌ Redis failed: {e}")

    return False


async def main():
    """Run all tests."""
    print("=" * 60)
    print("QUICK CORE SYSTEMS TEST")
    print("=" * 60)

    # Test imports
    import_results = test_basic_imports()

    # Test connections
    db_result = await test_database_direct()
    redis_result = await test_redis_direct()

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)

    all_results = {
        **import_results,
        "Database": db_result,
        "Redis Connection": redis_result,
    }

    passed = sum(1 for v in all_results.values() if v)
    total = len(all_results)

    for name, result in all_results.items():
        status = "✅" if result else "❌"
        print(f"{name:20} {status}")

    print(f"\nScore: {passed}/{total} ({passed * 100 // total}%)")

    if passed == total:
        print("\n🎉 All systems operational!")
    else:
        failed = [k for k, v in all_results.items() if not v]
        print(f"\n⚠️  Failed: {', '.join(failed)}")


if __name__ == "__main__":
    asyncio.run(main())
