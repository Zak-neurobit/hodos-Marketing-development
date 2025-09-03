# Redis Sentinel Monitoring Guide

**HODOS Marketing Platform - Redis HA Monitoring and Operations**

## Overview

This document covers comprehensive monitoring, alerting, and operational procedures for the Redis Sentinel High Availability setup in the HODOS Marketing platform.

## Monitoring Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                 Monitoring Architecture                      │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────────────────────────────────────────────────┐    │
│  │              External Alerts                        │    │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────────────┐     │    │
│  │  │  Slack   │ │ Webhook  │ │     Email        │     │    │
│  │  └──────────┘ └──────────┘ └──────────────────┘     │    │
│  └─────────────────────────────────────────────────────┘    │
│                              ▲                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │          Health Monitor Container               │    │
│  │                                                     │    │
│  │  • Real-time health checks                         │    │
│  │  • Performance metrics collection                  │    │
│  │  • Failover event tracking                         │    │
│  │  • Alert generation and routing                    │    │
│  └─────────────────────────────────────────────────────┘    │
│                              ▲                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │             Redis Sentinel Cluster                 │    │
│  │                                                     │    │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐    │    │
│  │  │Master   │ │Slave-1  │ │Slave-2  │ │Sentinel │    │    │
│  │  └─────────┘ └─────────┘ └─────────┘ └─────────┘    │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

## Key Monitoring Metrics

### 1. Availability Metrics

| Metric | Description | Normal Range | Alert Threshold |
|--------|-------------|--------------|-----------------|
| **Service Uptime** | Percentage of time service is available | > 99.9% | < 99% |
| **Master Reachability** | Master instance responding to ping | 100% | < 100% |
| **Slave Reachability** | Slave instances responding to ping | 100% | < 100% |
| **Sentinel Quorum** | Number of sentinels in agreement | 3/3 or 2/3 | < 2/3 |

### 2. Performance Metrics

| Metric | Description | Normal Range | Alert Threshold |
|--------|-------------|--------------|-----------------|
| **Response Latency** | Average response time for operations | < 1ms | > 10ms |
| **P95 Latency** | 95th percentile response time | < 5ms | > 50ms |
| **P99 Latency** | 99th percentile response time | < 10ms | > 100ms |
| **Throughput** | Operations per second | > 1000 ops/sec | < 100 ops/sec |
| **Connection Count** | Active client connections | 50-500 | > 800 |

### 3. Replication Metrics

| Metric | Description | Normal Range | Alert Threshold |
|--------|-------------|--------------|-----------------|
| **Replication Lag** | Seconds behind master | < 1 second | > 10 seconds |
| **Replication Offset** | Bytes difference from master | < 1MB | > 10MB |
| **Slave Sync Status** | Replication state | "connected" | "disconnected" |
| **Master Link Status** | Master connection health | "up" | "down" |

### 4. Resource Metrics

| Metric | Description | Normal Range | Alert Threshold |
|--------|-------------|--------------|-----------------|
| **Memory Usage** | Redis memory consumption | < 80% | > 90% |
| **CPU Usage** | Process CPU utilization | < 50% | > 80% |
| **Disk I/O** | Persistence operation load | < 50MB/s | > 100MB/s |
| **Network I/O** | Network traffic volume | < 50MB/s | > 200MB/s |

## Health Monitor Configuration

### Environment Variables

```bash
# Core Configuration
REDIS_PASSWORD=your_secure_password
SENTINEL_HOSTS=redis-sentinel-1:26379,redis-sentinel-2:26380,redis-sentinel-3:26381
MASTER_NAME=hodos-redis-master
MONITOR_INTERVAL=30

# Alert Configuration
ALERT_THRESHOLD_ERRORS=3
ALERT_THRESHOLD_LATENCY_MS=1000
ALERT_COOLDOWN_MINUTES=15

# Notification Endpoints
SENTINEL_ALERT_WEBHOOK=https://your-api.com/alerts
ALERT_EMAIL_RECIPIENTS=ops@yourdomain.com,admin@yourdomain.com
SLACK_WEBHOOK=https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK
```

