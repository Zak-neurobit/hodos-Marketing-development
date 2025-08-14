"""
Security Test Runner
Orchestrates comprehensive security testing of the HODOS Marketing Platform.
"""

import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional

import click
import pytest
from fastapi.testclient import TestClient

# Add the backend directory to the Python path
backend_dir = Path(__file__).parent.parent.parent
sys.path.insert(0, str(backend_dir))

from tests.security.security_scanner import AdvancedSecurityScanner, SecurityScanConfig
from tests.security.security_report import SecurityReportGenerator


@click.group()
def cli():
    """HODOS Marketing Platform Security Testing Suite"""
    pass


@cli.command()
@click.option('--target', default='http://localhost:8000', help='Target API URL')
@click.option('--output-dir', default='./security_reports', help='Output directory for reports')
@click.option('--severity', type=click.Choice(['ALL', 'CRITICAL', 'HIGH']), default='ALL', 
              help='Minimum severity level to report')
@click.option('--quick', is_flag=True, help='Run quick scan (fewer test cases)')
@click.option('--include-owasp', is_flag=True, default=True, help='Include OWASP Top 10 tests')
@click.option('--max-requests', default=100, help='Maximum requests per test')
@click.option('--delay', default=0.1, help='Delay between requests (seconds)')
@click.option('--config-file', help='Path to configuration file')
def scan(target, output_dir, severity, quick, include_owasp, max_requests, delay, config_file):
    """Run comprehensive security scan."""
    
    click.echo(f"🔍 Starting HODOS Marketing Platform Security Scan")
    click.echo(f"Target: {target}")
    click.echo(f"Output: {output_dir}")
    click.echo("=" * 60)
    
    # Load configuration
    config = _load_config(config_file, target, quick, max_requests, delay)
    
    # Create output directory
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    try:
        # Initialize client and scanner
        from main import app
        client = TestClient(app)
        scanner = AdvancedSecurityScanner(client, config)
        
        # Run scan
        click.echo("🚀 Running comprehensive security scan...")
        scan_results = asyncio.run(scanner.run_comprehensive_scan())
        
        # Filter results by severity
        if severity != 'ALL':
            scan_results['findings'] = _filter_by_severity(scan_results['findings'], severity)
        
        # Generate reports
        click.echo("📊 Generating security reports...")
        reporter = SecurityReportGenerator(output_dir)
        report_files = reporter.generate_comprehensive_report(scan_results)
        
        # Display summary
        _display_scan_summary(scan_results)
        
        # Display report file locations
        click.echo("\n📋 Generated Reports:")
        for report_type, file_path in report_files.items():
            click.echo(f"  {report_type}: {file_path}")
        
        # Return exit code based on findings
        critical_count = scan_results.get('summary', {}).get('severity_breakdown', {}).get('CRITICAL', 0)
        high_count = scan_results.get('summary', {}).get('severity_breakdown', {}).get('HIGH', 0)
        
        if critical_count > 0:
            click.echo(f"\n❌ CRITICAL: {critical_count} critical vulnerabilities found!")
            sys.exit(1)
        elif high_count > 0:
            click.echo(f"\n⚠️  WARNING: {high_count} high-severity vulnerabilities found!")
            sys.exit(1)
        else:
            click.echo(f"\n✅ Scan completed successfully!")
            sys.exit(0)
            
    except Exception as e:
        click.echo(f"\n❌ Error during security scan: {str(e)}")
        sys.exit(1)


@cli.command()
@click.option('--pattern', default='test_*_security.py', help='Test file pattern')
@click.option('--output-dir', default='./security_reports', help='Output directory')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
@click.option('--markers', help='Pytest markers to run (e.g., "security and not slow")')
def pytest_run(pattern, output_dir, verbose, markers):
    """Run security tests using pytest."""
    
    click.echo("🧪 Running security tests with pytest")
    click.echo("=" * 50)
    
    # Build pytest arguments
    pytest_args = [
        str(Path(__file__).parent),  # Test directory
        '-k', pattern.replace('.py', '').replace('test_', '').replace('*', ''),
        '--tb=short',
        '--junit-xml', f'{output_dir}/security_tests.xml',
        '--html', f'{output_dir}/security_tests.html',
        '--self-contained-html',
    ]
    
    if verbose:
        pytest_args.append('-v')
        
    if markers:
        pytest_args.extend(['-m', markers])
    
    # Run tests
    exit_code = pytest.main(pytest_args)
    
    if exit_code == 0:
        click.echo("✅ All security tests passed!")
    else:
        click.echo("❌ Some security tests failed!")
    
    sys.exit(exit_code)


@cli.command()
@click.option('--report-file', required=True, help='Security scan JSON report file')
@click.option('--output-dir', default='./security_reports', help='Output directory')
@click.option('--format', 'report_format', type=click.Choice(['html', 'pdf', 'json', 'sarif']), 
              default='html', help='Report format')
