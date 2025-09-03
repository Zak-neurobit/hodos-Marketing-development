# Redis Sentinel Troubleshooting Guide

**HODOS Marketing Platform - Redis HA Issue Resolution**

## Quick Reference

| Issue Type | Severity | First Response | Max Resolution Time |
|------------|----------|----------------|-------------------|
| Service Down | Critical | < 5 minutes | 30 minutes |
| Failover Failed | Critical | < 5 minutes | 15 minutes |
| High Latency | Warning | < 15 minutes | 2 hours |
| Replication Lag | Warning | < 30 minutes | 1 hour |
| Memory Issues | Warning | < 30 minutes | 2 hours |

## Diagnostic Tools and Commands

### Essential Commands

```bash
# Quick health check
python3 scripts/test_redis_ha.py --test connectivity

# Check all service status
docker-compose -f docker-compose.redis-ha.yml ps

# View real-time logs
docker logs -f hodos-redis-master
docker logs -f hodos-sentinel-1

# Redis CLI access
docker exec -it hodos-redis-master redis-cli --auth $REDIS_PASSWORD
docker exec -it hodos-sentinel-1 redis-cli -p 26379

# Sentinel information
docker exec hodos-sentinel-1 redis-cli -p 26379 SENTINEL masters
docker exec hodos-sentinel-1 redis-cli -p 26379 SENTINEL slaves hodos-redis-master
```

### Diagnostic Script

Create a comprehensive diagnostic script:

```bash
#!/bin/bash
# redis_diagnostics.sh

echo "=== Redis Sentinel HA Diagnostics ==="
echo "Timestamp: $(date)"
echo

# 1. Container Status
echo "1. CONTAINER STATUS"
echo "==================="
docker-compose -f docker-compose.redis-ha.yml ps
echo

# 2. Sentinel Masters
echo "2. SENTINEL MASTERS VIEW"
echo "========================"
for i in 1 2 3; do
    echo "Sentinel-$i view:"
    docker exec hodos-sentinel-$i redis-cli -p 2637$((8+i)) \
        SENTINEL masters 2>/dev/null || echo "  ERROR: Cannot connect"
    echo
done

# 3. Replication Status  
echo "3. REPLICATION STATUS"
echo "===================="
echo "Master replication info:"
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD \
    INFO replication 2>/dev/null || echo "  ERROR: Cannot connect to master"
echo

# 4. Memory Usage
echo "4. MEMORY USAGE"
echo "==============="
for service in hodos-redis-master hodos-redis-slave-1 hodos-redis-slave-2; do
    echo "$service memory:"
    docker exec $service redis-cli --auth $REDIS_PASSWORD \
        INFO memory | grep used_memory_human 2>/dev/null || echo "  ERROR: Cannot connect"
done
echo

# 5. Recent Errors
echo "5. RECENT ERRORS (last 50 lines)"
echo "================================="
docker logs --tail 50 hodos-sentinel-1 2>&1 | grep -i error || echo "No errors found"
```

## Common Issues and Solutions

### 1. Master Unreachable

**Symptoms:**
- Applications cannot connect to Redis
- Sentinel shows master as down
- Connection timeout errors

**Diagnosis:**
```bash
# Check if master container is running
docker ps | grep hodos-redis-master

# Test direct connection
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD ping

# Check network connectivity
docker exec hodos-sentinel-1 ping redis-master
```

**Solutions:**

#### A. Container Not Running
```bash
# Restart the master container
docker-compose -f docker-compose.redis-ha.yml up -d redis-master

# Wait and verify
sleep 30
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD ping
```

#### B. Network Issues
```bash
# Recreate network
docker network ls | grep redis-ha-network
docker-compose -f docker-compose.redis-ha.yml down
docker-compose -f docker-compose.redis-ha.yml up -d
```

#### C. Configuration Issues
```bash
# Check Redis configuration
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD CONFIG GET "*"

# Restart with clean configuration
docker-compose -f docker-compose.redis-ha.yml restart redis-master
```

### 2. Split-Brain Scenario

**Symptoms:**
- Multiple instances claiming to be master
- Data inconsistencies between instances
- Applications getting different data