### Custom Alert Rules

Create custom monitoring rules by editing the health monitor:

```python
# Example custom rule in health_monitor.py
async def check_custom_business_logic(self):
    """Custom business logic health check"""
    try:
        # Check critical application metrics
        cache_hit_rate = await self.get_cache_hit_rate()
        if cache_hit_rate < 0.8:  # Less than 80% hit rate
            await self.send_alert(
                'warning',
                f'Cache hit rate low: {cache_hit_rate:.2%}',
                {'cache_hit_rate': cache_hit_rate}
            )
        
        # Check session store health
        active_sessions = await self.get_active_sessions_count()
        if active_sessions > 10000:  # High session load
            await self.send_alert(
                'info', 
                f'High session load: {active_sessions} active sessions',
                {'active_sessions': active_sessions}
            )
            
    except Exception as e:
        logger.error(f"Custom health check failed: {e}")
```

## Dashboard Integration

### Grafana Dashboard Setup

1. **Install Grafana** (if not already running):
   ```bash
   docker run -d -p 3000:3000 --name grafana grafana/grafana
   ```

2. **Configure Prometheus data source** pointing to the health monitor metrics

3. **Import Redis Sentinel dashboard** with key panels:
   - Service availability overview
   - Response time trends
   - Replication lag monitoring
   - Error rate tracking
   - Resource utilization

### Sample Grafana Queries

```promql
# Average response time over 5 minutes
avg(rate(redis_response_time_ms[5m]))

# Replication lag by slave
redis_replication_lag_seconds by (slave_instance)

# Error rate percentage
(sum(rate(redis_errors_total[5m])) / sum(rate(redis_operations_total[5m]))) * 100

# Memory usage percentage
(redis_memory_used_bytes / redis_memory_max_bytes) * 100
```

## Alert Management

### Alert Severity Levels

#### Critical Alerts
- **Service Down**: Master or majority of sentinels unreachable
- **Failover Failed**: Automatic failover did not complete
- **Data Loss Detected**: Inconsistencies between master and slaves
- **Memory Exhaustion**: Memory usage > 95%

#### Warning Alerts  
- **High Latency**: Response times > 1 second
- **Replication Lag**: Slaves > 10 seconds behind master
- **High Error Rate**: > 5% operations failing
- **Resource Pressure**: Memory/CPU > 80%

#### Info Alerts
- **Successful Failover**: Automatic failover completed
- **Topology Change**: New master elected
- **Performance Degradation**: Metrics trending negatively
- **Maintenance Mode**: Planned maintenance activities

### Alert Routing Configuration

```yaml
# Example alertmanager configuration
route:
  group_by: ['alertname', 'cluster', 'service']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 12h
  receiver: 'redis-team'
  routes:
  - match:
      severity: critical
    receiver: 'redis-oncall'
  - match:
      severity: warning  
    receiver: 'redis-team'

receivers:
- name: 'redis-oncall'
  pagerduty_configs:
  - service_key: 'your-pagerduty-key'
    severity: '{{ .GroupLabels.severity }}'
    
- name: 'redis-team'
  slack_configs:
  - api_url: 'https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK'
    channel: '#redis-alerts'
    title: 'Redis Sentinel Alert'
    text: '{{ range .Alerts }}{{ .Annotations.description }}{{ end }}'
```

## Operational Runbooks

### Runbook: High Latency Alert

**Alert**: Redis response time > 1000ms

**Immediate Actions**:
1. Check current load:
   ```bash
   docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD info stats
   ```

2. Identify slow queries:
   ```bash
   docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD slowlog get 10
   ```

3. Check memory usage:
   ```bash
   docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD info memory
   ```

