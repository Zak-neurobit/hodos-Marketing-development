#!/usr/bin/env python3
"""Enhanced Performance Benchmark Runner for HODOS Marketing.

Comprehensive benchmarking suite that integrates API, database, and agent performance tests
with pytest-benchmark, regression detection, HTML reports with graphs, and baseline comparisons.
"""

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from jinja2 import Template


class BenchmarkRunner:
    """Enhanced performance benchmark runner with comprehensive reporting."""
    
    def __init__(self):
        self.base_dir = Path(__file__).parent
        self.results_dir = self.base_dir / "results"
        self.reports_dir = self.base_dir / "reports"
        self.baselines_dir = self.base_dir / "baselines"
        
        # Create directories
        for directory in [self.results_dir, self.reports_dir, self.baselines_dir]:
            directory.mkdir(exist_ok=True)
        
        # Benchmark suites
        self.benchmark_suites = {
            "api": {
                "module": "benchmark_api",
                "description": "API endpoint performance testing",
                "main_function": "main",
                "pytest_markers": ["benchmark", "api"]
            },
            "database": {
                "module": "benchmark_database",
                "description": "Database query and connection performance",
                "main_function": "main",
                "pytest_markers": ["benchmark", "database"]
            },
            "agents": {
                "module": "benchmark_agents", 
                "description": "Agent initialization and execution performance",
                "main_function": "main",
                "pytest_markers": ["benchmark", "agents"]
            }
        }
        
        # Performance thresholds for regression detection
        self.regression_thresholds = {
            "api": {
                "response_time_p95_ms": 2000,
                "response_time_p99_ms": 5000,
                "failure_rate_percent": 5.0,
                "throughput_rps": 10.0
            },
            "database": {
                "query_time_p95_ms": 1000,
                "query_time_p99_ms": 2000,
                "failure_rate_percent": 1.0,
                "connection_pool_efficiency": 0.8
            },
            "agents": {
                "init_time_p95_ms": 5000,
                "task_time_p95_ms": 30000,
                "memory_usage_mb": 200,
                "failure_rate_percent": 10.0
            }
        }
    
    def run_pytest_benchmarks(self, suite_name: str, output_format: str = "json") -> Dict[str, Any]:
        """Run pytest-benchmark for a specific suite."""
        print(f"🧪 Running pytest benchmarks for {suite_name}...")
        
        suite_config = self.benchmark_suites.get(suite_name)
        if not suite_config:
            raise ValueError(f"Unknown benchmark suite: {suite_name}")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        benchmark_file = self.results_dir / f"pytest_benchmark_{suite_name}_{timestamp}.json"
        
        # Build pytest command
        cmd = [
            "python", "-m", "pytest",
            str(self.base_dir / f"{suite_config['module']}.py"),
            "--benchmark-json", str(benchmark_file),
            "--benchmark-only",
            "--benchmark-sort=mean",
            "--benchmark-columns=min,max,mean,stddev,median,iqr,outliers,rounds,iterations",
            "-v"
        ]
        
        # Add markers
        if suite_config.get("pytest_markers"):
            for marker in suite_config["pytest_markers"]:
                cmd.extend(["-m", marker])
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)  # 1 hour timeout
            
            if result.returncode == 0:
                print(f"✅ Pytest benchmarks completed for {suite_name}")
                
                # Load results if file exists
                if benchmark_file.exists():
                    with open(benchmark_file) as f:
                        return json.load(f)
                else:
                    print(f"⚠️ Benchmark results file not found: {benchmark_file}")
                    return {}
            else:
                print(f"❌ Pytest benchmarks failed for {suite_name}")
                print(f"STDOUT: {result.stdout}")
                print(f"STDERR: {result.stderr}")
                return {}
        
        except subprocess.TimeoutExpired:
            print(f"⏰ Pytest benchmarks timed out for {suite_name}")
            return {}
        except Exception as e:
            print(f"❌ Error running pytest benchmarks for {suite_name}: {e}")
            return {}
    
    def run_standalone_benchmarks(self, suite_name: str) -> Dict[str, Any]:
        """Run standalone benchmark scripts."""
        print(f"⚡ Running standalone benchmarks for {suite_name}...")
        
        suite_config = self.benchmark_suites.get(suite_name)
        if not suite_config:
            raise ValueError(f"Unknown benchmark suite: {suite_name}")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Import and run the benchmark module
        try:
            module_name = suite_config["module"]
            
            # Import the module dynamically
            if module_name == "benchmark_api":
                from . import benchmark_api as benchmark_module
            elif module_name == "benchmark_database":
                from . import benchmark_database as benchmark_module
            elif module_name == "benchmark_agents":
                from . import benchmark_agents as benchmark_module
            else:
                raise ImportError(f"Unknown benchmark module: {module_name}")
            
            # Run the main function
            main_func = getattr(benchmark_module, suite_config["main_function"])
            main_func()
            
            print(f"✅ Standalone benchmarks completed for {suite_name}")
            
            # Look for generated result files
            result_pattern = f"*{suite_name}*{timestamp[:8]}*"  # Match date
            result_files = list(self.results_dir.glob(result_pattern))
            
            if result_files:
                # Return metadata about generated files
                return {
                    "suite": suite_name,
                    "timestamp": timestamp,
                    "result_files": [str(f) for f in result_files],
                    "status": "success"
                }
            else:
                return {
                    "suite": suite_name,
                    "timestamp": timestamp,
                    "result_files": [],
                    "status": "success"
                }
        
        except Exception as e:
            print(f"❌ Error running standalone benchmarks for {suite_name}: {e}")
            return {
                "suite": suite_name,
                "timestamp": timestamp,
                "error": str(e),
                "status": "failed"
            }
    
    def load_baseline(self, suite_name: str) -> Optional[Dict[str, Any]]:
        """Load baseline performance data for comparison."""
        baseline_file = self.baselines_dir / f"{suite_name}_baseline.json"
        
        if baseline_file.exists():
            try:
                with open(baseline_file) as f:
                    return json.load(f)
            except Exception as e:
                print(f"⚠️ Error loading baseline for {suite_name}: {e}")
        
        return None
    
    def save_baseline(self, suite_name: str, benchmark_data: Dict[str, Any]) -> None:
        """Save current benchmark results as baseline."""
        baseline_file = self.baselines_dir / f"{suite_name}_baseline.json"
        
        # Extract key metrics for baseline
        baseline_data = {
            "timestamp": datetime.now().isoformat(),
            "suite": suite_name,
            "metrics": benchmark_data,
            "version": "1.0"
        }
        
        try:
            with open(baseline_file, 'w') as f:
                json.dump(baseline_data, f, indent=2)
            print(f"📊 Baseline saved for {suite_name}")
        except Exception as e:
            print(f"❌ Error saving baseline for {suite_name}: {e}")
    
    def detect_performance_regression(self, suite_name: str, current_results: Dict[str, Any], 
                                    baseline_results: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Detect performance regressions by comparing current results with baseline."""
        if baseline_results is None:
            baseline_results = self.load_baseline(suite_name)
        
        if not baseline_results:
            return {
                "has_regression": False,
                "message": "No baseline data available for comparison",
                "regressions": []
            }
        
        regressions = []
        thresholds = self.regression_thresholds.get(suite_name, {})
        
        # Compare pytest-benchmark results if available
        if "benchmarks" in current_results and "benchmarks" in baseline_results.get("metrics", {}):
            current_benchmarks = current_results["benchmarks"]
            baseline_benchmarks = baseline_results["metrics"]["benchmarks"]
            
            # Create lookup for baseline benchmarks
            baseline_lookup = {b["name"]: b for b in baseline_benchmarks}
            
            for current_bench in current_benchmarks:
                name = current_bench["name"]
                baseline_bench = baseline_lookup.get(name)
                
                if baseline_bench:
                    # Check if current performance is significantly worse than baseline
                    current_mean = current_bench["stats"]["mean"]
                    baseline_mean = baseline_bench["stats"]["mean"]
                    
                    regression_threshold = 1.5  # 50% regression threshold
                    if current_mean > baseline_mean * regression_threshold:
                        regressions.append({
                            "test": name,
                            "metric": "mean_execution_time",
                            "current": current_mean,
                            "baseline": baseline_mean,
                            "regression_percent": ((current_mean - baseline_mean) / baseline_mean) * 100
                        })
        
        # Additional suite-specific regression checks would go here
        # This is a simplified version - in practice you'd have more sophisticated analysis
        
        return {
            "has_regression": len(regressions) > 0,
            "message": f"Found {len(regressions)} performance regressions" if regressions else "No regressions detected",
            "regressions": regressions,
            "total_regressions": len(regressions)
        }
    
    def generate_html_report(self, suite_results: Dict[str, Any], regression_analysis: Dict[str, Any]) -> str:
        """Generate comprehensive HTML report with graphs."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = self.reports_dir / f"benchmark_report_{timestamp}.html"
        
        # HTML template
        html_template = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>HODOS Marketing Performance Benchmark Report</title>
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        h1 { color: #2c3e50; text-align: center; border-bottom: 3px solid #3498db; padding-bottom: 10px; }
        h2 { color: #34495e; margin-top: 30px; }
        .summary { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 15px; margin: 20px 0; }
        .metric-card { background: #ecf0f1; padding: 15px; border-radius: 6px; text-align: center; }
        .metric-value { font-size: 24px; font-weight: bold; color: #2c3e50; }
        .metric-label { font-size: 14px; color: #7f8c8d; margin-top: 5px; }
        .success { color: #27ae60; }
        .warning { color: #f39c12; }
        .error { color: #e74c3c; }
        .chart-container { margin: 20px 0; padding: 15px; background: #fafafa; border-radius: 6px; }
        table { width: 100%; border-collapse: collapse; margin: 10px 0; }
        th, td { padding: 8px 12px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background-color: #3498db; color: white; }
        .regression { background-color: #ffe6e6; }
        .no-regression { background-color: #e8f5e8; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🚀 HODOS Marketing Performance Benchmark Report</h1>
        
        <div class="summary">
            <div class="metric-card">
                <div class="metric-value">{{ total_suites }}</div>
                <div class="metric-label">Benchmark Suites</div>
            </div>
            <div class="metric-card">
                <div class="metric-value {{ 'success' if total_regressions == 0 else 'error' }}">{{ total_regressions }}</div>
                <div class="metric-label">Performance Regressions</div>
            </div>
            <div class="metric-card">
                <div class="metric-value">{{ report_timestamp }}</div>
                <div class="metric-label">Generated</div>
            </div>
        </div>

        {% for suite_name, results in suite_results.items() %}
        <h2>{{ suite_name.title() }} Benchmark Results</h2>
        
        {% if results.get('status') == 'success' %}
        <div class="chart-container">
            <div id="chart_{{ suite_name }}" style="height: 400px;"></div>
        </div>
        
        {% if results.get('benchmarks') %}
        <h3>Benchmark Details</h3>
        <table>
            <thead>
                <tr>
                    <th>Test Name</th>
                    <th>Mean (ms)</th>
                    <th>Median (ms)</th>
                    <th>Min (ms)</th>
                    <th>Max (ms)</th>
                    <th>Std Dev</th>
                    <th>Iterations</th>
                </tr>
            </thead>
            <tbody>
                {% for benchmark in results.benchmarks %}
                <tr>
                    <td>{{ benchmark.name }}</td>
                    <td>{{ "%.2f"|format(benchmark.stats.mean * 1000) }}</td>
                    <td>{{ "%.2f"|format(benchmark.stats.median * 1000) }}</td>
                    <td>{{ "%.2f"|format(benchmark.stats.min * 1000) }}</td>
                    <td>{{ "%.2f"|format(benchmark.stats.max * 1000) }}</td>
                    <td>{{ "%.2f"|format(benchmark.stats.stddev * 1000) }}</td>
                    <td>{{ benchmark.stats.iterations }}</td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
        {% endif %}
        
        {% else %}
        <p class="error">❌ Benchmark suite failed to run or no results available.</p>
        {% endif %}
        {% endfor %}

        <h2>Regression Analysis</h2>
        {% for suite_name, analysis in regression_analysis.items() %}
        <h3>{{ suite_name.title() }}</h3>
        <div class="{{ 'no-regression' if not analysis.has_regression else 'regression' }}" style="padding: 10px; margin: 10px 0; border-radius: 4px;">
            <strong>{{ "✅" if not analysis.has_regression else "❌" }} {{ analysis.message }}</strong>
            
            {% if analysis.regressions %}
            <table style="margin-top: 10px;">
                <thead>
                    <tr>
                        <th>Test</th>
                        <th>Metric</th>
                        <th>Current</th>
                        <th>Baseline</th>
                        <th>Regression %</th>
                    </tr>
                </thead>
                <tbody>
                    {% for regression in analysis.regressions %}
                    <tr>
                        <td>{{ regression.test }}</td>
                        <td>{{ regression.metric }}</td>
                        <td>{{ "%.2f"|format(regression.current) }}</td>
                        <td>{{ "%.2f"|format(regression.baseline) }}</td>
                        <td class="error">+{{ "%.1f"|format(regression.regression_percent) }}%</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
            {% endif %}
        </div>
        {% endfor %}

        <h2>Recommendations</h2>
        <div style="background: #e8f4fd; padding: 15px; border-radius: 6px; margin: 20px 0;">
            {% if total_regressions == 0 %}
            <p class="success">✅ <strong>Excellent!</strong> No performance regressions detected. System is performing within expected parameters.</p>
            {% else %}
            <p class="warning">⚠️ <strong>Action Required:</strong> {{ total_regressions }} performance regression(s) detected. Consider the following:</p>
            <ul>
                <li>Review recent code changes that might impact performance</li>
                <li>Check system resource utilization during peak loads</li>
                <li>Consider optimizing slow queries or endpoints</li>
                <li>Review and update performance baselines if architectural changes are expected</li>
            </ul>
            {% endif %}
        </div>
    </div>

    <script>
        // Generate charts for each suite
        {% for suite_name, results in suite_results.items() %}
        {% if results.get('benchmarks') %}
        var trace_{{ suite_name }} = {
            x: [{% for b in results.benchmarks %}'{{ b.name }}'{% if not loop.last %}, {% endif %}{% endfor %}],
            y: [{% for b in results.benchmarks %}{{ b.stats.mean * 1000 }}{% if not loop.last %}, {% endif %}{% endfor %}],
            type: 'bar',
            marker: {
                color: 'rgba(52, 152, 219, 0.8)',
                line: { color: 'rgba(52, 152, 219, 1.0)', width: 2 }
            }
        };
        
        var layout_{{ suite_name }} = {
            title: '{{ suite_name.title() }} Performance (Mean Execution Time)',
            xaxis: { title: 'Test Cases' },
            yaxis: { title: 'Execution Time (ms)' },
            margin: { l: 50, r: 50, t: 50, b: 100 }
        };
        
        Plotly.newPlot('chart_{{ suite_name }}', [trace_{{ suite_name }}], layout_{{ suite_name }});
        {% endif %}
        {% endfor %}
    </script>
</body>
</html>
        """
        
        # Prepare template data
        total_regressions = sum(analysis.get("total_regressions", 0) for analysis in regression_analysis.values())
        
        template_data = {
            "suite_results": suite_results,
            "regression_analysis": regression_analysis,
            "total_suites": len(suite_results),
            "total_regressions": total_regressions,
            "report_timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        # Render template
        template = Template(html_template)
        html_content = template.render(**template_data)
        
        # Write HTML file
        with open(report_file, 'w') as f:
            f.write(html_content)
        
        print(f"📊 HTML report generated: {report_file}")
        return str(report_file)
    
    def run_full_benchmark_suite(self, suites: List[str], save_baseline: bool = False, 
                                compare_baseline: bool = True) -> Dict[str, Any]:
        """Run complete benchmark suite with all features."""
        print("🚀 Starting Full Performance Benchmark Suite")
        print("=" * 80)
        
        suite_results = {}
        regression_analysis = {}
        
        for suite_name in suites:
            if suite_name not in self.benchmark_suites:
                print(f"❌ Unknown benchmark suite: {suite_name}")
                continue
            
            print(f"\n📊 Running {suite_name} benchmarks...")
            
            # Run pytest benchmarks
            pytest_results = self.run_pytest_benchmarks(suite_name)
            
            # Run standalone benchmarks
            standalone_results = self.run_standalone_benchmarks(suite_name)
            
            # Combine results
            combined_results = {
                "pytest": pytest_results,
                "standalone": standalone_results,
                "status": "success" if pytest_results or standalone_results.get("status") == "success" else "failed"
            }
            
            # Add benchmark data if available
            if "benchmarks" in pytest_results:
                combined_results["benchmarks"] = pytest_results["benchmarks"]
            
            suite_results[suite_name] = combined_results
            
            # Save baseline if requested
            if save_baseline and pytest_results:
                self.save_baseline(suite_name, pytest_results)
            
            # Compare with baseline if requested
            if compare_baseline:
                regression_analysis[suite_name] = self.detect_performance_regression(
                    suite_name, pytest_results
                )
        
        # Generate HTML report
        html_report_path = self.generate_html_report(suite_results, regression_analysis)
        
        # Summary
        total_regressions = sum(analysis.get("total_regressions", 0) for analysis in regression_analysis.values())
        
        print("\n" + "=" * 80)
        print("📊 BENCHMARK SUITE SUMMARY")
        print("=" * 80)
        print(f"Suites Run: {len(suite_results)}")
        print(f"Total Regressions: {total_regressions}")
        
        if total_regressions > 0:
            print("❌ Performance regressions detected!")
            for suite_name, analysis in regression_analysis.items():
                if analysis.get("has_regression"):
                    print(f"  - {suite_name}: {len(analysis.get('regressions', []))} regressions")
        else:
            print("✅ No performance regressions detected!")
        
        print(f"\nDetailed HTML report: {html_report_path}")
        
        return {
            "suite_results": suite_results,
            "regression_analysis": regression_analysis,
            "html_report_path": html_report_path,
            "total_regressions": total_regressions,
            "success": total_regressions == 0
        }
    
    def update_requirements(self):
        """Update requirements.txt with benchmark dependencies."""
        requirements_file = self.base_dir / "requirements.txt"
        
        additional_requirements = [
            "pytest-benchmark>=4.0.0",
            "matplotlib>=3.7.0",
            "seaborn>=0.12.0", 
            "pandas>=2.0.0",
            "jinja2>=3.1.0",
            "plotly>=5.15.0"
        ]
        
        try:
            # Read existing requirements
            existing_requirements = set()
            if requirements_file.exists():
                with open(requirements_file) as f:
                    existing_requirements = set(line.strip() for line in f if line.strip() and not line.startswith("#"))
            
            # Add new requirements
            new_requirements = []
            for req in additional_requirements:
                req_name = req.split(">=")[0].split("==")[0]
                if not any(req_name in existing for existing in existing_requirements):
                    new_requirements.append(req)
            
            if new_requirements:
                with open(requirements_file, 'a') as f:
                    f.write("\n# Performance benchmarking dependencies\n")
                    for req in new_requirements:
                        f.write(f"{req}\n")
                
                print(f"📦 Added {len(new_requirements)} new requirements to requirements.txt")
            else:
                print("📦 All benchmark requirements already present")
        
        except Exception as e:
            print(f"⚠️ Could not update requirements.txt: {e}")


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Enhanced Performance Benchmark Runner for HODOS Marketing",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_benchmarks.py --suites api database agents     # Run all suites
  python run_benchmarks.py --suites api --save-baseline     # Run API tests and save baseline
  python run_benchmarks.py --suites database --no-baseline  # Skip baseline comparison
  python run_benchmarks.py --list-suites                    # List available benchmark suites
  python run_benchmarks.py --update-requirements            # Update requirements.txt
        """
    )
    
    parser.add_argument("--suites", "-s", nargs="+", 
                       choices=["api", "database", "agents"], 
                       default=["api", "database", "agents"],
                       help="Benchmark suites to run")
    
    parser.add_argument("--save-baseline", "-b", action="store_true",
                       help="Save current results as baseline")
    
    parser.add_argument("--no-baseline", action="store_true",
                       help="Skip baseline comparison")
    
    parser.add_argument("--list-suites", "-l", action="store_true",
                       help="List available benchmark suites")
    
    parser.add_argument("--update-requirements", "-u", action="store_true",
                       help="Update requirements.txt with benchmark dependencies")
    
    args = parser.parse_args()
    
    runner = BenchmarkRunner()
    
    if args.list_suites:
        print("Available benchmark suites:")
        for name, config in runner.benchmark_suites.items():
            print(f"  {name}: {config['description']}")
        return
    
    if args.update_requirements:
        runner.update_requirements()
        return
    
    # Run benchmark suite
    results = runner.run_full_benchmark_suite(
        suites=args.suites,
        save_baseline=args.save_baseline,
        compare_baseline=not args.no_baseline
    )
    
    # Exit with appropriate code
    sys.exit(0 if results["success"] else 1)


if __name__ == "__main__":
    main()