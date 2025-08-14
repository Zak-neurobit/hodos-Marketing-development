#!/usr/bin/env python3
"""
Security audit script for HODOS Marketing Platform

Checks for common security issues and exposed secrets.
"""

import os
import re
import sys
from pathlib import Path


class SecurityAuditor:
    """Audit codebase for security issues"""
    
    # Patterns that might indicate exposed secrets
    SECRET_PATTERNS = [
        (r'sk-[a-zA-Z0-9]{48}', 'OpenAI API Key'),
        (r'sk-proj-[a-zA-Z0-9\-_]{48,}', 'OpenAI Project API Key'),
        (r'AIza[0-9A-Za-z\-_]{35}', 'Google API Key'),
        (r'AKIA[0-9A-Z]{16}', 'AWS Access Key'),
        (r'(?i)aws(.{0,20})?[\'\"]\s*:\s*[\'\"][0-9a-zA-Z\/+=]{40}[\'\"]', 'AWS Secret Key'),
        (r'sk_live_[0-9a-zA-Z]{24,}', 'Stripe Live Key'),
        (r'sk_test_[0-9a-zA-Z]{24,}', 'Stripe Test Key'),
        (r'ghp_[0-9a-zA-Z]{36}', 'GitHub Personal Token'),
        (r'ghr_[0-9a-zA-Z]{36}', 'GitHub Refresh Token'),
        (r'(?i)facebook(.{0,20})?[\'\"]\s*:\s*[\'\"][0-9a-f]{32}[\'\"]', 'Facebook Secret'),
        (r'(?i)twitter(.{0,20})?[\'\"]\s*:\s*[\'\"][0-9a-zA-Z]{35,44}[\'\"]', 'Twitter Secret'),
        (r'(?i)github(.{0,20})?[\'\"]\s*:\s*[\'\"][0-9a-zA-Z]{35,40}[\'\"]', 'GitHub Secret'),
        (r'EAACEdEose0cBA[0-9A-Za-z]+', 'Facebook Access Token'),
        (r'SG\.[0-9A-Za-z\-_]{22}\.[0-9A-Za-z\-_]{43}', 'SendGrid API Key'),
        (r'(?i)mongodb\+srv:\/\/[^:]+:[^@]+@[^\/]+', 'MongoDB Connection String'),
        (r'postgres:\/\/[^:]+:[^@]+@[^\/]+', 'PostgreSQL Connection String'),
    ]
    
    # Files to skip
    SKIP_FILES = {
        '.git', 'node_modules', '__pycache__', '.pytest_cache',
        'venv', 'env', '.env.example', '*.pyc', '*.log'
    }
    
    def __init__(self, root_path: str):
        self.root_path = Path(root_path)
        self.issues = []
    
    def should_skip_file(self, file_path: Path) -> bool:
        """Check if file should be skipped"""
        # Skip if in skip list
        for skip in self.SKIP_FILES:
            if skip in str(file_path):
                return True
        
        # Skip binary files
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                f.read(1)
            return False
        except:
            return True
    
    def scan_file(self, file_path: Path):
        """Scan a single file for security issues"""
        if self.should_skip_file(file_path):
            return
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
            # Check for exposed secrets
            for pattern, name in self.SECRET_PATTERNS:
                matches = re.findall(pattern, content)
                if matches:
                    for match in matches:
                        # Don't report example or placeholder values
                        if not any(placeholder in match.lower() for placeholder in 
                                 ['your', 'example', 'test', 'demo', 'xxx', 'placeholder']):
                            self.issues.append({
                                'type': 'exposed_secret',
                                'severity': 'CRITICAL',
                                'file': str(file_path.relative_to(self.root_path)),
                                'issue': f'Possible {name} found',
                                'value': match[:20] + '...' if len(match) > 20 else match
                            })
            
            # Check for hardcoded passwords
            password_patterns = [
                r'password\s*=\s*["\']([^"\']+)["\']',
                r'PASSWORD\s*=\s*["\']([^"\']+)["\']',
                r'pass\s*=\s*["\']([^"\']+)["\']',
                r'pwd\s*=\s*["\']([^"\']+)["\']',
            ]
            
            for pattern in password_patterns:
                matches = re.findall(pattern, content, re.IGNORECASE)
                for match in matches:
                    if match and not any(p in match.lower() for p in 
                                       ['env', 'config', 'setting', 'getenv', 'environ']):
                        self.issues.append({
                            'type': 'hardcoded_password',
                            'severity': 'HIGH',
                            'file': str(file_path.relative_to(self.root_path)),
                            'issue': 'Hardcoded password found',
                            'value': match[:10] + '...' if len(match) > 10 else match
                        })
            
            # Check for insecure functions
            insecure_patterns = [
                (r'eval\s*\(', 'Use of eval() - potential code injection'),
                (r'exec\s*\(', 'Use of exec() - potential code injection'),
                (r'pickle\.loads?\s*\(', 'Use of pickle - potential code execution'),
                (r'os\.system\s*\(', 'Use of os.system() - use subprocess instead'),
                (r'shell\s*=\s*True', 'Shell injection risk - avoid shell=True'),
            ]
            
            for pattern, issue in insecure_patterns:
                if re.search(pattern, content):
                    self.issues.append({
                        'type': 'insecure_code',
                        'severity': 'MEDIUM',
                        'file': str(file_path.relative_to(self.root_path)),
                        'issue': issue,
                        'value': ''
                    })
                    
        except Exception as e:
            print(f"Error scanning {file_path}: {e}")
    
    def scan_directory(self, directory: Path = None):
        """Scan directory recursively"""
        if directory is None:
            directory = self.root_path
            
        for item in directory.iterdir():
            if item.is_file():
                self.scan_file(item)
            elif item.is_dir() and item.name not in self.SKIP_FILES:
                self.scan_directory(item)
    
    def check_env_files(self):
        """Special checks for .env files"""
        env_files = ['.env', '.env.local', '.env.production']
        
        for env_file in env_files:
            env_path = self.root_path / env_file
            if env_path.exists():
                # Check if it's in git
                git_check = os.popen(f'cd "{self.root_path}" && git ls-files {env_file}').read()
                if git_check.strip():
                    self.issues.append({
                        'type': 'env_in_git',
                        'severity': 'CRITICAL',
                        'file': env_file,
                        'issue': f'{env_file} is tracked by git!',
                        'value': 'Remove from git immediately'
                    })
    
    def generate_report(self):
        """Generate security report"""
        print("🔒 HODOS Marketing Security Audit Report")
        print("=" * 60)
        
        if not self.issues:
            print("✅ No security issues found!")
            return
        
        # Group by severity
        critical = [i for i in self.issues if i['severity'] == 'CRITICAL']
        high = [i for i in self.issues if i['severity'] == 'HIGH']
        medium = [i for i in self.issues if i['severity'] == 'MEDIUM']
        
        if critical:
            print(f"\n🚨 CRITICAL Issues ({len(critical)}):")
            for issue in critical:
                print(f"  - {issue['file']}: {issue['issue']}")
                if issue['value']:
                    print(f"    Found: {issue['value']}")
        
        if high:
            print(f"\n⚠️  HIGH Issues ({len(high)}):")
            for issue in high:
                print(f"  - {issue['file']}: {issue['issue']}")
                if issue['value']:
                    print(f"    Found: {issue['value']}")
        
        if medium:
            print(f"\n📋 MEDIUM Issues ({len(medium)}):")
            for issue in medium:
                print(f"  - {issue['file']}: {issue['issue']}")
        
        print("\n" + "=" * 60)
        print("📊 Summary:")
        print(f"  - Total issues: {len(self.issues)}")
        print(f"  - Critical: {len(critical)}")
        print(f"  - High: {len(high)}")
        print(f"  - Medium: {len(medium)}")
        
        if critical:
            print("\n⚠️  IMMEDIATE ACTION REQUIRED:")
            print("  1. Revoke any exposed API keys")
            print("  2. Remove secrets from code")
            print("  3. Rotate all credentials")
            print("  4. Check git history for exposed secrets")
            print("  5. Enable secret scanning in your repository")


def main():
    # Get project root
    script_dir = Path(__file__).parent
    project_root = script_dir.parent.parent  # Go up to project root
    
    print(f"Scanning: {project_root}")
    print()
    
    auditor = SecurityAuditor(project_root)
    
    # Check .env files first
    auditor.check_env_files()
    
    # Scan codebase
    auditor.scan_directory()
    
    # Generate report
    auditor.generate_report()
    
    # Return exit code based on critical issues
    critical_count = len([i for i in auditor.issues if i['severity'] == 'CRITICAL'])
    if critical_count > 0:
        print(f"\n❌ Audit failed with {critical_count} critical issues")
        sys.exit(1)
    else:
        print("\n✅ Audit passed (no critical issues)")
        sys.exit(0)


if __name__ == "__main__":
    main()