**Resolution Steps**:
- If memory pressure: Clear unnecessary keys or increase memory limit
- If CPU bound: Scale read operations to slaves
- If network bound: Check for network issues or routing problems

### Runbook: Master Failover Event

**Alert**: New master elected by sentinels

**Immediate Actions**:
1. Verify new topology:
   ```bash
   docker exec hodos-sentinel-1 redis-cli -p 26379 sentinel masters
   ```

2. Check application connectivity:
   ```bash
   python3 scripts/test_redis_ha.py --test connectivity
   ```

3. Monitor for cascading issues:
   - Watch application error rates
   - Check session store integrity
   - Verify cache hit rates

**Post-Failover Tasks**:
- Document the failover event and cause
- Update monitoring dashboards
- Schedule post-incident review
- Plan old master recovery

### Runbook: Replication Lag Alert

**Alert**: Slave replication lag > 10 seconds

**Diagnosis Steps**:
1. Check network connectivity:
   ```bash
   docker exec hodos-redis-slave-1 redis-cli -p 6380 --auth $REDIS_PASSWORD ping
   ```

2. Examine replication status:
   ```bash
   docker exec hodos-redis-slave-1 redis-cli -p 6380 --auth $REDIS_PASSWORD info replication
   ```

3. Check master load:
   ```bash
   docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD info stats
   ```

**Resolution Actions**:
- Restart lagging slave if network issues
- Reduce master write load if overloaded  
- Increase replication timeout if network is slow
- Consider manual resync if corruption suspected

## Performance Monitoring

### Baseline Metrics Collection

Run regular performance baselines:

```bash
# Weekly performance baseline
python3 scripts/test_redis_ha.py --test performance \
  --duration 300 --concurrent-clients 20 --ops-per-second 1000

# Save results with timestamp
python3 scripts/test_redis_ha.py --test all --save-results
```

### Trending Analysis

Monitor these trends over time:
- **Response Time Percentiles**: Track P50, P95, P99 over days/weeks
- **Throughput Capacity**: Maximum sustained operations per second
- **Error Rate Trends**: Percentage of failed operations over time
- **Resource Utilization**: Memory, CPU, and I/O patterns

### Capacity Planning

Use collected metrics for capacity planning:

```python
# Example capacity analysis
def analyze_capacity_trends(metrics_history):
    """Analyze capacity trends for planning"""
    
    # Calculate growth rates
    response_time_trend = calculate_trend(metrics_history['latency'])
    throughput_trend = calculate_trend(metrics_history['throughput'])  
    memory_trend = calculate_trend(metrics_history['memory_usage'])
    
    # Project future requirements
    projected_memory = project_usage(memory_trend, days=90)
    projected_load = project_usage(throughput_trend, days=90)
    
    return {
        'memory_projection': projected_memory,
        'load_projection': projected_load,
        'scaling_needed': projected_memory > 0.8 or projected_load > baseline_capacity
    }
```

## Automated Recovery

### Self-Healing Mechanisms

The monitoring system includes automated recovery for common issues:

#### Automatic Restart
- **Trigger**: Service unreachable for > 60 seconds
- **Action**: Restart container and verify recovery
- **Notification**: Alert on restart attempt and outcome

#### Connection Pool Reset
- **Trigger**: High connection error rate
- **Action**: Reset application connection pools
- **Verification**: Test connectivity after reset

#### Memory Pressure Relief
- **Trigger**: Memory usage > 90%
- **Action**: Trigger cleanup of expired keys
- **Monitoring**: Track memory recovery

### Recovery Scripts

Example automated recovery script:

