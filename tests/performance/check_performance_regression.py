"""
Performance Regression Checker
Compares current performance test results against baseline
"""

import json
import sys
from typing import Dict, Any, List, Tuple
from datetime import datetime
import os
from dataclasses import dataclass
from enum import Enum


class RegressionStatus(Enum):
    """Status of regression check"""
    PASSED = "passed"
    WARNING = "warning"
    FAILED = "failed"


@dataclass
class PerformanceBaseline:
    """Performance baseline metrics"""
    response_time_p95: float  # 95th percentile response time in ms
    response_time_avg: float  # Average response time in ms
    error_rate: float  # Error rate as percentage
    requests_per_second: float  # Throughput
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]):
        """Create from dictionary"""
        return cls(
            response_time_p95=data.get("response_time_p95", 1000),
            response_time_avg=data.get("response_time_avg", 200),
            error_rate=data.get("error_rate", 0.1),
            requests_per_second=data.get("requests_per_second", 100)
        )


@dataclass
class RegressionThresholds:
    """Thresholds for regression detection"""
    response_time_increase_pct: float = 20.0  # 20% increase triggers warning
    response_time_critical_pct: float = 50.0  # 50% increase triggers failure
    error_rate_increase_pct: float = 100.0  # 100% increase triggers warning
    error_rate_critical: float = 1.0  # 1% error rate triggers failure
    throughput_decrease_pct: float = 20.0  # 20% decrease triggers warning
    throughput_critical_pct: float = 50.0  # 50% decrease triggers failure