def report(report_file, output_dir, report_format):
    """Generate security report from scan results."""
    
    click.echo(f"📊 Generating security report from {report_file}")
    
    try:
        # Load scan results
        with open(report_file, 'r') as f:
            scan_results = json.load(f)
        
        # Generate report
        reporter = SecurityReportGenerator(output_dir)
        
        if report_format == 'html':
            report_files = reporter.generate_comprehensive_report(scan_results)
            click.echo("Generated HTML reports:")
            for report_type, file_path in report_files.items():
                if 'html' in file_path:
                    click.echo(f"  {file_path}")
        
        elif report_format == 'json':
            output_path = Path(output_dir) / f"security_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(output_path, 'w') as f:
                json.dump(scan_results, f, indent=2, default=str)
            click.echo(f"Generated JSON report: {output_path}")
        
        elif report_format == 'sarif':
            sarif_report = reporter.generate_sarif_report(scan_results)
            output_path = Path(output_dir) / f"security_scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sarif"
            with open(output_path, 'w') as f:
                json.dump(sarif_report, f, indent=2)
            click.echo(f"Generated SARIF report: {output_path}")
        
        click.echo("✅ Report generation completed!")
        
    except Exception as e:
        click.echo(f"❌ Error generating report: {str(e)}")
        sys.exit(1)


@cli.command()
@click.argument('category', type=click.Choice([
    'auth', 'authz', 'input', 'api', 'data', 'all'
]))
@click.option('--endpoint', help='Specific endpoint to test')
@click.option('--payload', help='Specific payload to test')
@click.option('--output-dir', default='./security_reports', help='Output directory')
def test_category(category, endpoint, payload, output_dir):
    """Test specific security category."""
    
    category_map = {
        'auth': 'Authentication Security',
        'authz': 'Authorization Security', 
        'input': 'Input Validation Security',
        'api': 'API Security',
        'data': 'Data Security',
        'all': 'All Security Categories'
    }
    
    click.echo(f"🎯 Testing {category_map[category]}")
    
    if category == 'all':
        # Run all categories
        for cat in ['auth', 'authz', 'input', 'api', 'data']:
            click.echo(f"\n--- Testing {category_map[cat]} ---")
            _run_category_tests(cat, endpoint, payload, output_dir)
    else:
        _run_category_tests(category, endpoint, payload, output_dir)
    
    click.echo("✅ Category testing completed!")


@cli.command()
@click.option('--config-template', default='security_config.json', 
              help='Generate configuration template')
def init():
    """Initialize security testing configuration."""
    
    click.echo("🔧 Initializing HODOS security testing configuration")
    
    # Generate configuration template
    config_template = {
        "target": {
            "base_url": "http://localhost:8000",
            "api_prefix": "/api/v1"
        },
        "authentication": {
            "test_user": {
                "username": "test@example.com",
                "password": "test_password"
            },
            "admin_user": {
                "username": "admin@example.com", 
                "password": "admin_password"
            }
        },
        "scan_settings": {
            "max_payloads_per_test": 20,
            "request_delay": 0.1,
            "timeout": 30,
            "respect_rate_limits": True,
            "max_requests_per_second": 10
        },
        "test_categories": {
            "test_authentication": True,
            "test_authorization": True,
            "test_input_validation": True,
            "test_api_security": True,
            "test_data_security": True
        },
        "compliance": {
            "owasp_top_10": True,
            "pci_dss": False,
            "gdpr": True,
            "iso_27001": False
        },
        "reporting": {
            "severity_threshold": "MEDIUM",
            "include_remediation": True,
            "include_compliance": True,
            "formats": ["html", "json", "sarif"]
        }
    }
    
    config_file = Path(config_template)
    with open(config_file, 'w') as f:
        json.dump(config_template, f, indent=2)
    
    click.echo(f"✅ Configuration template created: {config_file}")
    click.echo("Edit the configuration file and run: python run_security_tests.py scan --config-file security_config.json")


@cli.command()
@click.option('--format', 'output_format', type=click.Choice(['json', 'yaml', 'table']), 
              default='table', help='Output format')
def list_tests():
    """List available security tests."""
    
    click.echo("🔍 Available Security Tests:")
    click.echo("=" * 50)
    
    test_categories = {
        "Authentication Security": [
            "SQL Injection Authentication Bypass",
            "JWT Algorithm Confusion",
            "JWT Token Manipulation", 
            "Session Fixation",
            "Brute Force Protection",
            "Weak Password Policy",
            "Multi-Factor Authentication Bypass"
        ],
        "Authorization Security": [
            "Role-Based Access Control",
            "Privilege Escalation",
            "Insecure Direct Object References",
            "Cross-Tenant Data Access",
            "API Key Scope Validation",
            "Permission Inheritance"
        ],
        "Input Validation Security": [
            "Cross-Site Scripting (XSS)",
            "SQL Injection",
            "Command Injection",
            "Path Traversal",
            "XXE Injection",
            "Template Injection",
            "NoSQL Injection"
        ],
        "API Security": [
            "Rate Limiting",
            "CORS Configuration", 
            "Security Headers",
            "HTTP Method Security",
            "Content Type Validation",
            "API Versioning"
        ],
        "Data Security": [
            "Data Leakage",
            "PII Exposure",
            "Password Encryption",
            "Sensitive Data in Logs",
            "Data Retention Compliance",
            "Cross-Tenant Isolation"
        ]
    }
    
    if output_format == 'table':
        for category, tests in test_categories.items():
            click.echo(f"\n{category}:")
            for test in tests:
                click.echo(f"  • {test}")
    
    elif output_format == 'json':
        click.echo(json.dumps(test_categories, indent=2))
    
    elif output_format == 'yaml':
        import yaml
        click.echo(yaml.dump(test_categories, default_flow_style=False))


