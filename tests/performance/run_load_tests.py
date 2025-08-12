"""
Load Testing Runner and Configuration
Orchestrates different load testing scenarios
"""

import os
import sys
import subprocess
import json
import time
from datetime import datetime
from typing import Dict, Any, List
import psutil
import requests
from dataclasses import dataclass
from enum import Enum


class LoadTestScenario(Enum):
    """Different load testing scenarios"""
    SMOKE = "smoke"  # Light load to verify basic functionality
    LOAD = "load"  # Normal expected load
    STRESS = "stress"  # Beyond normal capacity
    SPIKE = "spike"  # Sudden traffic increase
    SOAK = "soak"  # Extended duration test
    BREAKPOINT = "breakpoint"  # Find system limits


@dataclass
class TestConfiguration:
    """Load test configuration"""
    scenario: LoadTestScenario
    users: int
    spawn_rate: int
    duration: str
    host: str = "http://localhost:8000"
    
    def to_locust_args(self) -> List[str]:
        """Convert to Locust command line arguments"""
        args = [
            "-f", "locustfile.py",
            "--host", self.host,
            "--users", str(self.users),
            "--spawn-rate", str(self.spawn_rate),
            "--run-time", self.duration,
            "--headless",
            "--only-summary"
        ]
        
        # Add scenario-specific user classes
        if self.scenario == LoadTestScenario.SPIKE:
            args.extend(["--class-picker", "SpikeTestUser"])
        elif self.scenario == LoadTestScenario.SOAK:
            args.extend(["--class-picker", "SteadyLoadUser"])
            
        return args


class PerformanceMonitor:
    """Monitors system performance during tests"""
    
    def __init__(self):
        self.metrics = []
        self.start_time = None
        
    def start(self):
        """Start monitoring"""
        self.start_time = time.time()
        self.metrics = []
        
    def collect_metrics(self) -> Dict[str, Any]:
        """Collect current system metrics"""
        return {
            "timestamp": time.time() - self.start_time,
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_io": psutil.disk_io_counters()._asdict() if psutil.disk_io_counters() else {},
            "network_io": psutil.net_io_counters()._asdict() if psutil.net_io_counters() else {},
            "process_count": len(psutil.pids())
        }
    
    def record_metric(self):
        """Record current metrics"""
        self.metrics.append(self.collect_metrics())
        
    def get_summary(self) -> Dict[str, Any]:
        """Get performance summary"""
        if not self.metrics:
            return {}
            
        cpu_values = [m["cpu_percent"] for m in self.metrics]
        memory_values = [m["memory_percent"] for m in self.metrics]
        
        return {
            "duration": self.metrics[-1]["timestamp"],
            "cpu": {
                "avg": sum(cpu_values) / len(cpu_values),
                "max": max(cpu_values),
                "min": min(cpu_values)
            },
            "memory": {
                "avg": sum(memory_values) / len(memory_values),
                "max": max(memory_values),
                "min": min(memory_values)
            },
            "samples": len(self.metrics)
        }


