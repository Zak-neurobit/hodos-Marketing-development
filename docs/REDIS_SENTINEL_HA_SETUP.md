# Redis Sentinel High Availability Setup Guide

**HODOS Marketing Platform - Production Redis HA Configuration**

## Overview

This document provides comprehensive instructions for setting up, deploying, and managing Redis Sentinel for high availability in the HODOS Marketing platform. The setup includes:

- **1 Master + 2 Slaves** Redis configuration
- **3 Sentinel instances** for automatic failover
- **Production-ready security** and monitoring
- **Zero-downtime failover** capabilities
- **Comprehensive testing suite**

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Redis Sentinel HA Architecture           │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐  │
│  │   Sentinel-1 │    │   Sentinel-2 │    │   Sentinel-3 │  │
│  │  :26379      │    │  :26380      │    │  :26381      │  │
│  └──────────────┘    └──────────────┘    └──────────────┘  │
│         │                    │                    │         │
│         └────────────────────┼────────────────────┘         │
│                              │                              │
│  ┌──────────────────────────────────────────────────────┐   │
│  │                Redis Instances                       │   │
│  │                                                      │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐   │   │
│  │  │   Master    │  │   Slave-1   │  │   Slave-2   │   │   │
│  │  │   :6379     │  │   :6380     │  │   :6381     │   │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘   │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                             │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────┐    │
│  │              Application Layer                      │    │
│  │  ┌─────────────────────────────────────────────┐    │    │
│  │  │          Redis Sentinel Client             │    │    │
│  │  │      (Automatic Master Discovery)          │    │    │
│  │  └─────────────────────────────────────────────┘    │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- Docker and Docker Compose installed
- At least 4GB RAM available for Redis instances
- Network ports 6379-6381 and 26379-26381 available

### 1. Environment Setup

Create the required environment variables in your `.env.production` file:

```bash
# Redis Configuration
REDIS_PASSWORD=your_secure_redis_password_here
REDIS_MASTER_NAME=hodos-redis-master

# Sentinel Configuration  
REDIS_SENTINEL_HOSTS=redis-sentinel-1:26379,redis-sentinel-2:26380,redis-sentinel-3:26381

# Monitoring Configuration
SENTINEL_ALERT_WEBHOOK=https://your-webhook-url.com/alerts
ALERT_EMAIL_RECIPIENTS=admin@yourdomain.com,ops@yourdomain.com
SLACK_WEBHOOK=https://hooks.slack.com/services/your/slack/webhook
```

### 2. Deploy Redis Sentinel HA

```bash
# Create data directories
sudo mkdir -p /opt/hodos-marketing/data/redis-ha/{master,slave-1,slave-2,sentinel-1,sentinel-2,sentinel-3}
sudo mkdir -p /opt/hodos-marketing/logs/redis-ha/monitor

# Set permissions
sudo chown -R $(id -u):$(id -g) /opt/hodos-marketing/

# Deploy the stack
docker-compose -f docker-compose.redis-ha.yml up -d

# Verify deployment
docker-compose -f docker-compose.redis-ha.yml ps
```

### 3. Verify Setup

```bash
# Run connectivity test
python3 scripts/test_redis_ha.py --test connectivity

# Run full test suite
python3 scripts/test_redis_ha.py --test all --save-results
```

## Detailed Configuration

### Redis Master Configuration

File: `docker/redis-sentinel/redis-master.conf`

Key security and performance settings:
- **Authentication**: Password required for all connections
- **Persistence**: Both RDB snapshots and AOF logging enabled
- **Security**: Dangerous commands disabled/renamed
- **Memory**: 1GB limit with LRU eviction policy
- **Replication**: Configured for master role

### Redis Slave Configuration  

Files: `docker/redis-sentinel/redis-slave-{1,2}.conf`

Key differences from master:
- **Replication**: `replicaof redis-master 6379` 
- **Read-only**: Slaves serve read traffic only
- **Separate ports**: 6380 and 6381 respectively
- **Individual data persistence**: Separate RDB/AOF files

### Sentinel Configuration

Files: `docker/redis-sentinel/sentinel-{1,2,3}.conf`

Critical settings:
- **Quorum**: 2 out of 3 sentinels must agree for failover
- **Down timeout**: 10 seconds before considering master down
- **Failover timeout**: 30 seconds maximum failover time
- **Parallel syncs**: 1 slave syncs at a time during failover

## Application Integration

### Using the Redis Sentinel Client

```python
from backend.core.redis_sentinel import get_redis_sentinel

# Get the global sentinel client
redis_client = get_redis_sentinel()

# Basic operations with automatic failover
redis_client.set('key', 'value', ex=3600)
value = redis_client.get('key')

# JSON operations
redis_client.set_json('user:123', {'name': 'John', 'email': 'john@example.com'})
user_data = redis_client.get_json('user:123')

# Hash operations
redis_client.hset('session:abc', {'user_id': '123', 'created': '2025-01-01'})
session_data = redis_client.hgetall('session:abc')

# Caching with fallback function
result = redis_client.cache_get_or_set(
    'expensive_query', 
    lambda: expensive_database_query(), 
    timeout=3600
)
```

