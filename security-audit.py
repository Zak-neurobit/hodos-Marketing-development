#!/usr/bin/env python3
"""
HODOS Marketing Platform - Security Audit Script
Validates that the platform is production-ready and secure.
"""

import os
import re
import sys
import json
import subprocess
from pathlib import Path
from typing import List, Dict, Any

class SecurityAudit:
    def __init__(self, project_root: str):
        self.project_root = Path(project_root)
        self.issues = []
        self.warnings = []
        self.passed = []
        
    def log_issue(self, category: str, message: str, severity: str = "HIGH"):
        self.issues.append({
            "category": category,
            "message": message,
            "severity": severity
        })
        
    def log_warning(self, category: str, message: str):
        self.warnings.append({
            "category": category,
            "message": message
        })
        
    def log_pass(self, category: str, message: str):
        self.passed.append({
            "category": category,
            "message": message
        })
    
    def check_environment_config(self):
        """Check environment configuration security"""
        print("🔒 Checking environment configuration...")
        
        env_file = self.project_root / "backend" / ".env"
        env_prod_file = self.project_root / "backend" / ".env.production"
        
        if not env_file.exists() and not env_prod_file.exists():
            self.log_issue("Environment", "No .env or .env.production file found")
            return
        
        # Check if using production template
        if env_file.exists():
            with open(env_file, 'r') as f:
                content = f.read()
                
            # Check for production environment
            if "ENVIRONMENT=production" not in content:
                self.log_issue("Environment", "ENVIRONMENT must be set to 'production'")
            else:
                self.log_pass("Environment", "Environment correctly set to production")
                
            # Check for debug mode
            if "DEBUG=True" in content or "DEBUG=true" in content:
                self.log_issue("Environment", "DEBUG must be False in production")
            else:
                self.log_pass("Environment", "DEBUG correctly disabled")
                
            # Check for strong secret key
            secret_match = re.search(r'SECRET_KEY=(.+)', content)
            if not secret_match:
                self.log_issue("Security", "SECRET_KEY not found in environment")
            elif len(secret_match.group(1).strip()) < 32:
                self.log_issue("Security", "SECRET_KEY too short (minimum 32 characters)")
            elif "your_production_secret_key_here" in secret_match.group(1):
                self.log_issue("Security", "SECRET_KEY still using default placeholder")
            else:
                self.log_pass("Security", "SECRET_KEY properly configured")
                
            # Check database URL
            if "sqlite" in content.lower():
                self.log_issue("Database", "SQLite not supported in production")
            elif "postgresql" in content.lower():
                self.log_pass("Database", "PostgreSQL configured for production")
            else:
                self.log_warning("Database", "Database configuration unclear")
                
            # Check API keys
            required_keys = [
                "OPENAI_API_KEY",
                "STRIPE_SECRET_KEY",
                "GOOGLE_ADS_CLIENT_ID",
                "FACEBOOK_APP_ID"
            ]
            
            for key in required_keys:
                if f"{key}=" not in content or f"{key}=your_" in content:
                    self.log_warning("API Keys", f"{key} appears to be missing or using placeholder")
                else:
                    self.log_pass("API Keys", f"{key} configured")
    
    def check_mock_code_removed(self):
        """Check that all mock code has been removed"""
        print("🧹 Checking for mock code and test files...")
        
        # Files that should be removed in production
        mock_files = [
            "backend/mock_dependencies.py",
            "backend/test_simple.py",
            "backend/demo_*.py",
            "backend/migrate_*.py"
        ]
        
        for pattern in mock_files:
            files = list(self.project_root.glob(pattern))
            if files:
                for file in files:
                    self.log_issue("Mock Code", f"Mock/test file still present: {file.name}")
            else:
                self.log_pass("Mock Code", f"No mock files found for pattern: {pattern}")
        
        # Check for mock imports in code
        python_files = list((self.project_root / "backend").rglob("*.py"))
        for file in python_files:
            if file.name.startswith("test_") or file.name.startswith("demo_"):
                continue
                
            try:
                with open(file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                # Check for mock imports
                mock_patterns = [
                    r'from unittest.mock import',
                    r'import mock',
                    r'@mock\.',
                    r'Mock\(',
                    r'MagicMock\(',
                    r'# TODO',
                    r'# FIXME',
                    r'placeholder',
                    r'test_key',
                    r'fake_'
                ]
                
                for pattern in mock_patterns:
                    if re.search(pattern, content, re.IGNORECASE):
                        self.log_warning("Mock Code", f"Possible mock code in {file.relative_to(self.project_root)}: {pattern}")
                        
            except Exception as e:
                self.log_warning("File Read", f"Could not read {file}: {e}")
    
    def check_import_issues(self):
        """Check for import issues"""
        print("📦 Checking imports...")
        
        python_files = list((self.project_root / "backend").rglob("*.py"))
        for file in python_files:
            if file.name.startswith("test_"):
                continue
                
            try:
                with open(file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                # Check for backend. prefix imports
                if re.search(r'from backend\.', content):
                    self.log_issue("Imports", f"Deprecated 'backend.' import in {file.relative_to(self.project_root)}")
                    
                # Check for undefined Agent imports
                if re.search(r'from.*import.*Agent[^A-Za-z]', content) and 'BaseAgent' not in content:
                    agent_line = re.search(r'.*Agent.*', content)
                    if agent_line and 'Agent(' in content:
                        self.log_issue("Imports", f"Possible undefined Agent class in {file.relative_to(self.project_root)}")
                        
            except Exception as e:
                self.log_warning("File Read", f"Could not read {file}: {e}")
    
    def check_security_headers(self):
        """Check security configuration"""
        print("🛡️ Checking security configuration...")
        
        config_file = self.project_root / "backend" / "core" / "config_secure.py"
        if config_file.exists():
            with open(config_file, 'r') as f:
                content = f.read()
                
            # Check for security headers
            if "SECURITY_HEADERS_ENABLED: bool = True" in content:
                self.log_pass("Security", "Security headers enabled")
            else:
                self.log_warning("Security", "Security headers may not be enabled")
                
            # Check HSTS settings
            if "SECURITY_HSTS_MAX_AGE" in content:
                self.log_pass("Security", "HSTS configuration found")
            else:
                self.log_warning("Security", "HSTS configuration missing")
        else:
            self.log_issue("Security", "config_secure.py not found")
    
    def check_dependencies(self):
        """Check for insecure dependencies"""
        print("📋 Checking dependencies...")
        
        requirements_file = self.project_root / "backend" / "requirements.txt"
        if requirements_file.exists():
            with open(requirements_file, 'r') as f:
                content = f.read()
                
            # Check for development dependencies
            dev_packages = ["pytest", "mock", "faker", "debug"]
            for pkg in dev_packages:
                if pkg in content.lower():
                    self.log_warning("Dependencies", f"Development package '{pkg}' found in requirements.txt")
                    
            # Check for pinned versions
            lines = content.split('\n')
            unpinned = [line for line in lines if line.strip() and '==' not in line and line.strip().startswith('#') == False]
            if unpinned:
                self.log_warning("Dependencies", f"Unpinned dependencies found: {', '.join(unpinned[:3])}")
            else:
                self.log_pass("Dependencies", "All dependencies properly pinned")
        else:
            self.log_issue("Dependencies", "requirements.txt not found")
    
    def check_docker_security(self):
        """Check Docker configuration security"""
        print("🐳 Checking Docker security...")
        
        dockerfile = self.project_root / "backend" / "Dockerfile"
        if dockerfile.exists():
            with open(dockerfile, 'r') as f:
                content = f.read()
                
            # Check for non-root user
            if "USER " in content and "USER root" not in content:
                self.log_pass("Docker", "Non-root user configured")
            else:
                self.log_warning("Docker", "Docker container may be running as root")
                
            # Check for secret exposure
            if "ENV " in content and any(secret in content.upper() for secret in ["PASSWORD", "SECRET", "KEY"]):
                self.log_issue("Docker", "Possible secrets in Dockerfile ENV statements")
            else:
                self.log_pass("Docker", "No obvious secrets in Dockerfile")
        else:
            self.log_warning("Docker", "Dockerfile not found")
    
    def check_database_security(self):
        """Check database security configuration"""
        print("🗄️ Checking database security...")
        
        # Check for SQL injection patterns
        python_files = list((self.project_root / "backend").rglob("*.py"))
        for file in python_files:
            if file.name.startswith("test_"):
                continue
                
            try:
                with open(file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                # Look for dangerous SQL patterns
                dangerous_patterns = [
                    r'\.execute\s*\(\s*["\'].*%s.*["\']',  # String formatting in SQL
                    r'\.execute\s*\(\s*["\'].*\+.*["\']',  # String concatenation in SQL
                    r'f["\'].*SELECT.*{.*}.*["\']',        # f-string in SQL
                ]
                
                for pattern in dangerous_patterns:
                    if re.search(pattern, content, re.IGNORECASE | re.DOTALL):
                        self.log_issue("SQL Security", f"Possible SQL injection risk in {file.relative_to(self.project_root)}")
                        
            except Exception as e:
                self.log_warning("File Read", f"Could not read {file}: {e}")
    
    def generate_report(self):
        """Generate security audit report"""
        print("\n" + "="*60)
        print("🔍 HODOS MARKETING PLATFORM SECURITY AUDIT REPORT")
        print("="*60)
        
        print(f"\n✅ PASSED: {len(self.passed)} checks")
        for item in self.passed:
            print(f"   ✓ {item['category']}: {item['message']}")
        
        print(f"\n⚠️  WARNINGS: {len(self.warnings)} items")
        for item in self.warnings:
            print(f"   ⚠️  {item['category']}: {item['message']}")
        
        print(f"\n❌ ISSUES: {len(self.issues)} critical items")
        for item in self.issues:
            print(f"   ❌ [{item['severity']}] {item['category']}: {item['message']}")
        
        print("\n" + "="*60)
        
        if self.issues:
            print("🚨 PRODUCTION DEPLOYMENT BLOCKED")
            print("Please fix all critical issues before deploying to production.")
            return False
        elif self.warnings:
            print("⚠️  PRODUCTION DEPLOYMENT WITH WARNINGS")
            print("Consider addressing warnings before production deployment.")
            return True
        else:
            print("✅ PRODUCTION READY")
            print("Security audit passed. Platform is ready for production.")
            return True
    
    def run_audit(self):
        """Run complete security audit"""
        print("🔍 Starting HODOS Marketing Platform Security Audit...")
        print(f"📁 Project root: {self.project_root}")
        
        self.check_environment_config()
        self.check_mock_code_removed()
        self.check_import_issues()
        self.check_security_headers()
        self.check_dependencies()
        self.check_docker_security()
        self.check_database_security()
        
        return self.generate_report()

def main():
    """Main function"""
    if len(sys.argv) > 1:
        project_root = sys.argv[1]
    else:
        project_root = os.getcwd()
    
    audit = SecurityAudit(project_root)
    success = audit.run_audit()
    
    # Export results to JSON
    report_data = {
        "timestamp": "2025-01-30T12:00:00Z",
        "project_root": str(project_root),
        "passed": audit.passed,
        "warnings": audit.warnings,
        "issues": audit.issues,
        "production_ready": success
    }
    
    with open("security-audit-report.json", "w") as f:
        json.dump(report_data, f, indent=2)
    
    print(f"\n📄 Detailed report saved to: security-audit-report.json")
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()