class LoadTestRunner:
    """Orchestrates load testing execution"""
    
    def __init__(self, results_dir: str = "test_results"):
        self.results_dir = results_dir
        self.monitor = PerformanceMonitor()
        os.makedirs(results_dir, exist_ok=True)
        
    def run_scenario(self, config: TestConfiguration) -> Dict[str, Any]:
        """Run a specific load test scenario"""
        print(f"\n🚀 Running {config.scenario.value} test scenario...")
        print(f"   Users: {config.users}")
        print(f"   Spawn Rate: {config.spawn_rate}/sec")
        print(f"   Duration: {config.duration}")
        
        # Start performance monitoring
        self.monitor.start()
        
        # Prepare Locust command
        cmd = ["locust"] + config.to_locust_args()
        
        # Run test
        start_time = datetime.now()
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=os.path.dirname(__file__)
        )
        end_time = datetime.now()
        
        # Collect final metrics
        performance_summary = self.monitor.get_summary()
        
        # Parse results
        test_results = {
            "scenario": config.scenario.value,
            "config": {
                "users": config.users,
                "spawn_rate": config.spawn_rate,
                "duration": config.duration
            },
            "execution": {
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "duration_seconds": (end_time - start_time).total_seconds()
            },
            "performance": performance_summary,
            "output": result.stdout,
            "errors": result.stderr
        }
        
        # Save results
        self._save_results(config.scenario, test_results)
        
        return test_results
    
    def run_all_scenarios(self) -> Dict[str, Any]:
        """Run all load test scenarios"""
        scenarios = {
            LoadTestScenario.SMOKE: TestConfiguration(
                scenario=LoadTestScenario.SMOKE,
                users=10,
                spawn_rate=2,
                duration="1m"
            ),
            LoadTestScenario.LOAD: TestConfiguration(
                scenario=LoadTestScenario.LOAD,
                users=100,
                spawn_rate=10,
                duration="5m"
            ),
            LoadTestScenario.STRESS: TestConfiguration(
                scenario=LoadTestScenario.STRESS,
                users=500,
                spawn_rate=50,
                duration="10m"
            ),
            LoadTestScenario.SPIKE: TestConfiguration(
                scenario=LoadTestScenario.SPIKE,
                users=1000,
                spawn_rate=100,
                duration="5m"
            ),
            LoadTestScenario.SOAK: TestConfiguration(
                scenario=LoadTestScenario.SOAK,
                users=50,
                spawn_rate=5,
                duration="30m"
            )
        }
        
        all_results = {}
        
        for scenario_type, config in scenarios.items():
            print(f"\n{'='*60}")
            print(f"Starting {scenario_type.value.upper()} test")
            print(f"{'='*60}")
            
            try:
                results = self.run_scenario(config)
                all_results[scenario_type.value] = results
                
                # Wait between scenarios
                if scenario_type != LoadTestScenario.SOAK:
                    print("\n⏳ Waiting 30 seconds before next scenario...")
                    time.sleep(30)
                    
            except Exception as e:
                print(f"❌ Error running {scenario_type.value}: {str(e)}")
                all_results[scenario_type.value] = {"error": str(e)}
        
        # Generate summary report
        self._generate_summary_report(all_results)
        
        return all_results
    
    def _save_results(self, scenario: LoadTestScenario, results: Dict[str, Any]):
        """Save test results to file"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{self.results_dir}/{scenario.value}_{timestamp}.json"
        
        with open(filename, "w") as f:
            json.dump(results, f, indent=2)
            
        print(f"📊 Results saved to: {filename}")
    
    def _generate_summary_report(self, all_results: Dict[str, Any]):
        """Generate summary report of all tests"""
        report = {
            "test_suite": "HODOS Marketing API Load Tests",
            "timestamp": datetime.now().isoformat(),
            "scenarios_run": len(all_results),
            "summary": {}
        }
        
        for scenario, results in all_results.items():
            if "error" not in results:
                report["summary"][scenario] = {
                    "users": results["config"]["users"],
                    "duration": results["execution"]["duration_seconds"],
                    "avg_cpu": results["performance"]["cpu"]["avg"] if "performance" in results else None,
                    "max_memory": results["performance"]["memory"]["max"] if "performance" in results else None
                }
        
        # Save summary
        summary_file = f"{self.results_dir}/summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(summary_file, "w") as f:
            json.dump(report, f, indent=2)
            
        print(f"\n📈 Summary report saved to: {summary_file}")
        
        # Print summary to console
        print("\n" + "="*60)
        print("LOAD TEST SUMMARY")
        print("="*60)
        for scenario, summary in report["summary"].items():
            print(f"\n{scenario.upper()}:")
            print(f"  - Users: {summary['users']}")
            print(f"  - Duration: {summary['duration']:.1f}s")
            if summary['avg_cpu']:
                print(f"  - Avg CPU: {summary['avg_cpu']:.1f}%")
            if summary['max_memory']:
                print(f"  - Max Memory: {summary['max_memory']:.1f}%")


class APIHealthChecker:
    """Checks API health before and after tests"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        
    def check_health(self) -> Dict[str, Any]:
        """Check API health status"""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            return {
                "status": "healthy" if response.status_code == 200 else "unhealthy",
                "response_time": response.elapsed.total_seconds(),
                "status_code": response.status_code,
                "details": response.json() if response.status_code == 200 else {}
            }
        except Exception as e:
            return {
                "status": "unreachable",
                "error": str(e)
            }
    
    def wait_for_ready(self, timeout: int = 60) -> bool:
        """Wait for API to be ready"""
        print("🔍 Checking API health...")
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            health = self.check_health()
            if health["status"] == "healthy":
                print("✅ API is healthy and ready")
                return True
                
            print(f"⏳ API not ready yet... ({health['status']})")
            time.sleep(5)
            
        print("❌ API health check timeout")
        return False


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Run HODOS Marketing API load tests")
    parser.add_argument(
        "--scenario",
        type=str,
        choices=[s.value for s in LoadTestScenario],
        help="Specific scenario to run (default: all)"
    )
    parser.add_argument(
        "--host",
        type=str,
        default="http://localhost:8000",
        help="API host URL"
    )
    parser.add_argument(
        "--users",
        type=int,
        help="Override number of users"
    )
    parser.add_argument(
        "--duration",
        type=str,
        help="Override test duration (e.g., 5m, 1h)"
    )
    parser.add_argument(
        "--skip-health-check",
        action="store_true",
        help="Skip API health check"
    )
    
    args = parser.parse_args()
    
    # Check API health
    if not args.skip_health_check:
        health_checker = APIHealthChecker(args.host)
        if not health_checker.wait_for_ready():
            print("❌ API is not healthy. Aborting tests.")
            sys.exit(1)
    
    # Run tests
    runner = LoadTestRunner()
    
    if args.scenario:
        # Run specific scenario
        config = TestConfiguration(
            scenario=LoadTestScenario(args.scenario),
            users=args.users or 100,
            spawn_rate=10,
            duration=args.duration or "5m",
            host=args.host
        )
        runner.run_scenario(config)
    else:
        # Run all scenarios
        runner.run_all_scenarios()
    
    print("\n✅ Load testing complete!")


if __name__ == "__main__":
    main()