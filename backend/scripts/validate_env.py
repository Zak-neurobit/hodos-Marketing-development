#!/usr/bin/env python3
"""
HODOS Marketing Platform - Environment Variables Validation Script

This script validates environment variables for security, completeness, and correctness.
Run this before deploying to any environment, especially production.

Usage:
    python scripts/validate_env.py [--env production|staging|development]
    python scripts/validate_env.py --check-security
    python scripts/validate_env.py --generate-secrets
"""

import os
import re
import sys
import secrets
import argparse
from pathlib import Path
from typing import Dict, List, Tuple, Any
from urllib.parse import urlparse

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from core.config import Settings
    from dotenv import load_dotenv
except ImportError as e:
    print(f"❌ Error importing dependencies: {e}")
    print("Make sure to run: pip install -r requirements.txt")
    sys.exit(1)


class EnvironmentValidator:
    """Comprehensive environment variable validator."""

    def __init__(self, env_file: str = ".env"):
        self.env_file = env_file
        self.errors = []
        self.warnings = []
        self.security_issues = []
        
        # Load environment variables
        if os.path.exists(env_file):
            load_dotenv(env_file)
        
        # Security patterns to detect
        self.insecure_patterns = [
            r"(password|secret|key|token).*=.*(test|demo|example|change|your|here|default)",
            r"sk-[a-zA-Z0-9]{20,}",  # OpenAI API keys
            r"xoxb-[0-9]+-[0-9]+-[0-9]+-[a-zA-Z0-9]{24}",  # Slack bot tokens
            r"AIza[0-9A-Za-z\\-_]{35}",  # Google API keys
        ]
        
        # Required variables by environment
        self.required_vars = {
            "development": [
                "SECRET_KEY", "DATABASE_URL", "OPENAI_API_KEY"
            ],
            "staging": [
                "SECRET_KEY", "DATABASE_URL", "OPENAI_API_KEY", "REDIS_URL",
                "SENTRY_DSN", "FRONTEND_URL"
            ],
            "production": [
                "SECRET_KEY", "DATABASE_URL", "OPENAI_API_KEY", "REDIS_URL",
                "SENTRY_DSN", "STRIPE_SECRET_KEY", "SENDGRID_API_KEY",
                "FRONTEND_URL", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"
            ]
        }

    def validate_all(self, environment: str = "development") -> bool:
        """Run all validation checks."""
        print(f"🔍 Validating environment: {environment}")
        print(f"📁 Using env file: {self.env_file}")
        print("=" * 60)
        
        # Run all checks
        self.check_required_variables(environment)
        self.check_security_issues()
        self.check_database_configuration()
        self.check_redis_configuration()
        self.check_api_keys()
        self.check_urls_and_origins()
        self.check_production_readiness(environment)
        
        # Report results
        self.print_results()
        
        return len(self.errors) == 0 and len(self.security_issues) == 0

    def check_required_variables(self, environment: str):
        """Check if all required variables are set."""
        print("🔑 Checking required variables...")
        
        required = self.required_vars.get(environment, [])
        
        for var in required:
            value = os.getenv(var)
            if not value:
                self.errors.append(f"Missing required variable: {var}")
            elif value in ["", "your-key-here", "change-me", "TODO"]:
                self.errors.append(f"Variable {var} has placeholder value: {value}")

    def check_security_issues(self):
        """Check for security issues in environment variables."""
        print("🛡️  Checking security issues...")
        
        # Check for exposed secrets in file content
        if os.path.exists(self.env_file):
            with open(self.env_file, 'r') as f:
                content = f.read()
                
                for pattern in self.insecure_patterns:
                    matches = re.finditer(pattern, content, re.IGNORECASE)
                    for match in matches:
                        line_num = content[:match.start()].count('\n') + 1
                        self.security_issues.append(
                            f"Line {line_num}: Potential exposed secret - {match.group()[:50]}..."
                        )
        
        # Check SECRET_KEY strength
        secret_key = os.getenv("SECRET_KEY", "")
        if secret_key:
            if len(secret_key) < 32:
                self.security_issues.append("SECRET_KEY is too short (minimum 32 characters)")
            
            # Check for common weak patterns
            weak_patterns = ["secret", "key", "change", "your", "example", "test", "demo"]
            if any(pattern in secret_key.lower() for pattern in weak_patterns):
                self.security_issues.append("SECRET_KEY appears to be a placeholder or weak")

    def check_database_configuration(self):
        """Check database configuration."""
        print("🗄️  Checking database configuration...")
        
        db_url = os.getenv("DATABASE_URL", "")
        if not db_url:
            self.errors.append("DATABASE_URL is not set")
            return
            
        try:
            parsed = urlparse(db_url)
            
            # Check scheme
            if parsed.scheme not in ["postgresql+asyncpg", "sqlite+aiosqlite", "mysql+aiomysql"]:
                self.warnings.append(f"Unusual database scheme: {parsed.scheme}")
            
            # Production checks
            environment = os.getenv("ENVIRONMENT", "development")
            if environment == "production":
                if "sqlite" in db_url:
                    self.warnings.append("SQLite is not recommended for production")
                
                if not parsed.password or len(parsed.password) < 12:
                    self.security_issues.append("Database password is weak or missing")
            
            # Connection pool settings
            pool_size = os.getenv("DB_POOL_SIZE")
            if pool_size and not pool_size.isdigit():
                self.errors.append("DB_POOL_SIZE must be a number")
                
        except Exception as e:
            self.errors.append(f"Invalid DATABASE_URL format: {e}")

    def check_redis_configuration(self):
        """Check Redis configuration."""
        print("📦 Checking Redis configuration...")
        
        redis_url = os.getenv("REDIS_URL", "")
        if not redis_url:
            self.warnings.append("REDIS_URL not set - caching will be disabled")
            return
            
        try:
            parsed = urlparse(redis_url)
            if parsed.scheme != "redis":
                self.errors.append(f"Invalid Redis scheme: {parsed.scheme}")
                
            # Check if Redis is accessible (basic validation)
            if parsed.hostname == "localhost" and parsed.port != 6379:
                self.warnings.append(f"Non-standard Redis port: {parsed.port}")
                
        except Exception as e:
            self.errors.append(f"Invalid REDIS_URL format: {e}")

    def check_api_keys(self):
        """Check API keys format and presence."""
        print("🔐 Checking API keys...")
        
        api_keys = {
            "OPENAI_API_KEY": r"sk-[a-zA-Z0-9\-_]{20,}",
            "STRIPE_SECRET_KEY": r"sk_(live|test)_[a-zA-Z0-9]{24,}",
            "STRIPE_PUBLISHABLE_KEY": r"pk_(live|test)_[a-zA-Z0-9]{24,}",
            "SENDGRID_API_KEY": r"SG\.[a-zA-Z0-9\-_]{22}\.[a-zA-Z0-9\-_]{43}",
        }
        
        for key_name, pattern in api_keys.items():
            value = os.getenv(key_name, "")
            if value and value != "your-key-here":
                if not re.match(pattern, value):
                    self.warnings.append(f"{key_name} format looks incorrect")

    def check_urls_and_origins(self):
        """Check URL formats and CORS origins."""
        print("🌐 Checking URLs and CORS origins...")
        
        urls_to_check = ["FRONTEND_URL", "API_URL"]
        
        for url_var in urls_to_check:
            url = os.getenv(url_var, "")
            if url:
                try:
                    parsed = urlparse(url)
                    if not parsed.scheme:
                        self.errors.append(f"{url_var} missing scheme (http/https)")
                    elif parsed.scheme not in ["http", "https"]:
                        self.warnings.append(f"{url_var} has unusual scheme: {parsed.scheme}")
                        
                    # Production URLs should use HTTPS
                    environment = os.getenv("ENVIRONMENT", "development")
                    if environment == "production" and parsed.scheme != "https":
                        self.security_issues.append(f"{url_var} should use HTTPS in production")
                        
                except Exception as e:
                    self.errors.append(f"Invalid {url_var} format: {e}")
        
        # Check CORS origins
        cors_origins = os.getenv("CORS_ORIGINS", "")
        if cors_origins:
            try:
                # Handle both JSON array and comma-separated formats
                if cors_origins.startswith("["):
                    import json
                    origins = json.loads(cors_origins)
                else:
                    origins = [origin.strip() for origin in cors_origins.split(",")]
                
                for origin in origins:
                    if origin == "*":
                        self.security_issues.append("CORS_ORIGINS should not use wildcard (*) in production")
                    elif not origin.startswith(("http://", "https://")):
                        self.warnings.append(f"CORS origin missing protocol: {origin}")
                        
            except Exception as e:
                self.errors.append(f"Invalid CORS_ORIGINS format: {e}")

    def check_production_readiness(self, environment: str):
        """Check production-specific settings."""
        if environment != "production":
            return
            
        print("🏭 Checking production readiness...")
        
        # Debug mode should be off
        debug = os.getenv("DEBUG", "").lower()
        if debug in ["true", "1", "yes"]:
            self.security_issues.append("DEBUG must be False in production")
        
        # Security settings
        session_secure = os.getenv("SESSION_COOKIE_SECURE", "").lower()
        if session_secure not in ["true", "1", "yes"]:
            self.security_issues.append("SESSION_COOKIE_SECURE should be True in production")
        
        # Monitoring
        if not os.getenv("SENTRY_DSN"):
            self.warnings.append("SENTRY_DSN not set - error tracking disabled")
        
        # Check password policy
        min_length = os.getenv("PASSWORD_MIN_LENGTH", "8")
        if int(min_length) < 12:
            self.security_issues.append("PASSWORD_MIN_LENGTH should be at least 12 for production")

    def print_results(self):
        """Print validation results."""
        print("\n" + "=" * 60)
        print("📋 VALIDATION RESULTS")
        print("=" * 60)
        
        if self.security_issues:
            print("\n🚨 SECURITY ISSUES (CRITICAL):")
            for issue in self.security_issues:
                print(f"   ❌ {issue}")
        
        if self.errors:
            print("\n❌ ERRORS:")
            for error in self.errors:
                print(f"   ❌ {error}")
        
        if self.warnings:
            print("\n⚠️  WARNINGS:")
            for warning in self.warnings:
                print(f"   ⚠️  {warning}")
        
        # Summary
        print(f"\n📊 SUMMARY:")
        print(f"   Security Issues: {len(self.security_issues)}")
        print(f"   Errors: {len(self.errors)}")
        print(f"   Warnings: {len(self.warnings)}")
        
        if len(self.errors) == 0 and len(self.security_issues) == 0:
            print("\n✅ Environment validation PASSED!")
        else:
            print("\n❌ Environment validation FAILED!")
            print("\nPlease fix all errors and security issues before proceeding.")

    def generate_secure_secrets(self):
        """Generate secure random secrets."""
        print("🔐 Generating secure secrets...")
        print("=" * 60)
        
        secrets_to_generate = {
            "SECRET_KEY": secrets.token_urlsafe(64),
            "JWT_SECRET_KEY": secrets.token_urlsafe(32),
            "ENCRYPTION_KEY": secrets.token_urlsafe(32),
            "WEBHOOK_SECRET": secrets.token_hex(16),
            "SESSION_SECRET": secrets.token_urlsafe(32),
        }
        
        print("Add these to your .env file:")
        print()
        for key, value in secrets_to_generate.items():
            print(f'{key}="{value}"')
        
        print()
        print("⚠️  Keep these secrets secure and never commit them to version control!")

    def check_file_security(self, file_path: str):
        """Check if env file has proper permissions."""
        if not os.path.exists(file_path):
            return
            
        # Check file permissions
        file_stat = os.stat(file_path)
        permissions = oct(file_stat.st_mode)[-3:]
        
        if permissions != "600":
            self.security_issues.append(
                f"Environment file {file_path} has insecure permissions: {permissions} "
                f"(should be 600). Run: chmod 600 {file_path}"
            )


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description="Validate HODOS Marketing environment variables"
    )
    parser.add_argument(
        "--env", 
        choices=["development", "staging", "production"], 
        default="development",
        help="Environment to validate for"
    )
    parser.add_argument(
        "--env-file", 
        default=".env",
        help="Path to environment file"
    )
    parser.add_argument(
        "--check-security", 
        action="store_true",
        help="Run security-focused checks only"
    )
    parser.add_argument(
        "--generate-secrets", 
        action="store_true",
        help="Generate secure random secrets"
    )
    
    args = parser.parse_args()
    
    validator = EnvironmentValidator(args.env_file)
    
    if args.generate_secrets:
        validator.generate_secure_secrets()
        return
    
    if args.check_security:
        print("🛡️  Running security-focused validation...")
        validator.check_security_issues()
        validator.check_file_security(args.env_file)
        validator.print_results()
    else:
        # Run full validation
        success = validator.validate_all(args.env)
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()