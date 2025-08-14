#!/usr/bin/env python3
"""
Performance Test Runner for HODOS Marketing API
Supports multiple test scenarios with configuration-driven approach
"""

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


class PerformanceTestRunner:
    """Manages and executes performance tests with different configurations"""
    
    def __init__(self):
        self.base_dir = Path(__file__).parent
        self.config_dir = self.base_dir / "config"
        self.results_dir = self.base_dir / "results"
        self.results_dir.mkdir(exist_ok=True)
    
    def load_config(self, config_name: str) -> Dict:
        """Load test configuration from JSON file"""
        config_file = self.config_dir / f"{config_name}.json"
        if not config_file.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_file}")
        
        with open(config_file) as f:
            return json.load(f)
    
    def list_available_tests(self) -> List[str]:
        """List all available test configurations"""
        configs = []
        for config_file in self.config_dir.glob("*.json"):
            configs.append(config_file.stem)
        return sorted(configs)
    
    def validate_config(self, config: Dict) -> bool:
        """Validate test configuration"""
        required_fields = ["name", "test_file", "users", "spawn_rate", "run_time", "host"]
        
        for field in required_fields:
            if field not in config:
                print(f"❌ Missing required field: {field}")
                return False
        
        # Validate test file exists
        test_file = self.base_dir / config["test_file"]
        if not test_file.exists():
            print(f"❌ Test file not found: {test_file}")
            return False
        
        return True
    
    def prepare_environment(self, config: Dict) -> Dict[str, str]:
        """Prepare environment variables for the test"""
        env = os.environ.copy()
        
        # Set Locust-specific environment variables
        env["LOCUST_HOST"] = config["host"]
        env["LOCUST_USERS"] = str(config["users"])
        env["LOCUST_SPAWN_RATE"] = str(config["spawn_rate"])
        env["LOCUST_RUN_TIME"] = config["run_time"]
        
        # Set test-specific environment variables
        if "timeouts" in config:
            for timeout_name, timeout_value in config["timeouts"].items():
                env[f"LOCUST_TIMEOUT_{timeout_name.upper()}"] = str(timeout_value)
        
        return env
    
    def build_locust_command(self, config: Dict, results_dir: Path) -> List[str]:
        """Build Locust command with proper arguments"""
        test_file = self.base_dir / config["test_file"]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        cmd = [
            "locust",
            "-f", str(test_file),
            "--host", config["host"],
            "--users", str(config["users"]),
            "--spawn-rate", str(config["spawn_rate"]),
            "--run-time", config["run_time"],
            "--headless",
            "--only-summary"
        ]
        
        # Add HTML report generation
        if config.get("reporting", {}).get("generate_html", True):
            html_file = results_dir / f"{config['name'].lower().replace(' ', '_')}_{timestamp}.html"
            cmd.extend(["--html", str(html_file)])
        
        # Add CSV report generation
        if config.get("reporting", {}).get("save_csv", True):
            csv_prefix = results_dir / f"{config['name'].lower().replace(' ', '_')}_{timestamp}"
            cmd.extend(["--csv", str(csv_prefix)])
        
        # Add tags if specified
        if "tags" in config:
            for tag in config["tags"]:
                cmd.extend(["--tags", tag])
        
        # Add custom user distribution
        if "user_distribution" in config:
            for user_class, weight in config["user_distribution"].items():
                cmd.extend(["--weight", f"{user_class}={weight}"])
        
        return cmd
    
    def run_pre_test_checks(self, config: Dict) -> bool:
        """Run pre-test health checks"""
        print("🔍 Running pre-test checks...")
        
        # Check if target host is reachable
        import requests
        try:
            response = requests.get(f"{config['host']}/health", timeout=10)
            if response.status_code != 200:
                print(f"❌ Health check failed: {response.status_code}")
                return False
        except requests.exceptions.RequestException as e:
            print(f"❌ Cannot reach target host: {e}")
            return False
        
        # Check system resources
        import psutil
        cpu_percent = psutil.cpu_percent(interval=1)
        memory_percent = psutil.virtual_memory().percent
        
        if cpu_percent > 80:
            print(f"⚠️  High CPU usage: {cpu_percent}%")
        if memory_percent > 85:
            print(f"⚠️  High memory usage: {memory_percent}%")
        
        print("✅ Pre-test checks completed")
        return True
    
    def monitor_test_progress(self, process: subprocess.Popen) -> None:
        """Monitor test execution progress"""
        print("📊 Test execution started...")
        print("🔄 Monitoring progress (Ctrl+C to stop)...")
        
        try:
            while process.poll() is None:
                time.sleep(10)
                print(f"⏱️  Test still running... (PID: {process.pid})")
        except KeyboardInterrupt:
            print("\n⏹️  Stopping test...")
            process.terminate()
            try:
                process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                process.kill()
    
    def analyze_results(self, config: Dict, results_dir: Path) -> None:
        """Analyze test results and provide insights"""
        print("\n📈 Analyzing results...")
        
        # Find the most recent result files
        timestamp_pattern = datetime.now().strftime("%Y%m%d")
        result_files = list(results_dir.glob(f"*{timestamp_pattern}*"))
        
        if not result_files:
            print("❌ No result files found")
            return
        
        # Look for CSV stats file
        stats_file = None
        for file in result_files:
            if "_stats.csv" in file.name:
                stats_file = file
                break
        
        if stats_file:
            print(f"📊 Results saved to: {stats_file}")
            
            # Basic analysis
            try:
                import pandas as pd
                df = pd.read_csv(stats_file)
                
                if not df.empty:
                    print("\n🔍 Quick Analysis:")
                    print(f"  Total Requests: {df['Request Count'].sum()}")
                    print(f"  Total Failures: {df['Failure Count'].sum()}")
                    failure_rate = (df['Failure Count'].sum() / df['Request Count'].sum()) * 100
                    print(f"  Failure Rate: {failure_rate:.2f}%")
                    print(f"  Average Response Time: {df['Average Response Time'].mean():.2f}ms")
                    print(f"  95th Percentile: {df['95%'].mean():.2f}ms")
                    
                    # Check against expected metrics
                    if "expected_metrics" in config:
                        expected = config["expected_metrics"]
                        print("\n📏 Performance vs Expectations:")
                        
                        if "max_failure_rate" in expected:
                            if failure_rate <= expected["max_failure_rate"]:
                                print(f"  ✅ Failure Rate: {failure_rate:.2f}% ≤ {expected['max_failure_rate']}%")
                            else:
                                print(f"  ❌ Failure Rate: {failure_rate:.2f}% > {expected['max_failure_rate']}%")
                        
                        if "max_response_time_95p" in expected:
                            p95_avg = df['95%'].mean()
                            if p95_avg <= expected["max_response_time_95p"]:
                                print(f"  ✅ 95th Percentile: {p95_avg:.2f}ms ≤ {expected['max_response_time_95p']}ms")
                            else:
                                print(f"  ❌ 95th Percentile: {p95_avg:.2f}ms > {expected['max_response_time_95p']}ms")
            
            except ImportError:
                print("📊 Install pandas for detailed analysis: pip install pandas")
            except Exception as e:
                print(f"⚠️  Analysis error: {e}")
        
        # List all generated files
        print(f"\n📁 Generated files in {results_dir}:")
        for file in result_files:
            print(f"  - {file.name}")
    
    def run_test(self, config_name: str, dry_run: bool = False) -> bool:
        """Run a performance test with the specified configuration"""
        print(f"🚀 Starting performance test: {config_name}")
        
        # Load and validate configuration
        try:
            config = self.load_config(config_name)
        except FileNotFoundError as e:
            print(f"❌ {e}")
            return False
        
        if not self.validate_config(config):
            return False
        
        print(f"📋 Test Configuration:")
        print(f"  Name: {config['name']}")
        print(f"  Description: {config.get('description', 'N/A')}")
        print(f"  Users: {config['users']}")
        print(f"  Spawn Rate: {config['spawn_rate']}")
        print(f"  Duration: {config['run_time']}")
        print(f"  Target: {config['host']}")
        
        if dry_run:
            print("🔍 Dry run mode - would execute:")
            cmd = self.build_locust_command(config, self.results_dir)
            print(f"  {' '.join(cmd)}")
            return True
        
        # Run pre-test checks
        if not self.run_pre_test_checks(config):
            return False
        
        # Prepare environment and build command
        env = self.prepare_environment(config)
        cmd = self.build_locust_command(config, self.results_dir)
        
        # Execute test
        try:
            process = subprocess.Popen(
                cmd,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True
            )
            
            self.monitor_test_progress(process)
            
            stdout, stderr = process.communicate()
            
            if process.returncode == 0:
                print("✅ Test completed successfully!")
                print("\nTest Output:")
                print(stdout)
            else:
                print("❌ Test failed!")
                print("Error Output:")
                print(stderr)
                return False
            
            # Analyze results
            self.analyze_results(config, self.results_dir)
            
        except Exception as e:
            print(f"❌ Test execution error: {e}")
            return False
        
        return True
    
    def run_test_suite(self, test_names: List[str]) -> None:
        """Run multiple tests in sequence"""
        print(f"🎯 Running test suite with {len(test_names)} tests")
        
        results = {}
        for test_name in test_names:
            print(f"\n{'='*60}")
            success = self.run_test(test_name)
            results[test_name] = success
            
            if not success:
                print(f"❌ Test {test_name} failed, continuing with next test...")
        
        # Summary
        print(f"\n{'='*60}")
        print("📊 Test Suite Summary:")
        for test_name, success in results.items():
            status = "✅ PASSED" if success else "❌ FAILED"
            print(f"  {test_name}: {status}")


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description="Performance Test Runner for HODOS Marketing API",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_tests.py --list                    # List available tests
  python run_tests.py baseline_test             # Run baseline test
  python run_tests.py --dry-run spike_test      # Dry run spike test
  python run_tests.py --suite baseline_test stress_test  # Run multiple tests
        """
    )
    
    parser.add_argument("test_name", nargs="?", help="Name of the test configuration to run")
    parser.add_argument("--list", "-l", action="store_true", help="List available test configurations")
    parser.add_argument("--dry-run", "-d", action="store_true", help="Show what would be executed without running")
    parser.add_argument("--suite", "-s", nargs="+", help="Run multiple tests in sequence")
    
    args = parser.parse_args()
    
    runner = PerformanceTestRunner()
    
    if args.list:
        tests = runner.list_available_tests()
        print("Available performance test configurations:")
        for test in tests:
            try:
                config = runner.load_config(test)
                print(f"  {test}: {config.get('description', 'No description')}")
            except Exception:
                print(f"  {test}: (config error)")
        return
    
    if args.suite:
        runner.run_test_suite(args.suite)
        return
    
    if not args.test_name:
        parser.print_help()
        return
    
    success = runner.run_test(args.test_name, dry_run=args.dry_run)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()