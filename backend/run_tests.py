#!/usr/bin/env python3
"""
Test runner script for HODOS Marketing API test suite.

Usage:
    python run_tests.py                    # Run all tests
    python run_tests.py --unit             # Run unit tests only
    python run_tests.py --integration      # Run integration tests
    python run_tests.py --performance      # Run performance tests
    python run_tests.py --security         # Run security tests
    python run_tests.py --smoke            # Run smoke tests
    python run_tests.py --coverage         # Generate detailed coverage report
    python run_tests.py --file <filename>  # Run specific test file
    python run_tests.py --parallel         # Run tests in parallel
"""

import argparse
import subprocess
import sys
import os
from pathlib import Path


class TestRunner:
    """Test runner with various options and configurations."""
    
    def __init__(self):
        self.base_path = Path(__file__).parent
        self.test_path = self.base_path / "tests"
        
    def run_all_tests(self, verbose=False):
        """Run all tests."""
        cmd = ["pytest", str(self.test_path)]
        if verbose:
            cmd.append("-v")
        return self._run_command(cmd)
    
    def run_unit_tests(self, verbose=False):
        """Run unit tests only."""
        cmd = ["pytest", str(self.test_path), "-m", "unit"]
        if verbose:
            cmd.append("-v")
        return self._run_command(cmd)
    
    def run_integration_tests(self, verbose=False):
        """Run integration tests."""
        cmd = ["pytest", str(self.test_path), "-m", "integration"]
        if verbose:
            cmd.append("-v")
        return self._run_command(cmd)
    
    def run_performance_tests(self, verbose=False):
        """Run performance tests."""
        cmd = ["pytest", str(self.test_path), "-m", "performance", "--durations=10"]
        if verbose:
            cmd.append("-v")
        return self._run_command(cmd)
    
    def run_security_tests(self, verbose=False):
        """Run security tests."""
        cmd = ["pytest", str(self.test_path), "-m", "security"]
        if verbose:
            cmd.append("-v")
        return self._run_command(cmd)
    
    def run_smoke_tests(self, verbose=False):
        """Run quick smoke tests."""
        cmd = ["pytest", str(self.test_path), "-m", "smoke", "--maxfail=1"]
        if verbose:
            cmd.append("-v")
        return self._run_command(cmd)
    
    def run_specific_file(self, filename, verbose=False):
        """Run tests in a specific file."""
        file_path = self.test_path / filename
        if not file_path.exists():
            print(f"Error: Test file {file_path} not found")
            return 1
        
        cmd = ["pytest", str(file_path)]
        if verbose:
            cmd.append("-v")
        return self._run_command(cmd)
    
    def run_with_coverage(self, verbose=False):
        """Run tests with detailed coverage report."""
        cmd = [
            "pytest",
            str(self.test_path),
            "--cov=backend",
            "--cov-report=html",
            "--cov-report=term-missing",
            "--cov-report=xml",
            "--cov-branch"
        ]
        if verbose:
            cmd.append("-v")
        
        result = self._run_command(cmd)
        
        if result == 0:
            print("\n✅ Coverage report generated:")
            print(f"   HTML: {self.base_path}/htmlcov/index.html")
            print(f"   XML: {self.base_path}/coverage.xml")
            
            # Open coverage report in browser (optional)
            if sys.platform == "darwin":  # macOS
                subprocess.run(["open", f"{self.base_path}/htmlcov/index.html"])
            elif sys.platform == "linux":
                subprocess.run(["xdg-open", f"{self.base_path}/htmlcov/index.html"])
        
        return result
    
    def run_parallel_tests(self, num_workers=4, verbose=False):
        """Run tests in parallel using pytest-xdist."""
        cmd = ["pytest", str(self.test_path), "-n", str(num_workers)]
        if verbose:
            cmd.append("-v")
        
        # Check if pytest-xdist is installed
        try:
            import pytest_xdist
        except ImportError:
            print("Error: pytest-xdist not installed. Install with: pip install pytest-xdist")
            return 1
        
        return self._run_command(cmd)
    
    def run_failed_tests(self, verbose=False):
        """Re-run only the tests that failed in the last run."""
        cmd = ["pytest", str(self.test_path), "--lf"]
        if verbose:
            cmd.append("-v")
        return self._run_command(cmd)
    
    def run_tests_matching_pattern(self, pattern, verbose=False):
        """Run tests matching a specific pattern."""
        cmd = ["pytest", str(self.test_path), "-k", pattern]
        if verbose:
            cmd.append("-v")
        return self._run_command(cmd)
    
    def generate_test_report(self):
        """Generate a comprehensive test report."""
        cmd = [
            "pytest",
            str(self.test_path),
            "--html=test_report.html",
            "--self-contained-html",
            "--json-report",
            "--json-report-file=test_report.json"
        ]
        
        # Check if pytest-html is installed
        try:
            import pytest_html
        except ImportError:
            print("Error: pytest-html not installed. Install with: pip install pytest-html")
            return 1
        
        result = self._run_command(cmd)
        
        if result == 0:
            print("\n✅ Test reports generated:")
            print(f"   HTML: {self.base_path}/test_report.html")
            print(f"   JSON: {self.base_path}/test_report.json")
        
        return result
    
    def _run_command(self, cmd):
        """Run a command and return the exit code."""
        print(f"Running: {' '.join(cmd)}\n")
        
        # Set PYTHONPATH to include backend directory
        env = os.environ.copy()
        env["PYTHONPATH"] = str(self.base_path)
        
        result = subprocess.run(cmd, cwd=self.base_path, env=env)
        return result.returncode
    
    def print_test_statistics(self):
        """Print test statistics and information."""
        print("📊 Test Statistics:")
        print("-" * 50)
        
        # Count test files
        test_files = list(self.test_path.glob("test_*.py"))
        print(f"Test files: {len(test_files)}")
        
        # Count test functions (approximate)
        test_count = 0
        for file in test_files:
            with open(file, "r") as f:
                content = f.read()
                test_count += content.count("def test_")
                test_count += content.count("async def test_")
        
        print(f"Approximate test count: {test_count}")
        
        # List test categories
        print("\nTest categories:")
        categories = ["unit", "integration", "performance", "security", "slow", "external"]
        for category in categories:
            print(f"  - {category}")
        
        print("\nRun 'pytest --markers' to see all available markers")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="HODOS Marketing API Test Runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    # Test selection arguments
    parser.add_argument("--all", action="store_true", help="Run all tests (default)")
    parser.add_argument("--unit", action="store_true", help="Run unit tests only")
    parser.add_argument("--integration", action="store_true", help="Run integration tests")
    parser.add_argument("--performance", action="store_true", help="Run performance tests")
    parser.add_argument("--security", action="store_true", help="Run security tests")
    parser.add_argument("--smoke", action="store_true", help="Run smoke tests")
    parser.add_argument("--failed", action="store_true", help="Re-run failed tests")
    
    # Test options
    parser.add_argument("--file", type=str, help="Run specific test file")
    parser.add_argument("--pattern", "-k", type=str, help="Run tests matching pattern")
    parser.add_argument("--coverage", action="store_true", help="Generate coverage report")
    parser.add_argument("--parallel", action="store_true", help="Run tests in parallel")
    parser.add_argument("--workers", type=int, default=4, help="Number of parallel workers")
    parser.add_argument("--report", action="store_true", help="Generate HTML test report")
    parser.add_argument("--stats", action="store_true", help="Show test statistics")
    
    # General options
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    runner = TestRunner()
    
    # Show statistics if requested
    if args.stats:
        runner.print_test_statistics()
        return 0
    
    # Determine which tests to run
    if args.unit:
        result = runner.run_unit_tests(args.verbose)
    elif args.integration:
        result = runner.run_integration_tests(args.verbose)
    elif args.performance:
        result = runner.run_performance_tests(args.verbose)
    elif args.security:
        result = runner.run_security_tests(args.verbose)
    elif args.smoke:
        result = runner.run_smoke_tests(args.verbose)
    elif args.failed:
        result = runner.run_failed_tests(args.verbose)
    elif args.file:
        result = runner.run_specific_file(args.file, args.verbose)
    elif args.pattern:
        result = runner.run_tests_matching_pattern(args.pattern, args.verbose)
    elif args.coverage:
        result = runner.run_with_coverage(args.verbose)
    elif args.parallel:
        result = runner.run_parallel_tests(args.workers, args.verbose)
    elif args.report:
        result = runner.generate_test_report()
    else:
        # Default: run all tests
        result = runner.run_all_tests(args.verbose)
    
    # Print result summary
    if result == 0:
        print("\n✅ All tests passed!")
    else:
        print(f"\n❌ Tests failed with exit code: {result}")
    
    return result


if __name__ == "__main__":
    sys.exit(main())