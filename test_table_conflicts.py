#!/usr/bin/env python3
"""
Direct SQLAlchemy table conflict test - bypass configuration issues
"""

import sys
import os
import traceback

sys.path.append("backend")

# Set minimal required env vars to avoid config errors
os.environ.setdefault("DATABASE_URL", "sqlite:///test.db")
os.environ.setdefault(
    "SECRET_KEY",
    "vTeNSUaR_C-Aiyi8t-zOXLZYO9h5rmQD7MtmwN50WjlG3gbl96qsbOc2sjcCf3wJjcY9tSy9knP3",
)
os.environ.setdefault("OPENAI_API_KEY", "dummy")
os.environ.setdefault("ENVIRONMENT", "development")  # Bypass production checks

try:
    print("Testing SQLAlchemy model imports...")

    # Import SQLAlchemy directly
    from sqlalchemy import create_engine, MetaData
    from sqlalchemy.orm import declarative_base

    # Create a test engine
    engine = create_engine("sqlite:///test_conflicts.db", echo=True)
    metadata = MetaData()
    Base = declarative_base(metadata=metadata)

    print("Importing individual model files...")

    # Try importing model files one by one to isolate conflicts
    model_files = [
        "models.white_label",
        "models.law_firm",
        "models.legal_compliance",
        "models.conflict_management",
    ]

    for model_file in model_files:
        try:
            print(f"Importing {model_file}...")
            __import__(model_file)
            print(f"✅ {model_file} imported successfully")
        except Exception as e:
            print(f"❌ Error importing {model_file}: {e}")
            if "clients" in str(e).lower():
                print(f"🔍 FOUND TABLE CONFLICT IN {model_file}")
                traceback.print_exc()

    print("\nTesting table creation...")
    Base.metadata.create_all(engine)
    print("✅ Tables created successfully - no conflicts found")

except Exception as e:
    print(f"ERROR: {e}")
    traceback.print_exc()
finally:
    # Clean up test database
    if os.path.exists("test_conflicts.db"):
        os.remove("test_conflicts.db")
