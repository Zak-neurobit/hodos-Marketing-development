#!/usr/bin/env python3
"""Validate HODOS Prometheus monitoring integration."""
import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Dict, List, Tuple


class PrometheusValidator:
    """Validates HODOS Prometheus monitoring setup."""

    def __init__(self):
        """Initialize the validator."""
        self.project_root = Path(__file__).parent
        self.backend_dir = self.project_root / "backend"
        self.docker_dir = self.project_root / "docker"
        self.issues = []
        self.warnings = []

    def validate_file_structure(self) -> bool:
        """Validate that all required files exist."""
        print("🔍 Validating file structure...")

        required_files = [
            "backend/api/metrics.py",
            "backend/core/metrics.py",
            "backend/main.py",
            "docker/docker-compose.monitoring.yml",
            "docker/grafana/prometheus/prometheus.yml",
            "docker/grafana/prometheus/alerts/system_alerts.yml",
            "docker/grafana/prometheus/alerts/agent_alerts.yml",
            "docker/grafana/prometheus/alerts/hodos_alerts.yml",
            "docker/grafana/alertmanager/alertmanager.yml",
        ]

        missing_files = []
        for file_path in required_files:
            full_path = self.project_root / file_path
            if not full_path.exists():
                missing_files.append(file_path)

        if missing_files:
            self.issues.extend([f"Missing file: {f}" for f in missing_files])
            return False

        print("✅ All required files exist")
        return True

    def validate_prometheus_config(self) -> bool:
        """Validate Prometheus configuration."""
        print("🔍 Validating Prometheus configuration...")

        config_path = self.docker_dir / "grafana" / "prometheus" / "prometheus.yml"
        try:
            with open(config_path) as f:
                config_content = f.read()

            # Check for required job configurations
            required_jobs = [
                "hodos-backend",
                "hodos-health",
                "hodos-redis",
                "node-exporter",
                "cadvisor",
            ]

            missing_jobs = []
            for job in required_jobs:
                if f"job_name: '{job}'" not in config_content:
                    missing_jobs.append(job)

            if missing_jobs:
                self.issues.extend([f"Missing Prometheus job: {j}" for j in missing_jobs])
                return False

            # Check for metrics endpoint
            if "metrics_path: '/metrics/'" not in config_content:
                self.issues.append("Main metrics endpoint not configured correctly")
                return False

            print("✅ Prometheus configuration is valid")
            return True

        except Exception as e:
            self.issues.append(f"Error reading Prometheus config: {e}")
            return False

    def validate_alert_rules(self) -> bool:
        """Validate alert rule files."""
        print("🔍 Validating alert rules...")

        alerts_dir = self.docker_dir / "grafana" / "prometheus" / "alerts"
        alert_files = list(alerts_dir.glob("*.yml"))

        if not alert_files:
            self.issues.append("No alert rule files found")
            return False

        # Check for HODOS-specific alerts
        hodos_alerts_file = alerts_dir / "hodos_alerts.yml"
        if not hodos_alerts_file.exists():
            self.issues.append("HODOS-specific alerts file missing")
            return False

        try:
            with open(hodos_alerts_file) as f:
                content = f.read()

            # Check for key alert groups
            required_alert_groups = [
                "hodos_error_rate_alerts",
                "hodos_rate_limiting_alerts",
                "hodos_authentication_alerts",
            ]

            missing_groups = []
            for group in required_alert_groups:
                if f"name: {group}" not in content:
                    missing_groups.append(group)

            if missing_groups:
                self.issues.extend([f"Missing alert group: {g}" for g in missing_groups])
                return False

            print("✅ Alert rules are configured")
            return True

        except Exception as e:
            self.issues.append(f"Error reading alert rules: {e}")
            return False

    def validate_docker_compose(self) -> bool:
        """Validate Docker Compose monitoring configuration."""
        print("🔍 Validating Docker Compose configuration...")

        compose_path = self.docker_dir / "docker-compose.monitoring.yml"
        try:
            with open(compose_path) as f:
                content = f.read()

            # Check for required services
            required_services = [
                "prometheus:",
                "grafana:",
                "redis-exporter:",
                "alertmanager:",
                "node-exporter:",
                "cadvisor:",
            ]

            missing_services = []
            for service in required_services:
                if service not in content:
                    missing_services.append(service.rstrip(":"))

            if missing_services:
                self.issues.extend([f"Missing Docker service: {s}" for s in missing_services])
                return False

            # Check for Redis exporter configuration
            if "oliver006/redis_exporter" not in content:
                self.issues.append("Redis exporter not configured")
                return False

            print("✅ Docker Compose configuration is valid")
            return True

        except Exception as e:
            self.issues.append(f"Error reading Docker Compose config: {e}")
            return False

    def validate_backend_integration(self) -> bool:
        """Validate backend integration."""
        print("🔍 Validating backend integration...")

        main_py_path = self.backend_dir / "main.py"
        try:
            with open(main_py_path) as f:
                content = f.read()

            # Check for metrics import
            if "from api import" in content and "metrics" not in content:
                self.issues.append("Metrics module not imported in main.py")
                return False

            # Check for metrics router inclusion
            if "metrics.router" not in content:
                self.issues.append("Metrics router not included in main.py")
                return False

            print("✅ Backend integration is complete")
            return True

        except Exception as e:
            self.issues.append(f"Error reading main.py: {e}")
            return False

    def check_metrics_endpoint_syntax(self) -> bool:
        """Check metrics endpoint implementation."""
        print("🔍 Checking metrics endpoint implementation...")

        try:
            # Test import without actually running the server
            sys.path.insert(0, str(self.backend_dir))

            # This is a syntax check, not a runtime test
            with open(self.backend_dir / "api" / "metrics.py") as f:
                content = f.read()

            # Check for required endpoint paths
            required_endpoints = [
                'router.get("/"',
                'router.get("/health")',
                'router.get("/summary")',
            ]

            missing_endpoints = []
            for endpoint in required_endpoints:
                if endpoint not in content:
                    missing_endpoints.append(endpoint)

            if missing_endpoints:
                self.issues.extend([f"Missing endpoint: {e}" for e in missing_endpoints])
                return False

            print("✅ Metrics endpoints are properly implemented")
            return True

        except Exception as e:
            self.issues.append(f"Error checking metrics implementation: {e}")
            return False

    def generate_startup_commands(self) -> List[str]:
        """Generate startup commands for the monitoring stack."""
        return [
            "# Step 1: Start the monitoring stack",
            "docker-compose -f docker/docker-compose.monitoring.yml up -d",
            "",
            "# Step 2: Start the HODOS backend (in a separate terminal)",
            "cd backend",
            "uvicorn main:app --host 0.0.0.0 --port 8001 --reload",
            "",
            "# Step 3: Verify metrics endpoints",
            "curl http://localhost:8001/metrics/",
            "curl http://localhost:8001/metrics/health",
            "curl http://localhost:8001/metrics/summary",
            "",
            "# Step 4: Access monitoring dashboards",
            "echo 'Prometheus: http://localhost:9090'",
            "echo 'Grafana: http://localhost:3000 (admin/hodos_admin_2025)'",
            "echo 'AlertManager: http://localhost:9093'",
        ]

    def generate_verification_tests(self) -> List[str]:
        """Generate verification test commands."""
        return [
            "# Verify Prometheus is scraping HODOS metrics",
            "curl -s 'http://localhost:9090/api/v1/query?query=up{job=\"hodos-backend\"}'",
            "",
            "# Check for HODOS-specific metrics",
            "curl -s 'http://localhost:9090/api/v1/query?query=hodos_agent_executions_total'",
            "",
            "# Verify alert rules are loaded",
            "curl -s 'http://localhost:9090/api/v1/rules'",
            "",
            "# Test Redis metrics",
            "curl -s 'http://localhost:9090/api/v1/query?query=redis_up'",
        ]

    def run_validation(self) -> bool:
        """Run all validation checks."""
        print("🚀 HODOS Prometheus Integration Validator")
        print("=" * 60)

        validation_checks = [
            ("File Structure", self.validate_file_structure),
            ("Prometheus Config", self.validate_prometheus_config),
            ("Alert Rules", self.validate_alert_rules),
            ("Docker Compose", self.validate_docker_compose),
            ("Backend Integration", self.validate_backend_integration),
            ("Metrics Endpoints", self.check_metrics_endpoint_syntax),
        ]

        all_passed = True
        for check_name, check_func in validation_checks:
            try:
                if not check_func():
                    all_passed = False
                    print(f"❌ {check_name} validation failed")
                else:
                    print(f"✅ {check_name} validation passed")
            except Exception as e:
                all_passed = False
                self.issues.append(f"{check_name} validation error: {e}")
                print(f"❌ {check_name} validation error: {e}")

        return all_passed

    def print_report(self):
        """Print the validation report."""
        print("\n" + "=" * 60)
        print("📊 VALIDATION REPORT")
        print("=" * 60)

        if not self.issues and not self.warnings:
            print("🎉 ALL VALIDATIONS PASSED!")
            print("✅ Prometheus monitoring is properly configured for HODOS")

            print("\n📋 NEXT STEPS:")
            print("=" * 30)
            startup_commands = self.generate_startup_commands()
            for cmd in startup_commands:
                print(cmd)

            print("\n🧪 VERIFICATION TESTS:")
            print("=" * 30)
            verification_tests = self.generate_verification_tests()
            for test in verification_tests:
                print(test)

            print("\n📊 EXPECTED METRICS:")
            print("=" * 30)
            expected_metrics = [
                "hodos_agent_executions_total - Total agent executions",
                "hodos_agent_execution_seconds - Agent execution times",
                "hodos_external_api_calls_total - External API calls",
                "hodos_leads_generated_total - Business metrics: leads",
                "hodos_conversions_total - Business metrics: conversions",
                "hodos_system_cpu_percent - System CPU usage",
                "hodos_system_memory_bytes - System memory usage",
                "redis_up - Redis availability",
                "redis_memory_used_bytes - Redis memory usage",
            ]
            for metric in expected_metrics:
                print(f"  📈 {metric}")

        else:
            print("❌ VALIDATION ISSUES FOUND:")
            for issue in self.issues:
                print(f"  🔴 {issue}")

            if self.warnings:
                print("\n⚠️ WARNINGS:")
                for warning in self.warnings:
                    print(f"  🟡 {warning}")

            print(f"\n📈 SUMMARY: {len(self.issues)} issues, {len(self.warnings)} warnings")
            return False

        return True


def main():
    """Main validation runner."""
    validator = PrometheusValidator()

    success = validator.run_validation()
    validator.print_report()

    if not success:
        print("\n❌ Fix the issues above before starting the monitoring stack.")
        sys.exit(1)
    else:
        print("\n🎉 Ready to start Prometheus monitoring for HODOS!")


if __name__ == "__main__":
    main()