**Diagnosis:**
```bash
# Check what each sentinel thinks is the master
for i in 1 2 3; do
    echo "Sentinel-$i believes master is:"
    docker exec hodos-sentinel-$i redis-cli -p 2637$((8+i)) \
        SENTINEL get-master-addr-by-name hodos-redis-master
done

# Check replication status of all instances
for service in redis-master redis-slave-1 redis-slave-2; do
    echo "$service role:"
    docker exec hodos-$service redis-cli --auth $REDIS_PASSWORD INFO replication | grep role
done
```

**Resolution:**
```bash
# 1. Identify the legitimate master (usually the one most sentinels agree on)
REAL_MASTER=$(docker exec hodos-sentinel-1 redis-cli -p 26379 \
    SENTINEL get-master-addr-by-name hodos-redis-master | tr '\n' ':' | sed 's/:$//')

# 2. Force other instances to become slaves
docker exec hodos-redis-slave-1 redis-cli -p 6380 --auth $REDIS_PASSWORD \
    REPLICAOF ${REAL_MASTER%:*} ${REAL_MASTER#*:}

docker exec hodos-redis-slave-2 redis-cli -p 6381 --auth $REDIS_PASSWORD \
    REPLICAOF ${REAL_MASTER%:*} ${REAL_MASTER#*:}

# 3. Reset sentinel configurations
for i in 1 2 3; do
    docker exec hodos-sentinel-$i redis-cli -p 2637$((8+i)) \
        SENTINEL reset hodos-redis-master
done

# 4. Verify resolution
sleep 60
python3 scripts/test_redis_ha.py --test consistency
```

### 3. Sentinel Quorum Lost

**Symptoms:**
- Automatic failover not working
- "No quorum" errors in sentinel logs
- Manual failover commands fail

**Diagnosis:**
```bash
# Check how many sentinels are running
docker ps | grep sentinel | wc -l

# Check sentinel connectivity
for i in 1 2 3; do
    echo "Testing sentinel-$i:"
    docker exec hodos-sentinel-$i redis-cli -p 2637$((8+i)) ping 2>/dev/null || echo "  FAILED"
done

# Check quorum configuration
docker exec hodos-sentinel-1 redis-cli -p 26379 \
    SENTINEL masters | grep -A 20 hodos-redis-master | grep quorum
```

**Resolution:**
```bash
# 1. Restart all sentinels
docker-compose -f docker-compose.redis-ha.yml restart \
    redis-sentinel-1 redis-sentinel-2 redis-sentinel-3

# 2. Wait for sentinels to discover each other
sleep 60

# 3. Verify quorum restored
docker exec hodos-sentinel-1 redis-cli -p 26379 \
    SENTINEL ckquorum hodos-redis-master

# 4. Test manual failover capability
docker exec hodos-sentinel-1 redis-cli -p 26379 \
    SENTINEL failover hodos-redis-master
```

### 4. High Replication Lag

**Symptoms:**
- Slaves significantly behind master
- Read operations returning stale data
- Replication lag alerts firing

**Diagnosis:**
```bash
# Check current replication lag
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD \
    INFO replication | grep lag

# Check network latency between master and slaves
docker exec hodos-redis-master ping redis-slave-1
docker exec hodos-redis-master ping redis-slave-2

# Check master load
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD \
    INFO stats | grep instantaneous_ops_per_sec
```

**Solutions:**

#### A. Network Issues
```bash
# Test and fix network connectivity
docker network inspect redis-ha-network

# Restart affected slaves
docker-compose -f docker-compose.redis-ha.yml restart redis-slave-1 redis-slave-2
```

#### B. Master Overload
```bash
# Check slow queries
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD \
    SLOWLOG get 10

# Reduce replication backlog if needed
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD \
    CONFIG SET repl-backlog-size 32mb
```

#### C. Forced Resync
```bash
# Force full resynchronization
docker exec hodos-redis-slave-1 redis-cli -p 6380 --auth $REDIS_PASSWORD \
    DEBUG restart

# Monitor resync progress
watch "docker exec hodos-redis-slave-1 redis-cli -p 6380 --auth $REDIS_PASSWORD \
    INFO replication | grep master_sync_in_progress"
```

### 5. Memory Exhaustion

**Symptoms:**
- Out of memory errors
- Redis refusing new connections
- Performance degradation

**Diagnosis:**
```bash
# Check memory usage
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD \
    INFO memory

# Check memory policy
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD \
    CONFIG GET maxmemory*

# Find memory-consuming keys
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD \
    --bigkeys
```

**Solutions:**

