#!/usr/bin/env python3
"""Development server runner without Docker dependencies."""

import os
import sys
import subprocess

def check_postgres():
    """Check if PostgreSQL is running locally."""
    try:
        import psycopg2
        conn = psycopg2.connect(
            dbname="postgres",
            user=os.environ.get("USER"),
            host="localhost",
            port="5432"
        )
        conn.close()
        return True
    except:
        return False

def main():
    # Set environment variables for local development
    os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./hodos_dev.db")
    os.environ.setdefault("REDIS_URL", "redis://localhost:6379")
    os.environ.setdefault("SECRET_KEY", "dev-secret-key-change-in-production")
    os.environ.setdefault("DEBUG", "True")
    os.environ.setdefault("OPENAI_API_KEY", "your-openai-key-here")
    
    print("🚀 Starting HODOS Marketing Backend in Development Mode")
    print("=" * 50)
    
    if check_postgres():
        print("✅ PostgreSQL detected - using PostgreSQL")
        os.environ["DATABASE_URL"] = "postgresql+asyncpg://localhost/hodos_dev"
    else:
        print("⚠️  PostgreSQL not found - using SQLite")
        print("   For production features, install PostgreSQL")
    
    print(f"📁 Database: {os.environ['DATABASE_URL']}")
    print(f"🔑 Secret Key: {'SET' if os.environ.get('SECRET_KEY') else 'NOT SET'}")
    print("=" * 50)
    
    # Run the server
    subprocess.run([
        sys.executable, "-m", "uvicorn", 
        "main:app", 
        "--reload", 
        "--host", "0.0.0.0", 
        "--port", "8000"
    ])

if __name__ == "__main__":
    main()