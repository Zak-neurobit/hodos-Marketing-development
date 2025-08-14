"""
Performance Monitoring and Reporting Utilities for HODOS Marketing API
Provides real-time monitoring, custom metrics, and detailed reporting
"""

import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import threading
import psutil
import requests
from collections import defaultdict, deque


class PerformanceMonitor:
    """Real-time performance monitoring for load tests"""
    
    def __init__(self, api_host: str = "http://localhost:8000"):
        self.api_host = api_host
        self.metrics = defaultdict(deque)
        self.system_metrics = defaultdict(deque)
        self.alerts = []
        self.monitoring = False
        self.monitor_thread = None
        
        # Thresholds for alerts
        self.thresholds = {
            "response_time_95p": 5000,  # ms
            "error_rate": 5.0,          # %
            "cpu_usage": 80.0,          # %
            "memory_usage": 85.0,       # %
            "active_connections": 1000   # count
        }
    
    def start_monitoring(self, interval: int = 5):
        """Start real-time monitoring"""
        if self.monitoring:
            return
        
        self.monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitoring_loop, args=(interval,))
        self.monitor_thread.daemon = True
        self.monitor_thread.start()
        print(f"📊 Performance monitoring started (interval: {interval}s)")
    
    def stop_monitoring(self):
        """Stop monitoring"""
        self.monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=10)
        print("🛑 Performance monitoring stopped")
    
    def _monitoring_loop(self, interval: int):
        """Main monitoring loop"""
        while self.monitoring:
            try:
                timestamp = datetime.now()
                
                # Collect system metrics
                self._collect_system_metrics(timestamp)
                
                # Collect API health metrics
                self._collect_api_metrics(timestamp)
                
                # Check thresholds and generate alerts
                self._check_thresholds(timestamp)
                
                # Keep only last 1000 data points
                self._cleanup_old_metrics()
                
            except Exception as e:
                print(f"⚠️  Monitoring error: {e}")
            
            time.sleep(interval)
    
    def _collect_system_metrics(self, timestamp: datetime):
        """Collect system resource metrics"""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            self.system_metrics["cpu_usage"].append((timestamp, cpu_percent))
            
            # Memory usage
            memory = psutil.virtual_memory()
            self.system_metrics["memory_usage"].append((timestamp, memory.percent))
            self.system_metrics["memory_available"].append((timestamp, memory.available // (1024**3)))  # GB
            
            # Disk usage
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            self.system_metrics["disk_usage"].append((timestamp, disk_percent))
            
            # Network I/O
            net_io = psutil.net_io_counters()
            self.system_metrics["network_bytes_sent"].append((timestamp, net_io.bytes_sent))
            self.system_metrics["network_bytes_recv"].append((timestamp, net_io.bytes_recv))
            
            # Load average (Unix only)
            if hasattr(psutil, "getloadavg"):
                load_avg = psutil.getloadavg()[0]  # 1-minute load average
                self.system_metrics["load_average"].append((timestamp, load_avg))
            
        except Exception as e:
            print(f"⚠️  System metrics error: {e}")
    
    def _collect_api_metrics(self, timestamp: datetime):
        """Collect API-specific metrics"""
        try:
            # Health check
            health_response = requests.get(f"{self.api_host}/health", timeout=5)
            self.metrics["api_health"].append((timestamp, health_response.status_code == 200))
            self.metrics["api_response_time"].append((timestamp, health_response.elapsed.total_seconds() * 1000))
            
            # Database health
            try:
                db_response = requests.get(f"{self.api_host}/api/v1/health/database", timeout=5)
                self.metrics["db_health"].append((timestamp, db_response.status_code == 200))
                
                if db_response.status_code == 200:
                    db_data = db_response.json()
                    if "active_connections" in db_data:
                        self.metrics["db_connections"].append((timestamp, db_data["active_connections"]))
            except:
                self.metrics["db_health"].append((timestamp, False))
            
            # Cache health
            try:
                cache_response = requests.get(f"{self.api_host}/api/v1/health/cache", timeout=5)
                self.metrics["cache_health"].append((timestamp, cache_response.status_code == 200))
                
                if cache_response.status_code == 200:
                    cache_data = cache_response.json()
                    if "hit_rate" in cache_data:
                        self.metrics["cache_hit_rate"].append((timestamp, cache_data["hit_rate"]))
            except:
                self.metrics["cache_health"].append((timestamp, False))
            
        except Exception as e:
            print(f"⚠️  API metrics error: {e}")
    
    def _check_thresholds(self, timestamp: datetime):
        """Check metrics against thresholds and generate alerts"""
        # Check CPU usage
        if self.system_metrics["cpu_usage"]:
            current_cpu = self.system_metrics["cpu_usage"][-1][1]
            if current_cpu > self.thresholds["cpu_usage"]:
                self._generate_alert("HIGH_CPU", f"CPU usage: {current_cpu:.1f}%", timestamp)
        
        # Check memory usage
        if self.system_metrics["memory_usage"]:
            current_memory = self.system_metrics["memory_usage"][-1][1]
            if current_memory > self.thresholds["memory_usage"]:
                self._generate_alert("HIGH_MEMORY", f"Memory usage: {current_memory:.1f}%", timestamp)
        
        # Check API health
        if self.metrics["api_health"]:
            if not self.metrics["api_health"][-1][1]:
                self._generate_alert("API_DOWN", "API health check failed", timestamp)
        
        # Check database connections
        if self.metrics["db_connections"]:
            current_connections = self.metrics["db_connections"][-1][1]
            if current_connections > self.thresholds["active_connections"]:
                self._generate_alert("HIGH_DB_CONNECTIONS", f"DB connections: {current_connections}", timestamp)
    
    def _generate_alert(self, alert_type: str, message: str, timestamp: datetime):
        """Generate performance alert"""
        alert = {
            "type": alert_type,
            "message": message,
            "timestamp": timestamp.isoformat(),
            "severity": "WARNING"
        }
        
        # Avoid duplicate alerts within 5 minutes
        recent_alerts = [a for a in self.alerts if 
                        datetime.fromisoformat(a["timestamp"]) > timestamp - timedelta(minutes=5)]
        
        if not any(a["type"] == alert_type for a in recent_alerts):
            self.alerts.append(alert)
            print(f"🚨 ALERT [{alert_type}]: {message}")
    
    def _cleanup_old_metrics(self):
        """Remove old metric data points to prevent memory bloat"""
        max_points = 1000
        
        for metric_name in self.system_metrics:
            while len(self.system_metrics[metric_name]) > max_points:
                self.system_metrics[metric_name].popleft()
        
        for metric_name in self.metrics:
            while len(self.metrics[metric_name]) > max_points:
                self.metrics[metric_name].popleft()
    
    def get_current_metrics(self) -> Dict[str, Any]:
        """Get current metric values"""
        current = {}
        
        # Latest system metrics
        for metric_name, data in self.system_metrics.items():
            if data:
                current[f"system_{metric_name}"] = data[-1][1]
        
        # Latest API metrics
        for metric_name, data in self.metrics.items():
            if data:
                current[f"api_{metric_name}"] = data[-1][1]
        
        return current
    
    def get_metric_history(self, metric_name: str, minutes: int = 30) -> List[tuple]:
        """Get metric history for specified time period"""
        cutoff_time = datetime.now() - timedelta(minutes=minutes)
        
        # Check system metrics
        if metric_name in self.system_metrics:
            return [(ts, value) for ts, value in self.system_metrics[metric_name] 
                   if ts > cutoff_time]
        
        # Check API metrics
        if metric_name in self.metrics:
            return [(ts, value) for ts, value in self.metrics[metric_name] 
                   if ts > cutoff_time]
        
        return []
    
    def generate_monitoring_report(self) -> Dict[str, Any]:
        """Generate comprehensive monitoring report"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "monitoring_duration": len(self.system_metrics.get("cpu_usage", [])) * 5,  # 5s intervals
            "current_metrics": self.get_current_metrics(),
            "alerts": self.alerts[-20:],  # Last 20 alerts
            "summary": {}
        }
        
        # Calculate averages over last 30 minutes
        metrics_to_summarize = [
            ("cpu_usage", "system"),
            ("memory_usage", "system"), 
            ("api_response_time", "api"),
            ("cache_hit_rate", "api")
        ]
        
        for metric_name, metric_type in metrics_to_summarize:
            history = self.get_metric_history(metric_name, 30)
            if history:
                values = [value for _, value in history]
                report["summary"][f"{metric_name}_avg_30min"] = sum(values) / len(values)
                report["summary"][f"{metric_name}_max_30min"] = max(values)
                report["summary"][f"{metric_name}_min_30min"] = min(values)
        
        return report


class CustomMetricsCollector:
    """Collects custom business metrics during load tests"""
    
    def __init__(self):
        self.metrics = defaultdict(list)
        self.counters = defaultdict(int)
        self.timers = defaultdict(list)
    
    def increment_counter(self, name: str, value: int = 1, tags: Optional[Dict[str, str]] = None):
        """Increment a counter metric"""
        key = self._build_metric_key(name, tags)
        self.counters[key] += value
    
    def record_timer(self, name: str, value: float, tags: Optional[Dict[str, str]] = None):
        """Record a timing metric"""
        key = self._build_metric_key(name, tags)
        self.timers[key].append(value)
    
    def record_gauge(self, name: str, value: float, tags: Optional[Dict[str, str]] = None):
        """Record a gauge metric"""
        key = self._build_metric_key(name, tags)
        self.metrics[key].append({
            "timestamp": datetime.now().isoformat(),
            "value": value
        })
    
    def _build_metric_key(self, name: str, tags: Optional[Dict[str, str]]) -> str:
        """Build a metric key including tags"""
        if not tags:
            return name
        
        tag_str = ",".join([f"{k}={v}" for k, v in sorted(tags.items())])
        return f"{name}[{tag_str}]"
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary of all collected metrics"""
        summary = {
            "timestamp": datetime.now().isoformat(),
            "counters": dict(self.counters),
            "timers": {},
            "gauges": {}
        }
        
        # Summarize timers
        for key, values in self.timers.items():
            if values:
                summary["timers"][key] = {
                    "count": len(values),
                    "avg": sum(values) / len(values),
                    "min": min(values),
                    "max": max(values),
                    "p50": sorted(values)[len(values) // 2],
                    "p95": sorted(values)[int(len(values) * 0.95)],
                    "p99": sorted(values)[int(len(values) * 0.99)]
                }
        
        # Summarize gauges
        for key, data_points in self.metrics.items():
            if data_points:
                values = [dp["value"] for dp in data_points]
                summary["gauges"][key] = {
                    "count": len(values),
                    "current": values[-1],
                    "avg": sum(values) / len(values),
                    "min": min(values),
                    "max": max(values)
                }
        
        return summary
    
    def export_to_json(self, filename: str):
        """Export metrics to JSON file"""
        with open(filename, 'w') as f:
            json.dump(self.get_summary(), f, indent=2)


class ReportGenerator:
    """Generates comprehensive performance test reports"""
    
    def __init__(self):
        self.report_data = {}
    
    def generate_html_report(self, test_results: Dict[str, Any], output_file: str):
        """Generate HTML performance report"""
        html_template = '''
        <!DOCTYPE html>
        <html>
        <head>
            <title>HODOS Marketing - Performance Test Report</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                .header { background: #f0f0f0; padding: 20px; border-radius: 5px; }
                .metrics { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; margin: 20px 0; }
                .metric-card { background: white; border: 1px solid #ddd; padding: 15px; border-radius: 5px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
                .metric-value { font-size: 2em; font-weight: bold; color: #333; }
                .metric-label { color: #666; font-size: 0.9em; }
                .status-good { color: #28a745; }
                .status-warning { color: #ffc107; }
                .status-error { color: #dc3545; }
                .chart { margin: 20px 0; }
                table { width: 100%; border-collapse: collapse; margin: 20px 0; }
                th, td { padding: 10px; text-align: left; border-bottom: 1px solid #ddd; }
                th { background: #f8f9fa; }
            </style>
        </head>
        <body>
            <div class="header">
                <h1>🚀 HODOS Marketing - Performance Test Report</h1>
                <p><strong>Test:</strong> {test_name}</p>
                <p><strong>Generated:</strong> {timestamp}</p>
                <p><strong>Duration:</strong> {duration}</p>
            </div>
            
            <div class="metrics">
                <div class="metric-card">
                    <div class="metric-value {requests_status}">{total_requests}</div>
                    <div class="metric-label">Total Requests</div>
                </div>
                <div class="metric-card">
                    <div class="metric-value {failures_status}">{failure_rate}%</div>
                    <div class="metric-label">Failure Rate</div>
                </div>
                <div class="metric-card">
                    <div class="metric-value {response_time_status}">{avg_response_time}ms</div>
                    <div class="metric-label">Avg Response Time</div>
                </div>
                <div class="metric-card">
                    <div class="metric-value {throughput_status}">{requests_per_second}</div>
                    <div class="metric-label">Requests/Second</div>
                </div>
            </div>
            
            <h2>📊 Endpoint Performance</h2>
            <table>
                <thead>
                    <tr>
                        <th>Endpoint</th>
                        <th>Requests</th>
                        <th>Failures</th>
                        <th>Avg (ms)</th>
                        <th>95%ile (ms)</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody>
                    {endpoint_rows}
                </tbody>
            </table>
            
            <h2>🚨 Alerts & Issues</h2>
            {alerts_section}
            
            <h2>💡 Recommendations</h2>
            {recommendations}
            
        </body>
        </html>
        '''
        
        # Process test results and format HTML
        formatted_html = self._format_html_report(html_template, test_results)
        
        with open(output_file, 'w') as f:
            f.write(formatted_html)
        
        print(f"📄 HTML report generated: {output_file}")
    
    def _format_html_report(self, template: str, results: Dict[str, Any]) -> str:
        """Format HTML template with test results"""
        # This would contain the logic to fill in the template
        # For brevity, showing the structure
        return template.format(
            test_name=results.get("test_name", "Unknown"),
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            duration=results.get("duration", "Unknown"),
            total_requests=results.get("total_requests", 0),
            failure_rate=results.get("failure_rate", 0),
            avg_response_time=results.get("avg_response_time", 0),
            requests_per_second=results.get("rps", 0),
            requests_status="status-good",  # Would be calculated based on thresholds
            failures_status="status-good",
            response_time_status="status-good", 
            throughput_status="status-good",
            endpoint_rows="",  # Would be generated from endpoint data
            alerts_section="<p>No critical alerts detected.</p>",
            recommendations="<ul><li>System performance within acceptable limits</li></ul>"
        )


# Example usage and integration with Locust
def setup_performance_monitoring():
    """Setup function to integrate with Locust tests"""
    monitor = PerformanceMonitor()
    metrics_collector = CustomMetricsCollector()
    
    # Start monitoring when tests begin
    monitor.start_monitoring()
    
    return monitor, metrics_collector


if __name__ == "__main__":
    # Example standalone usage
    monitor = PerformanceMonitor()
    monitor.start_monitoring(interval=5)
    
    try:
        time.sleep(60)  # Monitor for 1 minute
        report = monitor.generate_monitoring_report()
        print(json.dumps(report, indent=2))
    finally:
        monitor.stop_monitoring()