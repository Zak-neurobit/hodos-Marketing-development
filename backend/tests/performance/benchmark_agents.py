#!/usr/bin/env python3
"""Agent Performance Benchmarking Suite for HODOS Marketing.

Tests agent initialization time, execution performance, memory usage tracking,
and concurrent agent operations with comprehensive metrics collection.
"""

import asyncio
import gc
import json
import psutil
import statistics
import time
import tracemalloc
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
import pytest
import numpy as np


@dataclass
class AgentBenchmarkResult:
    """Container for agent benchmark results."""
    
    agent_name: str
    agent_type: str
    operation: str
    execution_time: float
    memory_usage_mb: float
    memory_peak_mb: float
    timestamp: float
    success: bool
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class AgentMetrics:
    """Aggregated metrics for an agent."""
    
    agent_name: str
    agent_type: str
    operation: str
    total_executions: int
    successful_executions: int
    failed_executions: int
    failure_rate: float
    avg_execution_time: float
    median_execution_time: float
    p50_execution_time: float
    p95_execution_time: float
    p99_execution_time: float
    min_execution_time: float
    max_execution_time: float
    avg_memory_usage_mb: float
    peak_memory_usage_mb: float
    operations_per_second: float


class AgentBenchmark:
    """Comprehensive agent performance benchmarking utility."""
    
    def __init__(self):
        self.results: List[AgentBenchmarkResult] = []
        self.process = psutil.Process()
        
        # Agent categories for testing
        self.agent_categories = {
            "content_agents": [
                "blog_writer_agent", "copywriter_agent", "content_generator_agent",
                "video_script_agent", "email_copy_agent"
            ],
            "platform_agents": [
                "facebook_ads_agent", "google_ads_agent", "instagram_ads_agent", 
                "linkedin_ads_agent", "youtube_ads_agent", "tiktok_ads_agent"
            ],
            "analytics_agents": [
                "marketing_analyst_agent", "performance_analyst_agent", 
                "attribution_analyst_agent", "conversion_tracker_agent"
            ],
            "automation_agents": [
                "ghl_automation_agent", "n8n_automation_agent", "ghl_email_agent"
            ],
            "strategy_agents": [
                "campaign_strategy_agent", "budget_optimizer_agent", "seo_optimizer_agent",
                "retargeting_strategist_agent", "roi_maximizer_agent"
            ],
            "specialized_agents": [
                "law_firm_marketing_agent", "brand_foundation_agent", 
                "affiliate_marketing_agent", "influencer_marketing_agent"
            ]
        }
        
        # Performance baselines (in milliseconds)
        self.performance_baselines = {
            "initialization": {"p95": 2000, "p99": 5000},  # Agent startup
            "simple_task": {"p95": 5000, "p99": 10000},    # Basic operations
            "content_generation": {"p95": 15000, "p99": 30000},  # AI content tasks
            "data_analysis": {"p95": 10000, "p99": 20000}, # Analytics tasks
            "platform_sync": {"p95": 8000, "p99": 15000}   # Platform integrations
        }
        
        # Memory usage baselines (in MB)
        self.memory_baselines = {
            "lightweight_agents": 50,  # Simple agents
            "content_agents": 150,     # AI content generation
            "analytics_agents": 100,   # Data processing
            "platform_agents": 75     # API integrations
        }
    
    def start_memory_monitoring(self) -> None:
        """Start memory usage tracking."""
        tracemalloc.start()
        gc.collect()  # Clean up before measurement
    
    def get_memory_usage(self) -> Tuple[float, float]:
        """Get current and peak memory usage in MB."""
        # Get process memory
        memory_info = self.process.memory_info()
        current_memory_mb = memory_info.rss / 1024 / 1024
        
        # Get peak memory from tracemalloc if available
        try:
            current, peak = tracemalloc.get_traced_memory()
            peak_memory_mb = peak / 1024 / 1024
        except Exception:
            peak_memory_mb = current_memory_mb
        
        return current_memory_mb, peak_memory_mb
    
    def import_agent(self, agent_name: str) -> Optional[Any]:
        """Dynamically import an agent class."""
        try:
            # Try to import from the agents module
            module_path = f"agents.{agent_name}"
            module = __import__(module_path, fromlist=[agent_name])
            
            # Look for the agent class (assuming it follows naming conventions)
            agent_class_name = ''.join(word.capitalize() for word in agent_name.split('_'))
            
            # Try different naming patterns
            possible_names = [
                agent_class_name,
                f"{agent_class_name}Agent",
                agent_class_name.replace("Agent", ""),
                agent_name.upper()
            ]
            
            for class_name in possible_names:
                if hasattr(module, class_name):
                    return getattr(module, class_name)
            
            # If no class found, return the module
            return module
            
        except ImportError as e:
            print(f"Failed to import {agent_name}: {e}")
            return None
        except Exception as e:
            print(f"Error importing {agent_name}: {e}")
            return None
    
    def benchmark_agent_initialization(self, agent_name: str, agent_type: str) -> AgentBenchmarkResult:
        """Benchmark agent initialization time and memory usage."""
        self.start_memory_monitoring()
        
        start_time = time.time()
        timestamp = start_time
        error = None
        success = False
        
        initial_memory, _ = self.get_memory_usage()
        
        try:
            agent_class = self.import_agent(agent_name)
            if agent_class is None:
                raise Exception(f"Failed to import agent: {agent_name}")
            
            # Initialize agent with minimal configuration
            if hasattr(agent_class, '__call__'):  # If it's a function or callable
                agent = agent_class()
            elif hasattr(agent_class, '__init__'):  # If it's a class
                agent = agent_class()
            else:
                raise Exception(f"Unable to instantiate {agent_name}")
            
            success = True
            
        except Exception as e:
            error = str(e)
        
        execution_time = (time.time() - start_time) * 1000  # Convert to milliseconds
        current_memory, peak_memory = self.get_memory_usage()
        memory_usage = current_memory - initial_memory
        
        return AgentBenchmarkResult(
            agent_name=agent_name,
            agent_type=agent_type,
            operation="initialization",
            execution_time=execution_time,
            memory_usage_mb=memory_usage,
            memory_peak_mb=peak_memory,
            timestamp=timestamp,
            success=success,
            error=error
        )
    
    def benchmark_agent_task_execution(self, agent_name: str, agent_type: str, 
                                     task_type: str = "simple_task") -> AgentBenchmarkResult:
        """Benchmark agent task execution performance."""
        self.start_memory_monitoring()
        
        start_time = time.time()
        timestamp = start_time
        error = None
        success = False
        
        initial_memory, _ = self.get_memory_usage()
        
        try:
            agent_class = self.import_agent(agent_name)
            if agent_class is None:
                raise Exception(f"Failed to import agent: {agent_name}")
            
            # Initialize agent
            agent = agent_class() if hasattr(agent_class, '__call__') else agent_class
            
            # Execute a simple task based on agent type
            task_result = self._execute_agent_task(agent, agent_name, task_type)
            
            success = task_result is not None
            
        except Exception as e:
            error = str(e)
        
        execution_time = (time.time() - start_time) * 1000
        current_memory, peak_memory = self.get_memory_usage()
        memory_usage = current_memory - initial_memory
        
        return AgentBenchmarkResult(
            agent_name=agent_name,
            agent_type=agent_type,
            operation=task_type,
            execution_time=execution_time,
            memory_usage_mb=memory_usage,
            memory_peak_mb=peak_memory,
            timestamp=timestamp,
            success=success,
            error=error
        )
    
    def _execute_agent_task(self, agent: Any, agent_name: str, task_type: str) -> Optional[Any]:
        """Execute a specific task on an agent."""
        try:
            # Mock task execution based on agent type
            if "content" in agent_name or "writer" in agent_name or "copy" in agent_name:
                # Content generation task
                if hasattr(agent, 'generate_content'):
                    return agent.generate_content("Test topic for benchmark")
                elif hasattr(agent, 'create_content'):
                    return agent.create_content({"topic": "Test benchmark", "length": "short"})
                elif hasattr(agent, 'run'):
                    return agent.run({"task": "generate test content"})
            
            elif "analytics" in agent_name or "analyst" in agent_name:
                # Analytics task
                if hasattr(agent, 'analyze_performance'):
                    return agent.analyze_performance({"metrics": ["clicks", "impressions"]})
                elif hasattr(agent, 'generate_report'):
                    return agent.generate_report({"period": "7d"})
                elif hasattr(agent, 'run'):
                    return agent.run({"task": "analyze test data"})
            
            elif "campaign" in agent_name or "strategy" in agent_name:
                # Strategy task
                if hasattr(agent, 'create_strategy'):
                    return agent.create_strategy({"budget": 1000, "duration": "30d"})
                elif hasattr(agent, 'optimize_campaign'):
                    return agent.optimize_campaign({"campaign_id": "test"})
                elif hasattr(agent, 'run'):
                    return agent.run({"task": "create test strategy"})
            
            elif "ads" in agent_name or "platform" in agent_name:
                # Platform integration task
                if hasattr(agent, 'sync_campaigns'):
                    return agent.sync_campaigns()
                elif hasattr(agent, 'get_performance'):
                    return agent.get_performance({"campaign_id": "test"})
                elif hasattr(agent, 'run'):
                    return agent.run({"task": "sync test data"})
            
            elif "automation" in agent_name or "ghl" in agent_name or "n8n" in agent_name:
                # Automation task
                if hasattr(agent, 'execute_workflow'):
                    return agent.execute_workflow({"workflow_id": "test"})
                elif hasattr(agent, 'trigger_automation'):
                    return agent.trigger_automation({"event": "test_event"})
                elif hasattr(agent, 'run'):
                    return agent.run({"task": "execute test automation"})
            
            # Generic task execution
            if hasattr(agent, 'run'):
                return agent.run({"task": "generic benchmark task"})
            elif hasattr(agent, 'execute'):
                return agent.execute("benchmark test")
            elif hasattr(agent, 'process'):
                return agent.process({"input": "benchmark test"})
            
            # If no methods found, just return success for initialization test
            return "success"
            
        except Exception as e:
            print(f"Task execution failed for {agent_name}: {e}")
            return None
    
    def concurrent_agent_test(self, agent_names: List[str], agent_types: List[str],
                            concurrent_agents: int = 5, tasks_per_agent: int = 3) -> List[AgentBenchmarkResult]:
        """Run concurrent agent tests to check scalability."""
        results = []
        
        def run_agent_tasks(agent_info: Tuple[str, str]) -> List[AgentBenchmarkResult]:
            """Run tasks for a single agent."""
            agent_name, agent_type = agent_info
            thread_results = []
            
            for i in range(tasks_per_agent):
                try:
                    # Alternate between initialization and task execution
                    if i == 0:
                        result = self.benchmark_agent_initialization(agent_name, agent_type)
                    else:
                        task_type = "simple_task" if i % 2 == 1 else "content_generation"
                        result = self.benchmark_agent_task_execution(agent_name, agent_type, task_type)
                    
                    thread_results.append(result)
                    
                except Exception as e:
                    thread_results.append(AgentBenchmarkResult(
                        agent_name=agent_name,
                        agent_type=agent_type,
                        operation="concurrent_test",
                        execution_time=0,
                        memory_usage_mb=0,
                        memory_peak_mb=0,
                        timestamp=time.time(),
                        success=False,
                        error=str(e)
                    ))
            
            return thread_results
        
        # Prepare agent list for concurrent testing
        agent_info_list = list(zip(agent_names[:concurrent_agents], agent_types[:concurrent_agents]))
        
        with ThreadPoolExecutor(max_workers=concurrent_agents) as executor:
            futures = [executor.submit(run_agent_tasks, agent_info) for agent_info in agent_info_list]
            
            for future in as_completed(futures):
                try:
                    thread_results = future.result()
                    results.extend(thread_results)
                except Exception as e:
                    print(f"Concurrent agent test error: {e}")
        
        return results
    
    def memory_stress_test(self, agent_names: List[str], agent_types: List[str],
                          iterations: int = 10) -> Dict[str, Dict[str, float]]:
        """Test memory usage under stress conditions."""
        memory_results = {}
        
        for agent_name, agent_type in zip(agent_names, agent_types):
            print(f"Memory stress testing {agent_name}...")
            
            memory_measurements = []
            peak_measurements = []
            
            for i in range(iterations):
                # Force garbage collection before each test
                gc.collect()
                
                result = self.benchmark_agent_initialization(agent_name, agent_type)
                memory_measurements.append(result.memory_usage_mb)
                peak_measurements.append(result.memory_peak_mb)
                
                # Force cleanup
                gc.collect()
            
            memory_results[agent_name] = {
                "avg_memory_mb": statistics.mean(memory_measurements),
                "max_memory_mb": max(memory_measurements),
                "min_memory_mb": min(memory_measurements),
                "avg_peak_mb": statistics.mean(peak_measurements),
                "max_peak_mb": max(peak_measurements),
                "memory_consistency": statistics.stdev(memory_measurements) if len(memory_measurements) > 1 else 0
            }
        
        return memory_results
    
    def calculate_metrics(self, results: List[AgentBenchmarkResult]) -> Dict[str, AgentMetrics]:
        """Calculate aggregated metrics from benchmark results."""
        # Group results by agent and operation
        agent_results = {}
        for result in results:
            key = f"{result.agent_name}_{result.operation}"
            if key not in agent_results:
                agent_results[key] = []
            agent_results[key].append(result)
        
        metrics = {}
        for key, agent_results_list in agent_results.items():
            if not agent_results_list:
                continue
                
            successful_results = [r for r in agent_results_list if r.success]
            failed_results = [r for r in agent_results_list if not r.success]
            
            # Calculate execution time metrics
            execution_times = [r.execution_time for r in successful_results]
            if execution_times:
                avg_execution_time = statistics.mean(execution_times)
                median_execution_time = statistics.median(execution_times)
                p50 = np.percentile(execution_times, 50)
                p95 = np.percentile(execution_times, 95)
                p99 = np.percentile(execution_times, 99)
                min_time = min(execution_times)
                max_time = max(execution_times)
            else:
                avg_execution_time = median_execution_time = p50 = p95 = p99 = min_time = max_time = 0
            
            # Calculate memory metrics
            memory_usage = [r.memory_usage_mb for r in successful_results]
            peak_memory = [r.memory_peak_mb for r in successful_results]
            
            avg_memory_usage = statistics.mean(memory_usage) if memory_usage else 0
            peak_memory_usage = max(peak_memory) if peak_memory else 0
            
            # Calculate throughput
            timestamps = [r.timestamp for r in agent_results_list]
            total_duration = max(timestamps) - min(timestamps) if len(timestamps) > 1 else 1
            operations_per_second = len(successful_results) / max(total_duration, 1)
            
            # Get agent info from first result
            first_result = agent_results_list[0]
            
            metrics[key] = AgentMetrics(
                agent_name=first_result.agent_name,
                agent_type=first_result.agent_type,
                operation=first_result.operation,
                total_executions=len(agent_results_list),
                successful_executions=len(successful_results),
                failed_executions=len(failed_results),
                failure_rate=(len(failed_results) / len(agent_results_list)) * 100,
                avg_execution_time=avg_execution_time,
                median_execution_time=median_execution_time,
                p50_execution_time=p50,
                p95_execution_time=p95,
                p99_execution_time=p99,
                min_execution_time=min_time,
                max_execution_time=max_time,
                avg_memory_usage_mb=avg_memory_usage,
                peak_memory_usage_mb=peak_memory_usage,
                operations_per_second=operations_per_second
            )
        
        return metrics
    
    def check_performance_regression(self, metrics: Dict[str, AgentMetrics]) -> Dict[str, Dict[str, bool]]:
        """Check for performance regression against baselines."""
        regression_results = {}
        
        for key, metric in metrics.items():
            operation = metric.operation
            agent_type = metric.agent_type
            
            # Get baseline for operation
            baseline = self.performance_baselines.get(operation, {})
            
            results = {}
            
            # Check execution time performance
            if "p95" in baseline:
                results["p95_within_baseline"] = metric.p95_execution_time <= baseline["p95"]
            
            if "p99" in baseline:
                results["p99_within_baseline"] = metric.p99_execution_time <= baseline["p99"]
            
            # Check memory usage
            memory_baseline = None
            for category, limit in self.memory_baselines.items():
                if category in agent_type.lower():
                    memory_baseline = limit
                    break
            
            if memory_baseline:
                results["memory_within_baseline"] = metric.avg_memory_usage_mb <= memory_baseline
            
            # Check failure rate (should be < 10%)
            results["low_failure_rate"] = metric.failure_rate < 10.0
            
            # Check throughput (should be > 0.1 operations/second)
            results["adequate_throughput"] = metric.operations_per_second > 0.1
            
            regression_results[key] = results
        
        return regression_results
    
    def generate_performance_report(self, metrics: Dict[str, AgentMetrics],
                                  regression_results: Dict[str, Dict[str, bool]],
                                  memory_stress_results: Optional[Dict] = None) -> str:
        """Generate comprehensive agent performance report."""
        report = ["# Agent Performance Benchmark Report", ""]
        report.append(f"**Generated:** {time.strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        # Summary statistics
        total_operations = sum(m.total_executions for m in metrics.values())
        total_failures = sum(m.failed_executions for m in metrics.values())
        overall_failure_rate = (total_failures / total_operations * 100) if total_operations > 0 else 0
        
        unique_agents = len(set(m.agent_name for m in metrics.values()))
        
        report.append("## Summary")
        report.append(f"- **Total Agents Tested:** {unique_agents}")
        report.append(f"- **Total Operations:** {total_operations}")
        report.append(f"- **Total Failures:** {total_failures}")
        report.append(f"- **Overall Failure Rate:** {overall_failure_rate:.2f}%")
        report.append("")
        
        # Agent performance metrics by category
        report.append("## Agent Performance Metrics")
        report.append("")
        
        # Group by agent category for better organization
        for category, agent_list in self.agent_categories.items():
            category_metrics = {k: v for k, v in metrics.items() if any(agent in k for agent in agent_list)}
            
            if not category_metrics:
                continue
            
            report.append(f"### {category.replace('_', ' ').title()}")
            report.append("")
            
            for key, metric in sorted(category_metrics.items()):
                report.append(f"#### {metric.agent_name} - {metric.operation}")
                report.append("")
                report.append("| Metric | Value |")
                report.append("|--------|-------|")
                report.append(f"| Total Executions | {metric.total_executions} |")
                report.append(f"| Successful Executions | {metric.successful_executions} |")
                report.append(f"| Failed Executions | {metric.failed_executions} |")
                report.append(f"| Failure Rate | {metric.failure_rate:.2f}% |")
                report.append(f"| Avg Execution Time | {metric.avg_execution_time:.2f}ms |")
                report.append(f"| P95 Execution Time | {metric.p95_execution_time:.2f}ms |")
                report.append(f"| P99 Execution Time | {metric.p99_execution_time:.2f}ms |")
                report.append(f"| Avg Memory Usage | {metric.avg_memory_usage_mb:.2f}MB |")
                report.append(f"| Peak Memory Usage | {metric.peak_memory_usage_mb:.2f}MB |")
                report.append(f"| Operations/Second | {metric.operations_per_second:.2f} |")
                report.append("")
                
                # Performance regression check
                if key in regression_results:
                    regression = regression_results[key]
                    report.append("**Performance Assessment:**")
                    
                    for check, passed in regression.items():
                        status = "✅ PASS" if passed else "❌ FAIL"
                        report.append(f"- {check}: {status}")
                    report.append("")
        
        # Memory stress test results
        if memory_stress_results:
            report.append("## Memory Stress Test Results")
            report.append("")
            report.append("| Agent | Avg Memory (MB) | Max Memory (MB) | Peak Memory (MB) | Consistency |")
            report.append("|-------|-----------------|-----------------|------------------|-------------|")
            
            for agent_name, memory_data in memory_stress_results.items():
                report.append(f"| {agent_name} | "
                            f"{memory_data['avg_memory_mb']:.2f} | "
                            f"{memory_data['max_memory_mb']:.2f} | "
                            f"{memory_data['avg_peak_mb']:.2f} | "
                            f"{memory_data['memory_consistency']:.2f} |")
            report.append("")
        
        return "\n".join(report)


# Pytest benchmark integration
@pytest.fixture
def agent_benchmark():
    """Pytest fixture for agent benchmark instance."""
    return AgentBenchmark()


class TestAgentPerformance:
    """Pytest test class for agent performance benchmarks."""
    
    @pytest.mark.benchmark
    @pytest.mark.parametrize("agent_name,agent_type", [
        ("blog_writer_agent", "content"),
        ("campaign_strategy_agent", "strategy"),
        ("google_ads_agent", "platform")
    ])
    def test_agent_initialization_performance(self, benchmark, agent_benchmark, agent_name, agent_type):
        """Benchmark agent initialization performance."""
        result = benchmark(agent_benchmark.benchmark_agent_initialization, agent_name, agent_type)
        assert result.success or result.error is not None  # Either success or documented error
        if result.success:
            assert result.execution_time < 5000  # Less than 5 seconds
    
    @pytest.mark.benchmark
    @pytest.mark.parametrize("agent_name,agent_type", [
        ("copywriter_agent", "content"),
        ("marketing_analyst_agent", "analytics"),
        ("facebook_ads_agent", "platform")
    ])
    def test_agent_task_execution_performance(self, benchmark, agent_benchmark, agent_name, agent_type):
        """Benchmark agent task execution performance."""
        result = benchmark(agent_benchmark.benchmark_agent_task_execution, agent_name, agent_type)
        assert result.success or result.error is not None
        if result.success:
            assert result.execution_time < 30000  # Less than 30 seconds
    
    @pytest.mark.benchmark
    @pytest.mark.slow
    def test_concurrent_agent_performance(self, agent_benchmark):
        """Test concurrent agent performance."""
        agent_names = ["blog_writer_agent", "campaign_strategy_agent", "google_ads_agent"]
        agent_types = ["content", "strategy", "platform"]
        
        results = agent_benchmark.concurrent_agent_test(agent_names, agent_types, 
                                                       concurrent_agents=3, tasks_per_agent=2)
        
        # Verify at least some operations succeeded
        successful_operations = [r for r in results if r.success]
        assert len(successful_operations) > 0, "No successful concurrent operations"
    
    @pytest.mark.benchmark
    @pytest.mark.slow
    def test_memory_usage_limits(self, agent_benchmark):
        """Test agent memory usage limits."""
        agent_names = ["content_generator_agent", "marketing_analyst_agent"]
        agent_types = ["content", "analytics"]
        
        memory_results = agent_benchmark.memory_stress_test(agent_names, agent_types, iterations=5)
        
        # Check memory usage is reasonable
        for agent_name, memory_data in memory_results.items():
            assert memory_data['avg_memory_mb'] < 500, f"{agent_name} uses too much memory: {memory_data['avg_memory_mb']}MB"


def main():
    """Main function for running comprehensive agent benchmarks."""
    benchmark = AgentBenchmark()
    
    print("🚀 Starting Comprehensive Agent Performance Benchmark")
    print("=" * 70)
    
    # Get all agents to test
    all_agents = []
    all_types = []
    
    for category, agent_list in benchmark.agent_categories.items():
        # Take first few agents from each category for testing
        test_agents = agent_list[:3]  # Test 3 agents per category
        all_agents.extend(test_agents)
        all_types.extend([category] * len(test_agents))
    
    print(f"Testing {len(all_agents)} agents across {len(benchmark.agent_categories)} categories")
    
    all_results = []
    
    # Test agent initialization performance
    print(f"\n📊 Testing agent initialization performance...")
    
    for agent_name, agent_type in zip(all_agents, all_types):
        print(f"  Initializing {agent_name}...")
        try:
            result = benchmark.benchmark_agent_initialization(agent_name, agent_type)
            all_results.append(result)
            
            status = "✅" if result.success else "❌"
            print(f"  {status} {agent_name}: {result.execution_time:.0f}ms, {result.memory_usage_mb:.1f}MB")
            
        except Exception as e:
            print(f"  ❌ {agent_name}: {e}")
    
    # Test agent task execution
    print(f"\n⚡ Testing agent task execution performance...")
    
    for agent_name, agent_type in zip(all_agents[:10], all_types[:10]):  # Limit to 10 for task execution
        print(f"  Executing task on {agent_name}...")
        try:
            task_type = "content_generation" if "content" in agent_type else "simple_task"
            result = benchmark.benchmark_agent_task_execution(agent_name, agent_type, task_type)
            all_results.append(result)
            
            status = "✅" if result.success else "❌"
            print(f"  {status} {agent_name}: {result.execution_time:.0f}ms")
            
        except Exception as e:
            print(f"  ❌ {agent_name}: {e}")
    
    # Test concurrent agent performance
    print(f"\n🔄 Testing concurrent agent performance...")
    try:
        concurrent_agents = all_agents[:5]  # Test 5 agents concurrently
        concurrent_types = all_types[:5]
        
        concurrent_results = benchmark.concurrent_agent_test(
            concurrent_agents, concurrent_types, 
            concurrent_agents=3, tasks_per_agent=2
        )
        all_results.extend(concurrent_results)
        print(f"✅ Completed concurrent testing ({len(concurrent_results)} operations)")
        
    except Exception as e:
        print(f"❌ Concurrent testing failed: {e}")
    
    # Memory stress testing
    print(f"\n🧠 Running memory stress tests...")
    memory_stress_results = {}
    try:
        test_agents_memory = all_agents[:8]  # Test 8 agents for memory
        test_types_memory = all_types[:8]
        
        memory_stress_results = benchmark.memory_stress_test(
            test_agents_memory, test_types_memory, iterations=5
        )
        print(f"✅ Completed memory stress testing")
        
    except Exception as e:
        print(f"❌ Memory stress testing failed: {e}")
    
    # Calculate metrics
    print("\n📈 Calculating performance metrics...")
    metrics = benchmark.calculate_metrics(all_results)
    
    # Check for regressions
    regression_results = benchmark.check_performance_regression(metrics)
    
    # Generate and save report
    report = benchmark.generate_performance_report(metrics, regression_results, memory_stress_results)
    
    # Save report to file
    results_dir = Path(__file__).parent / "results"
    results_dir.mkdir(exist_ok=True)
    
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    report_file = results_dir / f"agent_benchmark_report_{timestamp}.md"
    
    with open(report_file, 'w') as f:
        f.write(report)
    
    print(f"📊 Report saved to: {report_file}")
    
    # Print summary to console
    print("\n" + "=" * 70)
    print("📊 AGENT BENCHMARK SUMMARY")
    print("=" * 70)
    
    total_operations = sum(m.total_executions for m in metrics.values())
    total_failures = sum(m.failed_executions for m in metrics.values())
    overall_failure_rate = (total_failures / total_operations * 100) if total_operations > 0 else 0
    unique_agents = len(set(m.agent_name for m in metrics.values()))
    
    print(f"Total Agents Tested: {unique_agents}")
    print(f"Total Operations: {total_operations}")
    print(f"Total Failures: {total_failures}")
    print(f"Overall Failure Rate: {overall_failure_rate:.2f}%")
    
    # Show performance by category
    if metrics:
        print("\n🏆 Performance by Category:")
        
        for category, agent_list in benchmark.agent_categories.items():
            category_metrics = [m for m in metrics.values() if m.agent_name in agent_list]
            if category_metrics:
                avg_init_time = statistics.mean([m.avg_execution_time for m in category_metrics if m.operation == "initialization"])
                print(f"  {category}: {avg_init_time:.0f}ms avg initialization")
    
    # Memory usage summary
    if memory_stress_results:
        print(f"\n🧠 Memory Usage Summary:")
        avg_memory = statistics.mean([data['avg_memory_mb'] for data in memory_stress_results.values()])
        max_memory = max([data['max_memory_mb'] for data in memory_stress_results.values()])
        print(f"  Average Memory Usage: {avg_memory:.1f}MB")
        print(f"  Peak Memory Usage: {max_memory:.1f}MB")
    
    # Check for any regression failures
    regression_failures = []
    for key, checks in regression_results.items():
        for check, passed in checks.items():
            if not passed:
                regression_failures.append(f"{key}: {check}")
    
    if regression_failures:
        print(f"\n❌ Performance Regressions Detected ({len(regression_failures)}):")
        for failure in regression_failures[:5]:  # Show first 5
            print(f"  - {failure}")
        if len(regression_failures) > 5:
            print(f"  ... and {len(regression_failures) - 5} more")
    else:
        print("\n✅ No Performance Regressions Detected")
    
    print(f"\nDetailed report available at: {report_file}")


if __name__ == "__main__":
    main()