#!/usr/bin/env python3
"""
Generate secure secrets for HODOS Marketing Platform

Usage:
    python backend/scripts/generate_secrets.py
    
This will generate all required secrets and show you how to add them to your .env file.
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.security import SecretGenerator, SecurityValidator
import argparse


def generate_env_secrets():
    """Generate all secrets needed for .env file"""
    print("🔐 HODOS Marketing Platform - Secret Generator")
    print("=" * 60)
    print("\nGenerated secrets for your .env file:")
    print("(Copy and paste these into your .env file)\n")
    
    # Core secrets
    print("# === SECURITY SECRETS ===")
    print(f"SECRET_KEY={SecretGenerator.generate_secret_key()}")
    print()
    
    # Webhook secrets
    print("# === WEBHOOK SECRETS ===")
    print(f"STRIPE_WEBHOOK_SECRET={SecretGenerator.generate_webhook_secret()}")
    print(f"GHL_WEBHOOK_SECRET={SecretGenerator.generate_webhook_secret()}")
    print(f"SLACK_SIGNING_SECRET={SecretGenerator.generate_webhook_secret()}")
    print()
    
    # Example API keys (for reference)
    print("# === EXAMPLE API KEYS (for your reference) ===")
    print(f"# Example HODOS API Key: {SecretGenerator.generate_api_key()}")
    print(f"# Example Client Secret: {SecretGenerator.generate_api_key('client', 48)}")
    print()
    
    # Database password
    print("# === DATABASE PASSWORD ===")
    db_password = SecretGenerator.generate_password(
        length=24,
        include_special=True,
        exclude_ambiguous=True
    )
    print(f"# PostgreSQL Password: {db_password}")
    print(f"# DATABASE_URL=postgresql+asyncpg://hodos:{db_password}@localhost:5432/hodos_db")
    print()
    
    # Security recommendations
    print("# === SECURITY RECOMMENDATIONS ===")
    print("# 1. Never commit these secrets to version control")
    print("# 2. Use different secrets for each environment (dev, staging, prod)")
    print("# 3. Rotate secrets regularly (every 90 days)")
    print("# 4. Store production secrets in a secure vault (AWS Secrets Manager, etc.)")
    print("# 5. Enable audit logging for secret access")
    print()
    
    # Additional passwords
    print("# === ADDITIONAL SECURE PASSWORDS ===")
    print(f"# Admin Password: {SecretGenerator.generate_password(20)}")
    print(f"# Service Account: {SecretGenerator.generate_password(24)}")
    print()
    
    print("✅ Secrets generated successfully!")
    print("\n⚠️  IMPORTANT: These secrets are shown only once. Copy them now!")


def validate_env_file(env_path: str = ".env"):
    """Validate existing .env file for security issues"""
    print(f"\n🔍 Validating {env_path} file...")
    print("=" * 60)
    
    if not os.path.exists(env_path):
        print(f"❌ {env_path} file not found")
        return
    
    issues = []
    with open(env_path, 'r') as f:
        lines = f.readlines()
    
    # Check for common security issues
    for i, line in enumerate(lines, 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
            
        if '=' in line:
            key, value = line.split('=', 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            
            # Check for placeholder values
            if key == "SECRET_KEY":
                if not SecurityValidator.is_production_ready_secret(value):
                    issues.append(f"Line {i}: SECRET_KEY appears to be a placeholder")
            
            # Check for exposed secrets in common keys
            sensitive_keys = [
                "PASSWORD", "SECRET", "KEY", "TOKEN", "PRIVATE"
            ]
            
            for sensitive in sensitive_keys:
                if sensitive in key.upper():
                    if value and len(value) < 20:
                        issues.append(f"Line {i}: {key} might be too short or insecure")
                    
                    placeholder_values = [
                        "your", "change", "example", "test", "demo",
                        "xxx", "placeholder", "todo", "fixme"
                    ]
                    if any(p in value.lower() for p in placeholder_values):
                        issues.append(f"Line {i}: {key} appears to contain a placeholder value")
    
    if issues:
        print("⚠️  Security issues found:")
        for issue in issues:
            print(f"  - {issue}")
    else:
        print("✅ No obvious security issues found")
    
    print("\n📋 Security checklist:")
    print("  [ ] All secrets are unique and randomly generated")
    print("  [ ] No default or example values are used")
    print("  [ ] Secrets are at least 32 characters long")
    print("  [ ] Different secrets for each environment")
    print("  [ ] .env file is in .gitignore")
    print("  [ ] Production secrets stored securely (not in .env)")


def main():
    parser = argparse.ArgumentParser(
        description="Generate and validate secrets for HODOS Marketing Platform"
    )
    parser.add_argument(
        "--validate",
        help="Validate existing .env file",
        action="store_true"
    )
    parser.add_argument(
        "--env-file",
        help="Path to .env file (default: .env)",
        default=".env"
    )
    
    args = parser.parse_args()
    
    if args.validate:
        validate_env_file(args.env_file)
    else:
        generate_env_secrets()
        
        print("\n" + "=" * 60)
        print("Next steps:")
        print("1. Copy the generated secrets to your .env file")
        print("2. Run with --validate to check your .env file:")
        print("   python backend/scripts/generate_secrets.py --validate")


if __name__ == "__main__":
    main()