### Connection Context Managers

```python
# For write operations (uses master)
with redis_client.get_master_connection() as conn:
    conn.set('counter', 1)
    conn.incr('counter')

# For read operations (prefers slave)
with redis_client.get_slave_connection() as conn:
    value = conn.get('counter')
```

### Health Monitoring Integration

```python
# Get comprehensive health status
health_status = redis_client.get_health_status()
print(f"Master: {health_status['master']}")
print(f"Slaves: {health_status['slaves']}")
print(f"Sentinels: {health_status['sentinels']}")

# Get failover history
failover_events = redis_client.get_failover_history(limit=10)
for event in failover_events:
    print(f"Failover: {event['old_master']} -> {event['new_master']}")
```

## Monitoring and Alerting

### Health Monitor Features

The health monitor (`docker/redis-sentinel/health_monitor.py`) provides:

- **Real-time monitoring** of all Redis and Sentinel instances
- **Automatic alerting** via webhooks, Slack, and email
- **Performance metrics** tracking (latency, throughput, errors)
- **Failover event logging** and analysis
- **Health reports** with comprehensive status

### Monitoring Metrics

| Metric | Description | Alert Threshold |
|--------|-------------|-----------------|
| Latency | Response time for ping commands | > 1000ms |
| Error Count | Consecutive connection failures | ≥ 3 errors |
| Replication Lag | Delay between master and slave | > 30 seconds |
| Memory Usage | Redis memory consumption | > 80% of limit |
| Connected Clients | Number of active connections | Monitor for spikes |

### Alert Configuration

Alerts are sent when:
- **Critical**: Service is down or unreachable
- **Warning**: Performance degraded but functional
- **Info**: Failover events and recoveries

Example webhook payload:
```json
{
  "timestamp": "2025-01-01T12:00:00Z",
  "alert_type": "critical",
  "message": "redis-master is unhealthy with 3 consecutive errors",
  "details": {
    "service": "redis-master",
    "error": "Connection timeout",
    "error_count": 3
  },
  "environment": "production"
}
```

## Operational Procedures

### Planned Maintenance

To perform maintenance on Redis instances:

1. **Check current topology**:
   ```bash
   docker exec hodos-sentinel-1 redis-cli -p 26379 \
     SENTINEL masters
   ```

2. **Ensure slaves are in sync**:
   ```bash
   docker exec hodos-redis-master redis-cli \
     --auth $REDIS_PASSWORD info replication
   ```

3. **Perform manual failover if needed**:
   ```bash
   docker exec hodos-sentinel-1 redis-cli -p 26379 \
     SENTINEL failover hodos-redis-master
   ```

4. **Restart services one by one** with verification between each

### Emergency Failover

If automatic failover fails:

1. **Force failover through any sentinel**:
   ```bash
   docker exec hodos-sentinel-1 redis-cli -p 26379 \
     SENTINEL failover hodos-redis-master
   ```

2. **Monitor failover progress**:
   ```bash
   watch "docker exec hodos-sentinel-1 redis-cli -p 26379 \
     SENTINEL masters"
   ```

3. **Verify new master**:
   ```bash
   docker exec hodos-sentinel-1 redis-cli -p 26379 \
     SENTINEL get-master-addr-by-name hodos-redis-master
   ```

### Backup and Recovery

#### Automated Backups

Redis automatically creates:
- **RDB snapshots** every 15 minutes (if data changed)
- **AOF logs** for point-in-time recovery

#### Manual Backup

```bash
# Create immediate snapshot
docker exec hodos-redis-master redis-cli \
  --auth $REDIS_PASSWORD BGSAVE

# Copy data files
docker cp hodos-redis-master:/data/dump.rdb \
  ./backup/redis-backup-$(date +%Y%m%d-%H%M%S).rdb
```

#### Recovery Procedure

1. **Stop all Redis instances**:
   ```bash
   docker-compose -f docker-compose.redis-ha.yml stop \
     redis-master redis-slave-1 redis-slave-2
   ```

2. **Restore data files**:
   ```bash
   # Restore to master data directory
   sudo cp backup/redis-backup.rdb \
     /opt/hodos-marketing/data/redis-ha/master/dump.rdb
   ```

3. **Start master first, then slaves**:
   ```bash
   docker-compose -f docker-compose.redis-ha.yml up -d redis-master
   sleep 30
   docker-compose -f docker-compose.redis-ha.yml up -d redis-slave-1 redis-slave-2
   ```

## Performance Tuning

### Redis Configuration Optimization

For production workloads, consider adjusting:

```bash
# Memory management
maxmemory 2gb                    # Adjust based on available RAM
maxmemory-policy allkeys-lru     # Eviction strategy

# Persistence tuning  
save 900 1                       # Less frequent snapshots for performance
appendfsync everysec             # Balanced durability vs performance

# Network optimization
tcp-keepalive 60                 # Detect dead connections
timeout 300                      # Client timeout
```