def _load_config(config_file: Optional[str], target: str, quick: bool, 
                max_requests: int, delay: float) -> SecurityScanConfig:
    """Load security scan configuration."""
    
    # Default configuration
    config = SecurityScanConfig(
        base_url=target,
        max_payloads_per_test=10 if quick else max_requests,
        request_delay=delay
    )
    
    # Load from file if provided
    if config_file and Path(config_file).exists():
        with open(config_file, 'r') as f:
            config_data = json.load(f)
            
        # Update config with file values
        if 'target' in config_data:
            config.base_url = config_data['target'].get('base_url', config.base_url)
            config.api_prefix = config_data['target'].get('api_prefix', config.api_prefix)
        
        if 'scan_settings' in config_data:
            settings = config_data['scan_settings']
            config.max_payloads_per_test = settings.get('max_payloads_per_test', config.max_payloads_per_test)
            config.request_delay = settings.get('request_delay', config.request_delay)
            config.timeout = settings.get('timeout', config.timeout)
            config.respect_rate_limits = settings.get('respect_rate_limits', config.respect_rate_limits)
        
        if 'authentication' in config_data:
            auth = config_data['authentication']
            if 'test_user' in auth:
                config.test_user_credentials = auth['test_user']
            if 'admin_user' in auth:
                config.admin_credentials = auth['admin_user']
    
    return config


def _filter_by_severity(findings: List[Dict[str, Any]], min_severity: str) -> List[Dict[str, Any]]:
    """Filter findings by minimum severity level."""
    severity_levels = {'CRITICAL': 0, 'HIGH': 1, 'MEDIUM': 2, 'LOW': 3, 'INFO': 4}
    min_level = severity_levels.get(min_severity, 0)
    
    return [
        finding for finding in findings
        if severity_levels.get(finding.get('severity', 'INFO'), 4) <= min_level
    ]


def _display_scan_summary(scan_results: Dict[str, Any]):
    """Display scan summary."""
    click.echo("\n📊 Security Scan Summary")
    click.echo("=" * 30)
    
    metadata = scan_results.get('scan_metadata', {})
    summary = scan_results.get('summary', {})
    
    click.echo(f"Target: {metadata.get('target', 'Unknown')}")
    click.echo(f"Endpoints Tested: {metadata.get('endpoints_tested', 0)}")
    click.echo(f"Duration: {metadata.get('duration_seconds', 0):.1f} seconds")
    click.echo(f"Total Findings: {summary.get('total_findings', 0)}")
    
    # Severity breakdown
    severity_breakdown = summary.get('severity_breakdown', {})
    if severity_breakdown:
        click.echo("\nSeverity Breakdown:")
        for severity in ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFO']:
            count = severity_breakdown.get(severity, 0)
            if count > 0:
                color = {
                    'CRITICAL': 'red',
                    'HIGH': 'yellow', 
                    'MEDIUM': 'blue',
                    'LOW': 'green',
                    'INFO': 'white'
                }.get(severity, 'white')
                click.echo(f"  {severity}: {count}", color=color)
    
    # Risk score
    risk_score = summary.get('risk_score', 0)
    click.echo(f"\nRisk Score: {risk_score:.1f}/10")
    
    if risk_score >= 8:
        click.echo("Risk Level: CRITICAL", color='red')
    elif risk_score >= 6:
        click.echo("Risk Level: HIGH", color='yellow')
    elif risk_score >= 4:
        click.echo("Risk Level: MEDIUM", color='blue')
    else:
        click.echo("Risk Level: LOW", color='green')


def _run_category_tests(category: str, endpoint: Optional[str], 
                       payload: Optional[str], output_dir: str):
    """Run tests for a specific category."""
    
    test_files = {
        'auth': 'test_authentication_security.py',
        'authz': 'test_authorization_security.py',
        'input': 'test_input_validation_security.py', 
        'api': 'test_api_security.py',
        'data': 'test_data_security.py'
    }
    
    test_file = test_files.get(category)
    if not test_file:
        click.echo(f"Unknown category: {category}")
        return
    
    # Build pytest arguments
    pytest_args = [
        str(Path(__file__).parent / test_file),
        '-v',
        '--tb=short',
        f'--junit-xml={output_dir}/{category}_tests.xml',
        f'--html={output_dir}/{category}_tests.html',
        '--self-contained-html'
    ]
    
    if endpoint:
        pytest_args.extend(['-k', f'test_{endpoint}'])
    
    # Run the tests
    exit_code = pytest.main(pytest_args)
    
    if exit_code == 0:
        click.echo(f"✅ {category.title()} tests passed!")
    else:
        click.echo(f"❌ {category.title()} tests failed!")


if __name__ == '__main__':
    cli()