#!/usr/bin/env python3
"""
Minimal test to check for SQLAlchemy table conflicts
"""

import sys
import traceback

sys.path.append("backend")

try:
    print("Testing basic imports...")
    
    print("Testing database imports...")
    from core.database import engine
    
    print("Testing model imports...")
    import models  # This should trigger any table conflicts
    
    print("Creating tables to check for conflicts...")
    from models import Base
    Base.metadata.create_all(engine)
    
    print("Success! No SQLAlchemy table conflicts found.")

except Exception as e:
    print(f"ERROR: {e}")
    traceback.print_exc()
