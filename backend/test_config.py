#!/usr/bin/env python3
"""Test configuration loading.
"""

from core.config import settings

print("Testing configuration...")
print(f"DATABASE_URL: {settings.DATABASE_URL}")
print(f"OPENAI_API_KEY: {settings.OPENAI_API_KEY[:20]}..." if settings.OPENAI_API_KEY else "OPENAI_API_KEY: Not set")
print(f"OPENAI_MODEL: {settings.OPENAI_MODEL}")
print(f"CORS_ORIGINS: {settings.CORS_ORIGINS}")
print(f"SECRET_KEY: {settings.SECRET_KEY[:20]}...")

# Test OpenAI connection
if settings.OPENAI_API_KEY and settings.OPENAI_API_KEY != "sk-your-openai-key-here":
    print("\n✅ OpenAI API key is configured")
else:
    print("\n❌ OpenAI API key is NOT configured properly")