#### A. Increase Memory Limit
```bash
# Temporarily increase memory limit
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD \
    CONFIG SET maxmemory 2gb

# Make permanent by updating docker-compose configuration
# Then restart container
```

#### B. Enable Key Eviction
```bash
# Set eviction policy
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD \
    CONFIG SET maxmemory-policy allkeys-lru

# Check eviction statistics
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD \
    INFO stats | grep evicted_keys
```

#### C. Manual Cleanup
```bash
# Remove expired keys
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD \
    EVAL "return redis.call('del', unpack(redis.call('keys', 'temp:*')))" 0

# Clear specific databases if safe
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD \
    SELECT 1 && FLUSHDB
```

### 6. Failover Not Completing

**Symptoms:**
- Failover initiated but not completing
- Sentinel logs show failover timeout
- New master not being elected

**Diagnosis:**
```bash
# Check failover state
docker exec hodos-sentinel-1 redis-cli -p 26379 \
    SENTINEL masters | grep -A 50 hodos-redis-master

# Check if slaves are suitable for promotion
docker exec hodos-redis-slave-1 redis-cli -p 6380 --auth $REDIS_PASSWORD \
    INFO replication | grep slave_priority

# Check for configuration issues
docker exec hodos-sentinel-1 redis-cli -p 26379 \
    SENTINEL get-master-addr-by-name hodos-redis-master
```

**Resolution:**
```bash
# 1. Cancel ongoing failover
docker exec hodos-sentinel-1 redis-cli -p 26379 \
    SENTINEL failover-abort hodos-redis-master

# 2. Verify slave eligibility
for slave in redis-slave-1 redis-slave-2; do
    docker exec hodos-$slave redis-cli --auth $REDIS_PASSWORD ping
done

# 3. Manual failover with specific target
docker exec hodos-sentinel-1 redis-cli -p 26379 \
    SENTINEL failover hodos-redis-master

# 4. Monitor progress
while true; do
    docker exec hodos-sentinel-1 redis-cli -p 26379 \
        SENTINEL masters | grep -A 5 "flags" | head -1
    sleep 5
done
```

## Performance Issues

### 7. High Latency

**Symptoms:**
- Response times > 100ms
- Application timeouts
- User complaints about slowness

**Diagnosis:**
```bash
# Check current latency
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD \
    --latency -i 1

# Analyze slow queries
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD \
    SLOWLOG get 20

# Check system resources
docker stats hodos-redis-master --no-stream
```

**Solutions:**

#### A. Query Optimization
```bash
# Identify problematic queries
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD \
    MONITOR | head -100

# Configure slow log threshold
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD \
    CONFIG SET slowlog-log-slower-than 1000
```

#### B. Resource Scaling  
```bash
# Increase CPU limits in docker-compose.yml
# resources:
#   limits:
#     cpus: '2.0'
#     memory: 4G

# Apply changes
docker-compose -f docker-compose.redis-ha.yml up -d --no-deps redis-master
```

#### C. Read Load Distribution
```bash
# Verify slaves are handling reads
docker exec hodos-redis-slave-1 redis-cli -p 6380 --auth $REDIS_PASSWORD \
    INFO stats | grep total_commands_processed

# Update application to use read slaves
# (This requires application code changes)
```

## Data Corruption Issues

### 8. Data Inconsistency Between Master and Slaves

**Symptoms:**
- Different data returned from master vs slaves
- Consistency test failures
- Application data discrepancies

**Diagnosis:**
```bash
# Run consistency check
python3 scripts/test_redis_ha.py --test consistency

# Compare key counts
for instance in redis-master redis-slave-1 redis-slave-2; do
    echo "$instance key count:"
    docker exec hodos-$instance redis-cli --auth $REDIS_PASSWORD DBSIZE
done

# Check replication integrity
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD \
    DEBUG digest-value some-key

docker exec hodos-redis-slave-1 redis-cli -p 6380 --auth $REDIS_PASSWORD \
    DEBUG digest-value some-key
```

**Resolution:**
```bash
# 1. Stop write traffic to prevent further inconsistency
# (Application-level change required)

# 2. Force full resynchronization of affected slaves
docker exec hodos-redis-slave-1 redis-cli -p 6380 --auth $REDIS_PASSWORD \
    DEBUG restart

# 3. Monitor resync progress
watch "docker exec hodos-redis-slave-1 redis-cli -p 6380 --auth $REDIS_PASSWORD \
    INFO replication"

# 4. Validate consistency after resync
python3 scripts/test_redis_ha.py --test consistency

# 5. Resume normal operations
```