### Monitoring Performance

Use the test suite to benchmark your setup:

```bash
# Performance test with high load
python3 scripts/test_redis_ha.py --test performance

# Continuous monitoring
docker logs -f hodos-sentinel-monitor
```

Expected performance baselines:
- **Latency**: < 1ms for 95th percentile
- **Throughput**: > 10,000 ops/sec per instance  
- **Failover time**: < 10 seconds
- **Memory efficiency**: > 80% useful data

## Troubleshooting

### Common Issues

#### 1. Sentinel Cannot Discover Master

**Symptoms**: Sentinels show "master disconnected"

**Solution**:
```bash
# Check master connectivity
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD ping

# Verify sentinel configuration
docker exec hodos-sentinel-1 redis-cli -p 26379 SENTINEL masters

# Reset sentinel if needed
docker restart hodos-sentinel-1 hodos-sentinel-2 hodos-sentinel-3
```

#### 2. Slave Replication Lag

**Symptoms**: High replication lag reported

**Solutions**:
- Check network connectivity between master and slaves
- Increase `repl-timeout` if network is slow
- Monitor master load and consider read/write splitting

#### 3. Split-brain Scenario

**Symptoms**: Multiple masters detected

**Solution**:
```bash
# Identify true master through sentinel majority
docker exec hodos-sentinel-1 redis-cli -p 26379 \
  SENTINEL get-master-addr-by-name hodos-redis-master

# Force reset problematic instance
docker exec problematic-redis redis-cli --auth $REDIS_PASSWORD \
  SLAVEOF master-ip master-port
```

#### 4. Memory Issues

**Symptoms**: Redis instances using too much memory

**Solutions**:
- Check memory usage: `docker exec redis-master redis-cli --auth $REDIS_PASSWORD info memory`
- Analyze key patterns: `docker exec redis-master redis-cli --auth $REDIS_PASSWORD --bigkeys`
- Adjust `maxmemory` and eviction policy

### Diagnostic Commands

```bash
# Check sentinel status
docker exec hodos-sentinel-1 redis-cli -p 26379 SENTINEL masters
docker exec hodos-sentinel-1 redis-cli -p 26379 SENTINEL slaves hodos-redis-master

# Check replication status
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD info replication
docker exec hodos-redis-slave-1 redis-cli -p 6380 --auth $REDIS_PASSWORD info replication

# Monitor in real-time
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD monitor
```

## Security Considerations

### Network Security

- All Redis instances bound to internal network only
- Sentinel ports not exposed externally
- Inter-service communication encrypted in production

### Authentication and Authorization

- Strong passwords for all Redis instances
- Sentinels require authentication
- Dangerous commands disabled or renamed

### Data Protection

- Encryption at rest through volume encryption
- Network traffic encrypted with TLS (when configured)
- Regular security audits and updates

## Scaling and Migration

### Horizontal Scaling

To add more slaves:

1. Update `docker-compose.redis-ha.yml` with new slave service
2. Configure new slave with `replicaof redis-master 6379`
3. Deploy and verify replication

### Migration Strategies

#### Blue-Green Deployment

1. Deploy new Redis HA cluster alongside existing
2. Sync data using Redis replication
3. Switch application configuration
4. Decomission old cluster

#### Rolling Update

1. Update slaves first, one by one
2. Perform manual failover to updated slave
3. Update old master as new slave

## Testing and Validation

### Automated Testing

Run the comprehensive test suite regularly:

```bash
# Full test suite
python3 scripts/test_redis_ha.py --test all --save-results

# Specific tests
python3 scripts/test_redis_ha.py --test connectivity
python3 scripts/test_redis_ha.py --test failover
python3 scripts/test_redis_ha.py --test performance
```

### Manual Validation

Monthly validation checklist:
- [ ] All instances responding to ping
- [ ] Replication working correctly
- [ ] Sentinel quorum functional
- [ ] Failover test successful
- [ ] Performance within baselines
- [ ] Monitoring alerts working
- [ ] Backup verification
- [ ] Security audit completed

## Support and Maintenance

### Log Locations

- **Redis logs**: Container logs via `docker logs`
- **Sentinel logs**: Container logs via `docker logs`  
- **Health monitor**: `/opt/hodos-marketing/logs/redis-ha/monitor/`
- **Test results**: Local directory where tests are run

### Maintenance Schedule

- **Daily**: Automated health checks and monitoring
- **Weekly**: Performance review and log analysis  
- **Monthly**: Full test suite execution and validation
- **Quarterly**: Security audit and configuration review
- **Yearly**: Major version updates and architecture review

### Getting Help

For issues not covered in this guide:

1. Check the troubleshooting section above
2. Review container logs for error messages
3. Run the diagnostic test suite
4. Consult Redis and Sentinel documentation
5. Contact the platform operations team

---

**Document Version**: 1.0  
**Last Updated**: January 2025  
**Next Review**: July 2025