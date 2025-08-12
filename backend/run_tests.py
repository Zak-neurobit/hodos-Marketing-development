#!/usr/bin/env python3
"""
Test Runner for HODOS Marketing Platform
Comprehensive test execution with coverage and reporting
"""

import sys
import os
import subprocess
from pathlib import Path


class TestRunner:
    """Orchestrate test execution with different configurations."""
    
    def __init__(self):
        self.root_dir = Path(__file__).parent
        self.test_dir = self.root_dir / "tests"
        
    def run_unit_tests(self):
        """Run only unit tests (fast)."""
        print("🧪 Running unit tests...")
        cmd = [
            "pytest",
            "-m", "unit",
            "--cov=.",
            "--cov-report=term-missing",
            "-v"
        ]
        return subprocess.run(cmd, cwd=self.root_dir).returncode
    
    def run_integration_tests(self):
        """Run integration tests."""
        print("🔗 Running integration tests...")
        cmd = [
            "pytest",
            "-m", "integration",
            "--cov=.",
            "--cov-report=term-missing",
            "-v"
        ]
        return subprocess.run(cmd, cwd=self.root_dir).returncode
    
    def run_all_tests(self):
        """Run all tests with full coverage report."""
        print("🚀 Running all tests...")
        cmd = [
            "pytest",
            "--cov=.",
            "--cov-branch",
            "--cov-report=term-missing",
            "--cov-report=html",
            "--cov-report=xml",
            "-v"
        ]
        return subprocess.run(cmd, cwd=self.root_dir).returncode
    
    def run_specific_test(self, test_path):
        """Run a specific test file or test case."""
        print(f"🎯 Running specific test: {test_path}")
        cmd = [
            "pytest",
            test_path,
            "-v",
            "-s"  # Show print statements
        ]
        return subprocess.run(cmd, cwd=self.root_dir).returncode
    
    def run_with_markers(self, markers):
        """Run tests with specific markers."""
        print(f"🏷️  Running tests with markers: {markers}")
        cmd = [
            "pytest",
            "-m", markers,
            "-v"
        ]
        return subprocess.run(cmd, cwd=self.root_dir).returncode
    
    def run_parallel(self, num_workers=4):
        """Run tests in parallel for faster execution."""
        print(f"⚡ Running tests in parallel ({num_workers} workers)...")
        cmd = [
            "pytest",
            "-n", str(num_workers),
            "--cov=.",
            "-v"
        ]
        return subprocess.run(cmd, cwd=self.root_dir).returncode
    
    def run_coverage_check(self):
        """Check coverage without running tests."""
        print("📊 Checking coverage...")
        cmd = ["coverage", "report", "--fail-under=80"]
        return subprocess.run(cmd, cwd=self.root_dir).returncode
    
    def run_type_check(self):
        """Run mypy type checking."""
        print("🔍 Running type checks...")
        cmd = ["mypy", ".", "--ignore-missing-imports"]
        return subprocess.run(cmd, cwd=self.root_dir).returncode
    
    def run_lint(self):
        """Run code linting."""
        print("✨ Running linters...")
        
        # Black formatting check
        black_cmd = ["black", ".", "--check"]
        black_result = subprocess.run(black_cmd, cwd=self.root_dir)
        
        # Flake8 linting
        flake8_cmd = ["flake8", ".", "--max-line-length=100", "--exclude=venv,migrations"]
        flake8_result = subprocess.run(flake8_cmd, cwd=self.root_dir)
        
        # isort import sorting check
        isort_cmd = ["isort", ".", "--check-only"]
        isort_result = subprocess.run(isort_cmd, cwd=self.root_dir)
        
        return max(black_result.returncode, flake8_result.returncode, isort_result.returncode)
    
    def run_security_check(self):
        """Run security checks."""
        print("🔒 Running security checks...")
        
        # Bandit security check
        bandit_cmd = ["bandit", "-r", ".", "-x", "./venv,./tests"]
        bandit_result = subprocess.run(bandit_cmd, cwd=self.root_dir)
        
        # Safety check for dependencies
        safety_cmd = ["safety", "check"]
        safety_result = subprocess.run(safety_cmd, cwd=self.root_dir)
        
        return max(bandit_result.returncode, safety_result.returncode)
    
    def generate_coverage_report(self):
        """Generate HTML coverage report."""
        print("📈 Generating coverage report...")
        subprocess.run(["coverage", "html"], cwd=self.root_dir)
        print(f"Coverage report generated at: {self.root_dir / 'htmlcov' / 'index.html'}")
    
    def run_ci_pipeline(self):
        """Run full CI pipeline (lint, type check, tests, coverage)."""
        print("🏗️  Running full CI pipeline...")
        
        steps = [
            ("Linting", self.run_lint),
            ("Type checking", self.run_type_check),
            ("Unit tests", self.run_unit_tests),
            ("Integration tests", self.run_integration_tests),
            ("All tests", self.run_all_tests),
            ("Security check", self.run_security_check),
        ]
        
        for step_name, step_func in steps:
            print(f"\n{'='*60}")
            print(f"Step: {step_name}")
            print('='*60)
            
            result = step_func()
            if result != 0:
                print(f"❌ {step_name} failed!")
                return result
            print(f"✅ {step_name} passed!")
        
        self.generate_coverage_report()
        print("\n🎉 All CI checks passed!")
        return 0


def main():
    """Main entry point for test runner."""
    runner = TestRunner()
    
    if len(sys.argv) < 2:
        print("Usage: python run_tests.py [command]")
        print("\nCommands:")
        print("  unit          - Run unit tests only")
        print("  integration   - Run integration tests only")
        print("  all           - Run all tests")
        print("  parallel      - Run tests in parallel")
        print("  coverage      - Check coverage")
        print("  lint          - Run linters")
        print("  type          - Run type checking")
        print("  security      - Run security checks")
        print("  ci            - Run full CI pipeline")
        print("  specific PATH - Run specific test file")
        print("  marker MARKER - Run tests with specific marker")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "unit":
        result = runner.run_unit_tests()
    elif command == "integration":
        result = runner.run_integration_tests()
    elif command == "all":
        result = runner.run_all_tests()
    elif command == "parallel":
        workers = int(sys.argv[2]) if len(sys.argv) > 2 else 4
        result = runner.run_parallel(workers)
    elif command == "coverage":
        result = runner.run_coverage_check()
    elif command == "lint":
        result = runner.run_lint()
    elif command == "type":
        result = runner.run_type_check()
    elif command == "security":
        result = runner.run_security_check()
    elif command == "ci":
        result = runner.run_ci_pipeline()
    elif command == "specific" and len(sys.argv) > 2:
        result = runner.run_specific_test(sys.argv[2])
    elif command == "marker" and len(sys.argv) > 2:
        result = runner.run_with_markers(sys.argv[2])
    else:
        print(f"Unknown command: {command}")
        result = 1
    
    sys.exit(result)


if __name__ == "__main__":
    main()