## Emergency Procedures

### Complete Cluster Recovery

When the entire cluster is down:

```bash
# 1. Stop all services
docker-compose -f docker-compose.redis-ha.yml down

# 2. Check data integrity
ls -la /opt/hodos-marketing/data/redis-ha/*/

# 3. Start master first
docker-compose -f docker-compose.redis-ha.yml up -d redis-master
sleep 30

# 4. Verify master is healthy
docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD ping

# 5. Start slaves
docker-compose -f docker-compose.redis-ha.yml up -d redis-slave-1 redis-slave-2
sleep 60

# 6. Start sentinels
docker-compose -f docker-compose.redis-ha.yml up -d \
    redis-sentinel-1 redis-sentinel-2 redis-sentinel-3

# 7. Wait for topology stabilization
sleep 120

# 8. Validate cluster health
python3 scripts/test_redis_ha.py --test all
```

### Data Recovery from Backup

When data corruption requires restoration:

```bash
# 1. Stop all Redis instances
docker-compose -f docker-compose.redis-ha.yml stop \
    redis-master redis-slave-1 redis-slave-2

# 2. Backup current data
sudo cp -r /opt/hodos-marketing/data/redis-ha/master \
    /opt/hodos-marketing/backup/corrupted-$(date +%Y%m%d-%H%M%S)

# 3. Restore from backup
sudo cp /opt/hodos-marketing/backup/redis-backup-latest.rdb \
    /opt/hodos-marketing/data/redis-ha/master/dump.rdb

# 4. Remove slave data to force resync
sudo rm -f /opt/hodos-marketing/data/redis-ha/slave-*/dump.rdb
sudo rm -f /opt/hodos-marketing/data/redis-ha/slave-*/appendonly.aof

# 5. Start services in order
docker-compose -f docker-compose.redis-ha.yml up -d redis-master
sleep 60
docker-compose -f docker-compose.redis-ha.yml up -d redis-slave-1 redis-slave-2
sleep 120

# 6. Verify data integrity
python3 scripts/test_redis_ha.py --test consistency
```

## Monitoring and Prevention

### Proactive Monitoring Setup

```bash
# Set up continuous monitoring
crontab -e

# Add these entries:
# */5 * * * * /usr/local/bin/redis_health_check.sh
# 0 */6 * * * python3 /path/to/scripts/test_redis_ha.py --test connectivity
# 0 2 * * * /usr/local/bin/redis_backup.sh
```

### Preventive Measures

1. **Regular Testing**:
   ```bash
   # Weekly full test suite
   python3 scripts/test_redis_ha.py --test all --save-results
   ```

2. **Configuration Validation**:
   ```bash
   # Validate configurations before applying
   redis-server --test-memory 1024
   ```

3. **Capacity Monitoring**:
   ```bash
   # Monitor growth trends
   docker exec hodos-redis-master redis-cli --auth $REDIS_PASSWORD \
       INFO memory | grep used_memory_human
   ```

## Getting Help

### Escalation Path

1. **Level 1**: Check this troubleshooting guide
2. **Level 2**: Run full diagnostic suite
3. **Level 3**: Contact Redis specialists
4. **Level 4**: Engage Redis enterprise support

### Information to Collect

When escalating issues, gather:

```bash
# System information
uname -a
docker --version
docker-compose --version

# Redis cluster state  
./redis_diagnostics.sh > redis_diagnostics_$(date +%Y%m%d_%H%M%S).txt

# Recent logs
docker logs --since 24h hodos-redis-master > redis-master.log
docker logs --since 24h hodos-sentinel-1 > sentinel-1.log

# Test results
python3 scripts/test_redis_ha.py --test all --save-results

# Configuration files
tar czf redis_configs_$(date +%Y%m%d_%H%M%S).tar.gz \
    docker/redis-sentinel/*.conf docker-compose.redis-ha.yml
```

### Emergency Contacts

- **Primary**: Platform Operations Team
- **Secondary**: Database Administration Team  
- **Escalation**: Redis Enterprise Support
- **Business**: Service Owner/Product Manager

---

**Document Version**: 1.0  
**Last Updated**: January 2025  
**Emergency Hotline**: Available in incident management system