```bash
#!/bin/bash
# redis_auto_recovery.sh

ALERT_TYPE=$1
SERVICE_NAME=$2

case $ALERT_TYPE in
    "high_memory")
        echo "Triggering memory cleanup for $SERVICE_NAME"
        docker exec $SERVICE_NAME redis-cli --auth $REDIS_PASSWORD \
            EVAL "return redis.call('del', unpack(redis.call('keys', 'temp:*')))" 0
        ;;
    
    "high_connections") 
        echo "Resetting connection limits for $SERVICE_NAME"
        docker exec $SERVICE_NAME redis-cli --auth $REDIS_PASSWORD \
            CLIENT KILL TYPE normal
        ;;
        
    "replication_lag")
        echo "Forcing replication resync for $SERVICE_NAME"  
        docker exec $SERVICE_NAME redis-cli --auth $REDIS_PASSWORD \
            PSYNC ? -1
        ;;
esac
```

## Log Management

### Log Rotation and Retention

Configure log rotation for all components:

```yaml
# docker-compose log configuration
logging:
  driver: "json-file"
  options:
    max-size: "50m"
    max-file: "5"
```

### Structured Logging

Ensure all components use structured logging:

```python
# Example structured log format
{
    "timestamp": "2025-01-01T12:00:00Z",
    "level": "WARNING", 
    "component": "redis-sentinel",
    "instance": "redis-sentinel-1",
    "message": "High latency detected",
    "metrics": {
        "latency_ms": 1250,
        "threshold_ms": 1000,
        "service": "redis-master"
    },
    "trace_id": "req-123-abc-def"
}
```

### Log Analysis

Regular log analysis for:
- **Error Pattern Detection**: Recurring issues and their frequency
- **Performance Trends**: Response time degradation patterns  
- **Security Events**: Authentication failures, suspicious access
- **Capacity Issues**: Resource exhaustion warnings

## Security Monitoring

### Security Metrics

Monitor security-related events:
- **Authentication Failures**: Failed login attempts
- **Unauthorized Access**: Access from unexpected sources
- **Configuration Changes**: Modifications to Redis/Sentinel config
- **Privilege Escalation**: Attempts to use restricted commands

### Compliance Reporting

Generate regular compliance reports:

```python
def generate_security_report(start_date, end_date):
    """Generate security compliance report"""
    
    return {
        'period': f"{start_date} to {end_date}",
        'authentication_events': count_auth_events(),
        'access_violations': count_access_violations(), 
        'configuration_changes': count_config_changes(),
        'encryption_status': check_encryption_status(),
        'backup_verification': verify_backup_integrity(),
        'compliance_score': calculate_compliance_score()
    }
```

## Maintenance Windows

### Planned Maintenance

Schedule regular maintenance windows:

**Weekly** (Low traffic periods):
- Log rotation and cleanup
- Performance metric collection
- Health check validation

**Monthly** (Scheduled downtime):
- Full test suite execution
- Configuration backup and verification
- Security patch application

**Quarterly** (Extended maintenance):
- Major version updates
- Hardware/infrastructure reviews
- Disaster recovery testing

### Maintenance Automation

```bash
#!/bin/bash
# maintenance_window.sh

echo "Starting Redis HA maintenance window"

# 1. Pre-maintenance health check
python3 scripts/test_redis_ha.py --test connectivity

# 2. Create configuration backup
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD \
    CONFIG GET "*" > redis-config-backup-$(date +%Y%m%d).conf

# 3. Update and restart services (rolling)
docker-compose -f docker-compose.redis-ha.yml pull
docker-compose -f docker-compose.redis-ha.yml up -d --no-deps redis-slave-1
sleep 60
docker-compose -f docker-compose.redis-ha.yml up -d --no-deps redis-slave-2  
sleep 60

# 4. Perform controlled failover
docker exec hodos-sentinel-1 redis-cli -p 26379 \
    SENTINEL failover hodos-redis-master
sleep 60

# 5. Update old master  
docker-compose -f docker-compose.redis-ha.yml up -d --no-deps redis-master

# 6. Post-maintenance validation
python3 scripts/test_redis_ha.py --test all --save-results

echo "Maintenance window completed"
```

---

**Document Version**: 1.0  
**Last Updated**: January 2025  
**Next Review**: April 2025