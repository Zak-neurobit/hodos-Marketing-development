#!/usr/bin/env python3
"""
Redis Sentinel Health Monitor
HODOS Marketing Platform - Production Ready Health Monitoring
"""

import logging
import time
import json
import os
import sys
import asyncio
import aiohttp
import redis
from redis.sentinel import Sentinel
from redis.exceptions import ConnectionError, TimeoutError
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/app/logs/health_monitor.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class HealthMetric:
    """Health metric data structure"""
    timestamp: datetime
    service: str
    metric_type: str
    value: float
    status: str
    details: Dict[str, Any]

@dataclass
class AlertConfig:
    """Alert configuration"""
    webhook_url: Optional[str] = None
    email_recipients: List[str] = None
    slack_webhook: Optional[str] = None
    alert_threshold_errors: int = 3
    alert_threshold_latency_ms: int = 1000
    alert_cooldown_minutes: int = 15

class RedisSentinelHealthMonitor:
    """Comprehensive Redis Sentinel health monitoring"""
    
    def __init__(self):
        # Configuration from environment
        self.redis_password = os.getenv('REDIS_PASSWORD')
        self.sentinel_hosts = self._parse_sentinel_hosts()
        self.master_name = os.getenv('MASTER_NAME', 'hodos-redis-master')
        self.monitor_interval = int(os.getenv('MONITOR_INTERVAL', 30))
        
        # Alert configuration
        self.alert_config = AlertConfig(
            webhook_url=os.getenv('SENTINEL_ALERT_WEBHOOK'),
            email_recipients=self._parse_email_recipients(),
            slack_webhook=os.getenv('SLACK_WEBHOOK'),
            alert_threshold_errors=int(os.getenv('ALERT_THRESHOLD_ERRORS', 3)),
            alert_threshold_latency_ms=int(os.getenv('ALERT_THRESHOLD_LATENCY_MS', 1000)),
            alert_cooldown_minutes=int(os.getenv('ALERT_COOLDOWN_MINUTES', 15))
        )
        
        # State tracking
        self.metrics_history: List[HealthMetric] = []
        self.last_alerts: Dict[str, datetime] = {}
        self.error_counts: Dict[str, int] = {}
        self.sentinel = None
        
        # Performance tracking
        self.performance_metrics = {
            'master_latency': [],
            'slave_latency': [],
            'failover_count': 0,
            'uptime_start': datetime.utcnow()
        }
        
        self._initialize_sentinel()
    
    def _parse_sentinel_hosts(self) -> List[tuple]:
        """Parse sentinel hosts from environment"""
        hosts_str = os.getenv('SENTINEL_HOSTS', 'redis-sentinel-1:26379,redis-sentinel-2:26380,redis-sentinel-3:26381')
        hosts = []
        for host_port in hosts_str.split(','):
            host, port = host_port.strip().split(':')
            hosts.append((host, int(port)))
        return hosts
    
    def _parse_email_recipients(self) -> List[str]:
        """Parse email recipients from environment"""
        recipients_str = os.getenv('ALERT_EMAIL_RECIPIENTS', '')
        if recipients_str:
            return [email.strip() for email in recipients_str.split(',')]
        return []
    
    def _initialize_sentinel(self):
        """Initialize Sentinel connection"""
        try:
            logger.info(f"Initializing Sentinel monitoring for {self.sentinel_hosts}")
            self.sentinel = Sentinel(
                self.sentinel_hosts,
                sentinel_kwargs={
                    'password': self.redis_password,
                    'socket_timeout': 5,
                    'socket_connect_timeout': 5
                }
            )
            logger.info("Sentinel monitoring initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Sentinel: {e}")
            raise
    
    async def check_master_health(self) -> HealthMetric:
        """Check master Redis instance health"""
        start_time = time.time()
        
        try:
            # Discover current master
            master_info = self.sentinel.discover_master(self.master_name)
            master_host, master_port = master_info
            
            # Connect to master
            master_client = redis.Redis(
                host=master_host,
                port=master_port,
                password=self.redis_password,
                socket_timeout=5
            )
            
            # Perform health checks
            ping_start = time.time()
            ping_result = master_client.ping()
            ping_latency = (time.time() - ping_start) * 1000
            
            # Get Redis info
            info = master_client.info()
            memory_usage = info.get('used_memory_human', 'unknown')
            connected_clients = info.get('connected_clients', 0)
            
            # Performance metrics
            self.performance_metrics['master_latency'].append(ping_latency)
            if len(self.performance_metrics['master_latency']) > 100:
                self.performance_metrics['master_latency'].pop(0)
            
            status = 'healthy'
            if ping_latency > self.alert_config.alert_threshold_latency_ms:
                status = 'degraded'
            
            details = {
                'host': master_host,
                'port': master_port,
                'latency_ms': round(ping_latency, 2),
                'memory_usage': memory_usage,
                'connected_clients': connected_clients,
                'ping_success': ping_result
            }
            
            # Reset error count on success
            self.error_counts['master'] = 0
            
            return HealthMetric(
                timestamp=datetime.utcnow(),
                service='redis-master',
                metric_type='health_check',
                value=ping_latency,
                status=status,
                details=details
            )
            
        except Exception as e:
            self.error_counts['master'] = self.error_counts.get('master', 0) + 1
            logger.error(f"Master health check failed: {e}")
            
            return HealthMetric(
                timestamp=datetime.utcnow(),
                service='redis-master',
                metric_type='health_check',
                value=-1,
                status='unhealthy',
                details={'error': str(e), 'error_count': self.error_counts['master']}
            )
    
    async def check_slaves_health(self) -> List[HealthMetric]:
        """Check slave Redis instances health"""
        metrics = []
        
        try:
            slaves = self.sentinel.discover_slaves(self.master_name)
            
            for i, (slave_host, slave_port) in enumerate(slaves):
                try:
                    slave_client = redis.Redis(
                        host=slave_host,
                        port=slave_port,
                        password=self.redis_password,
                        socket_timeout=5
                    )
                    
                    ping_start = time.time()
                    ping_result = slave_client.ping()
                    ping_latency = (time.time() - ping_start) * 1000
                    
                    info = slave_client.info('replication')
                    replication_lag = info.get('master_last_io_seconds_ago', 0)
                    
                    # Performance tracking
                    self.performance_metrics['slave_latency'].append(ping_latency)
                    if len(self.performance_metrics['slave_latency']) > 100:
                        self.performance_metrics['slave_latency'].pop(0)
                    
                    status = 'healthy'
                    if replication_lag > 10:  # Alert if lag > 10 seconds
                        status = 'degraded'
                    if ping_latency > self.alert_config.alert_threshold_latency_ms:
                        status = 'degraded'
                    
                    details = {
                        'host': slave_host,
                        'port': slave_port,
                        'latency_ms': round(ping_latency, 2),
                        'replication_lag_seconds': replication_lag,
                        'ping_success': ping_result
                    }
                    
                    # Reset error count on success
                    self.error_counts[f'slave-{i}'] = 0
                    
                    metrics.append(HealthMetric(
                        timestamp=datetime.utcnow(),
                        service=f'redis-slave-{i+1}',
                        metric_type='health_check',
                        value=ping_latency,
                        status=status,
                        details=details
                    ))
                    
                except Exception as e:
                    self.error_counts[f'slave-{i}'] = self.error_counts.get(f'slave-{i}', 0) + 1
                    logger.error(f"Slave {i+1} health check failed: {e}")
                    
                    metrics.append(HealthMetric(
                        timestamp=datetime.utcnow(),
                        service=f'redis-slave-{i+1}',
                        metric_type='health_check',
                        value=-1,
                        status='unhealthy',
                        details={'error': str(e), 'error_count': self.error_counts[f'slave-{i}']}
                    ))
        
        except Exception as e:
            logger.error(f"Failed to discover slaves: {e}")
            metrics.append(HealthMetric(
                timestamp=datetime.utcnow(),
                service='redis-slaves',
                metric_type='health_check',
                value=-1,
                status='unhealthy',
                details={'error': f'Discovery failed: {e}'}
            ))
        
        return metrics
    
    async def check_sentinels_health(self) -> List[HealthMetric]:
        """Check Sentinel instances health"""
        metrics = []
        
        for i, (sentinel_host, sentinel_port) in enumerate(self.sentinel_hosts):
            try:
                sentinel_client = redis.Redis(
                    host=sentinel_host,
                    port=sentinel_port,
                    password=self.redis_password,
                    socket_timeout=5
                )
                
                ping_start = time.time()
                ping_result = sentinel_client.ping()
                ping_latency = (time.time() - ping_start) * 1000
                
                # Get sentinel info
                info = sentinel_client.execute_command('SENTINEL', 'MASTERS')
                master_count = len(info) if info else 0
                
                details = {
                    'host': sentinel_host,
                    'port': sentinel_port,
                    'latency_ms': round(ping_latency, 2),
                    'masters_monitored': master_count,
                    'ping_success': ping_result
                }
                
                # Reset error count on success
                self.error_counts[f'sentinel-{i}'] = 0
                
                metrics.append(HealthMetric(
                    timestamp=datetime.utcnow(),
                    service=f'redis-sentinel-{i+1}',
                    metric_type='health_check',
                    value=ping_latency,
                    status='healthy',
                    details=details
                ))
                
            except Exception as e:
                self.error_counts[f'sentinel-{i}'] = self.error_counts.get(f'sentinel-{i}', 0) + 1
                logger.error(f"Sentinel {i+1} health check failed: {e}")
                
                metrics.append(HealthMetric(
                    timestamp=datetime.utcnow(),
                    service=f'redis-sentinel-{i+1}',
                    metric_type='health_check',
                    value=-1,
                    status='unhealthy',
                    details={'error': str(e), 'error_count': self.error_counts[f'sentinel-{i}']}
                ))
        
        return metrics
    
    async def send_alert(self, alert_type: str, message: str, details: Dict[str, Any]):
        """Send alert through configured channels"""
        alert_key = f"{alert_type}_{details.get('service', 'unknown')}"
        
        # Check cooldown
        last_alert = self.last_alerts.get(alert_key)
        if last_alert:
            cooldown = timedelta(minutes=self.alert_config.alert_cooldown_minutes)
            if datetime.utcnow() - last_alert < cooldown:
                return  # Skip alert due to cooldown
        
        self.last_alerts[alert_key] = datetime.utcnow()
        
        alert_data = {
            'timestamp': datetime.utcnow().isoformat(),
            'alert_type': alert_type,
            'message': message,
            'details': details,
            'environment': 'production',
            'service': 'redis-sentinel-ha'
        }
        
        # Send webhook alert
        if self.alert_config.webhook_url:
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        self.alert_config.webhook_url,
                        json=alert_data,
                        timeout=aiohttp.ClientTimeout(total=10)
                    ) as response:
                        if response.status == 200:
                            logger.info(f"Alert sent via webhook: {alert_type}")
                        else:
                            logger.error(f"Webhook alert failed: {response.status}")
            except Exception as e:
                logger.error(f"Failed to send webhook alert: {e}")
        
        # Send Slack alert
        if self.alert_config.slack_webhook:
            try:
                slack_payload = {
                    'text': f"🚨 Redis Sentinel Alert: {message}",
                    'attachments': [{
                        'color': 'danger' if alert_type == 'critical' else 'warning',
                        'fields': [
                            {'title': 'Service', 'value': details.get('service', 'unknown'), 'short': True},
                            {'title': 'Time', 'value': alert_data['timestamp'], 'short': True},
                            {'title': 'Details', 'value': json.dumps(details, indent=2), 'short': False}
                        ]
                    }]
                }
                
                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        self.alert_config.slack_webhook,
                        json=slack_payload,
                        timeout=aiohttp.ClientTimeout(total=10)
                    ) as response:
                        if response.status == 200:
                            logger.info(f"Alert sent via Slack: {alert_type}")
                        else:
                            logger.error(f"Slack alert failed: {response.status}")
            except Exception as e:
                logger.error(f"Failed to send Slack alert: {e}")
        
        logger.warning(f"ALERT [{alert_type}]: {message} - {details}")
    
    async def analyze_metrics(self, metrics: List[HealthMetric]):
        """Analyze metrics and trigger alerts if needed"""
        for metric in metrics:
            service_key = metric.service.replace('-', '_')
            
            # Check for critical errors
            if metric.status == 'unhealthy':
                error_count = metric.details.get('error_count', 1)
                if error_count >= self.alert_config.alert_threshold_errors:
                    await self.send_alert(
                        'critical',
                        f"{metric.service} is unhealthy with {error_count} consecutive errors",
                        metric.details
                    )
            
            # Check for performance degradation
            elif metric.status == 'degraded':
                if metric.value > self.alert_config.alert_threshold_latency_ms:
                    await self.send_alert(
                        'warning',
                        f"{metric.service} has high latency: {metric.value:.2f}ms",
                        metric.details
                    )
            
            # Check for replication lag
            if 'replication_lag_seconds' in metric.details:
                lag = metric.details['replication_lag_seconds']
                if lag > 30:  # Alert if replication lag > 30 seconds
                    await self.send_alert(
                        'warning',
                        f"{metric.service} has high replication lag: {lag}s",
                        metric.details
                    )
    
    def generate_health_report(self) -> Dict[str, Any]:
        """Generate comprehensive health report"""
        recent_metrics = [m for m in self.metrics_history if m.timestamp > datetime.utcnow() - timedelta(hours=1)]
        
        # Calculate averages
        master_latencies = [m.value for m in recent_metrics if m.service == 'redis-master' and m.value > 0]
        slave_latencies = [m.value for m in recent_metrics if 'slave' in m.service and m.value > 0]
        
        avg_master_latency = sum(master_latencies) / len(master_latencies) if master_latencies else 0
        avg_slave_latency = sum(slave_latencies) / len(slave_latencies) if slave_latencies else 0
        
        # Count statuses
        status_counts = {}
        for metric in recent_metrics:
            status_counts[metric.status] = status_counts.get(metric.status, 0) + 1
        
        uptime = datetime.utcnow() - self.performance_metrics['uptime_start']
        
        return {
            'timestamp': datetime.utcnow().isoformat(),
            'overall_status': 'healthy' if status_counts.get('unhealthy', 0) == 0 else 'degraded',
            'uptime_hours': round(uptime.total_seconds() / 3600, 2),
            'performance': {
                'avg_master_latency_ms': round(avg_master_latency, 2),
                'avg_slave_latency_ms': round(avg_slave_latency, 2),
                'total_failovers': self.performance_metrics['failover_count']
            },
            'status_summary': status_counts,
            'error_counts': dict(self.error_counts),
            'recent_metrics_count': len(recent_metrics),
            'last_check': datetime.utcnow().isoformat()
        }
    
    def save_health_report(self):
        """Save health report to file"""
        report = self.generate_health_report()
        
        os.makedirs('/app/logs', exist_ok=True)
        report_file = f'/app/logs/health_report_{datetime.utcnow().strftime("%Y%m%d")}.json'
        
        try:
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
            logger.info(f"Health report saved: {report_file}")
        except Exception as e:
            logger.error(f"Failed to save health report: {e}")
    
    async def monitoring_loop(self):
        """Main monitoring loop"""
        logger.info(f"Starting health monitoring loop (interval: {self.monitor_interval}s)")
        
        while True:
            try:
                # Collect all health metrics
                master_metric = await self.check_master_health()
                slave_metrics = await self.check_slaves_health()
                sentinel_metrics = await self.check_sentinels_health()
                
                all_metrics = [master_metric] + slave_metrics + sentinel_metrics
                
                # Store metrics
                self.metrics_history.extend(all_metrics)
                
                # Keep only recent metrics (last 24 hours)
                cutoff_time = datetime.utcnow() - timedelta(hours=24)
                self.metrics_history = [m for m in self.metrics_history if m.timestamp > cutoff_time]
                
                # Analyze and alert
                await self.analyze_metrics(all_metrics)
                
                # Log summary
                healthy_count = sum(1 for m in all_metrics if m.status == 'healthy')
                total_count = len(all_metrics)
                logger.info(f"Health check complete: {healthy_count}/{total_count} services healthy")
                
                # Save report every hour
                if datetime.utcnow().minute == 0:
                    self.save_health_report()
                
            except Exception as e:
                logger.error(f"Monitoring loop error: {e}")
            
            await asyncio.sleep(self.monitor_interval)

async def main():
    """Main entry point"""
    try:
        monitor = RedisSentinelHealthMonitor()
        await monitor.monitoring_loop()
    except KeyboardInterrupt:
        logger.info("Health monitor stopped by user")
    except Exception as e:
        logger.error(f"Health monitor failed: {e}")
        sys.exit(1)

if __name__ == '__main__':
    asyncio.run(main())