class PerformanceRegressionChecker:
    """Checks for performance regressions"""
    
    def __init__(self, baseline_file: str = "baseline.json"):
        self.baseline_file = baseline_file
        self.thresholds = RegressionThresholds()
        self.baseline = self._load_baseline()
        
    def _load_baseline(self) -> Dict[str, PerformanceBaseline]:
        """Load performance baseline from file"""
        if not os.path.exists(self.baseline_file):
            # Default baselines if file doesn't exist
            return {
                "smoke": PerformanceBaseline(
                    response_time_p95=500,
                    response_time_avg=150,
                    error_rate=0.1,
                    requests_per_second=50
                ),
                "load": PerformanceBaseline(
                    response_time_p95=1000,
                    response_time_avg=300,
                    error_rate=0.5,
                    requests_per_second=100
                ),
                "stress": PerformanceBaseline(
                    response_time_p95=2000,
                    response_time_avg=600,
                    error_rate=1.0,
                    requests_per_second=150
                )
            }
            
        with open(self.baseline_file, "r") as f:
            data = json.load(f)
            return {
                scenario: PerformanceBaseline.from_dict(metrics)
                for scenario, metrics in data.items()
            }
    
    def check_regression(
        self,
        scenario: str,
        current_metrics: Dict[str, Any]
    ) -> Tuple[RegressionStatus, List[str]]:
        """Check if current metrics show regression from baseline"""
        
        if scenario not in self.baseline:
            return RegressionStatus.WARNING, [f"No baseline found for {scenario}"]
            
        baseline = self.baseline[scenario]
        issues = []
        status = RegressionStatus.PASSED
        
        # Check response time
        current_p95 = current_metrics.get("response_time_p95", 0)
        if current_p95 > 0:
            p95_increase = ((current_p95 - baseline.response_time_p95) / baseline.response_time_p95) * 100
            
            if p95_increase > self.thresholds.response_time_critical_pct:
                status = RegressionStatus.FAILED
                issues.append(
                    f"CRITICAL: Response time P95 increased by {p95_increase:.1f}% "
                    f"({baseline.response_time_p95}ms → {current_p95}ms)"
                )
            elif p95_increase > self.thresholds.response_time_increase_pct:
                if status != RegressionStatus.FAILED:
                    status = RegressionStatus.WARNING
                issues.append(
                    f"WARNING: Response time P95 increased by {p95_increase:.1f}% "
                    f"({baseline.response_time_p95}ms → {current_p95}ms)"
                )
        
        # Check error rate
        current_error_rate = current_metrics.get("error_rate", 0)
        if current_error_rate > self.thresholds.error_rate_critical:
            status = RegressionStatus.FAILED
            issues.append(
                f"CRITICAL: Error rate is {current_error_rate:.2f}% "
                f"(threshold: {self.thresholds.error_rate_critical}%)"
            )
        elif baseline.error_rate > 0:
            error_increase = ((current_error_rate - baseline.error_rate) / baseline.error_rate) * 100
            if error_increase > self.thresholds.error_rate_increase_pct:
                if status != RegressionStatus.FAILED:
                    status = RegressionStatus.WARNING
                issues.append(
                    f"WARNING: Error rate increased by {error_increase:.1f}% "
                    f"({baseline.error_rate}% → {current_error_rate}%)"
                )
        
        # Check throughput
        current_rps = current_metrics.get("requests_per_second", 0)
        if current_rps > 0 and baseline.requests_per_second > 0:
            rps_decrease = ((baseline.requests_per_second - current_rps) / baseline.requests_per_second) * 100
            
            if rps_decrease > self.thresholds.throughput_critical_pct:
                status = RegressionStatus.FAILED
                issues.append(
                    f"CRITICAL: Throughput decreased by {rps_decrease:.1f}% "
                    f"({baseline.requests_per_second} RPS → {current_rps} RPS)"
                )
            elif rps_decrease > self.thresholds.throughput_decrease_pct:
                if status != RegressionStatus.FAILED:
                    status = RegressionStatus.WARNING
                issues.append(
                    f"WARNING: Throughput decreased by {rps_decrease:.1f}% "
                    f"({baseline.requests_per_second} RPS → {current_rps} RPS)"
                )
        
        return status, issues
    
    def check_all_scenarios(self, results_dir: str = "test_results") -> bool:
        """Check all test scenarios for regression"""
        
        # Find latest test results
        latest_results = self._find_latest_results(results_dir)
        
        if not latest_results:
            print("❌ No test results found")
            return False
        
        print("\n" + "="*60)
        print("PERFORMANCE REGRESSION CHECK")
        print("="*60)
        
        all_passed = True
        scenario_results = {}
        
        for scenario, result_file in latest_results.items():
            print(f"\n{scenario.upper()}:")
            
            # Load results
            with open(result_file, "r") as f:
                results = json.load(f)
            
            # Extract metrics (this would need to parse actual Locust output)
            # For now, using mock metrics
            current_metrics = self._extract_metrics(results)
            
            # Check regression
            status, issues = self.check_regression(scenario, current_metrics)
            
            # Report results
            if status == RegressionStatus.PASSED:
                print("  ✅ PASSED - No regression detected")
            elif status == RegressionStatus.WARNING:
                print("  ⚠️  WARNING - Performance degradation detected:")
                for issue in issues:
                    print(f"     - {issue}")
            else:  # FAILED
                print("  ❌ FAILED - Critical regression detected:")
                for issue in issues:
                    print(f"     - {issue}")
                all_passed = False
            
            scenario_results[scenario] = {
                "status": status.value,
                "issues": issues,
                "metrics": current_metrics
            }
        
        # Save regression report
        self._save_regression_report(scenario_results)
        
        return all_passed
    
    def _find_latest_results(self, results_dir: str) -> Dict[str, str]:
        """Find the latest test results for each scenario"""
        latest = {}
        
        if not os.path.exists(results_dir):
            return latest
            
        for filename in os.listdir(results_dir):
            if filename.endswith(".json") and not filename.startswith("summary"):
                # Extract scenario name
                scenario = filename.split("_")[0]
                
                # Keep only the latest file for each scenario
                if scenario not in latest or filename > latest[scenario]:
                    latest[scenario] = os.path.join(results_dir, filename)
        
        return latest
    
    def _extract_metrics(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Extract performance metrics from test results"""
        # This would parse actual Locust output
        # For now, returning mock metrics based on scenario
        
        scenario = results.get("scenario", "unknown")
        
        # Mock metrics - in reality, parse from results["output"]
        mock_metrics = {
            "smoke": {
                "response_time_p95": 450,
                "response_time_avg": 140,
                "error_rate": 0.05,
                "requests_per_second": 55
            },
            "load": {
                "response_time_p95": 1100,  # Slight regression
                "response_time_avg": 320,
                "error_rate": 0.6,
                "requests_per_second": 95
            },
            "stress": {
                "response_time_p95": 3200,  # Major regression
                "response_time_avg": 900,
                "error_rate": 2.5,  # Critical error rate
                "requests_per_second": 80  # Major throughput drop
            }
        }
        
        return mock_metrics.get(scenario, {})
    
    def _save_regression_report(self, results: Dict[str, Any]):
        """Save regression check report"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "baseline_file": self.baseline_file,
            "scenarios": results,
            "summary": {
                "total_scenarios": len(results),
                "passed": sum(1 for r in results.values() if r["status"] == "passed"),
                "warnings": sum(1 for r in results.values() if r["status"] == "warning"),
                "failed": sum(1 for r in results.values() if r["status"] == "failed")
            }
        }
        
        report_file = f"test_results/regression_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        os.makedirs("test_results", exist_ok=True)
        
        with open(report_file, "w") as f:
            json.dump(report, f, indent=2)
            
        print(f"\n📊 Regression report saved to: {report_file}")
    
    def update_baseline(self, results_dir: str = "test_results"):
        """Update baseline with current test results"""
        latest_results = self._find_latest_results(results_dir)
        
        new_baseline = {}
        for scenario, result_file in latest_results.items():
            with open(result_file, "r") as f:
                results = json.load(f)
            
            metrics = self._extract_metrics(results)
            new_baseline[scenario] = {
                "response_time_p95": metrics.get("response_time_p95", 1000),
                "response_time_avg": metrics.get("response_time_avg", 200),
                "error_rate": metrics.get("error_rate", 0.1),
                "requests_per_second": metrics.get("requests_per_second", 100)
            }
        
        with open(self.baseline_file, "w") as f:
            json.dump(new_baseline, f, indent=2)
            
        print(f"✅ Baseline updated: {self.baseline_file}")


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Check for performance regressions")
    parser.add_argument(
        "--baseline",
        type=str,
        default="baseline.json",
        help="Baseline file to compare against"
    )
    parser.add_argument(
        "--update-baseline",
        action="store_true",
        help="Update baseline with current results"
    )
    parser.add_argument(
        "--results-dir",
        type=str,
        default="test_results",
        help="Directory containing test results"
    )
    
    args = parser.parse_args()
    
    checker = PerformanceRegressionChecker(args.baseline)
    
    if args.update_baseline:
        checker.update_baseline(args.results_dir)
    else:
        passed = checker.check_all_scenarios(args.results_dir)
        
        if not passed:
            print("\n❌ Performance regression detected!")
            sys.exit(1)
        else:
            print("\n✅ All performance checks passed!")


if __name__ == "__main__":
    main()