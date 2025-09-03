# HODOS Operations Guide

## Overview

This guide covers day-to-day operations, monitoring, maintenance, and
troubleshooting for the HODOS Marketing platform. It's designed for operations
teams, site reliability engineers, and system administrators managing
production deployments.

**Key Topics:**

- System monitoring and alerting
- Database maintenance and optimization
- Performance tuning and scaling
- Security monitoring and incident response
- Backup and disaster recovery procedures
- System health checks and diagnostics

## System Monitoring

### Infrastructure Monitoring

**Core Metrics to Monitor:**

```yaml
# Prometheus metrics configuration
metrics:
  system:
    - cpu_usage_percent
    - memory_usage_percent  
    - disk_usage_percent
    - network_io_bytes
  application:
    - api_request_duration_seconds
    - api_requests_total
    - active_websocket_connections
    - agent_task_queue_depth
  database:
    - postgres_connections_active
    - postgres_query_duration_seconds
    - postgres_locks_count
  cache:
    - redis_memory_usage_bytes
    - redis_commands_processed_total
    - redis_keyspace_hits_total
```

**Alert Thresholds:**

| Metric | Warning | Critical | Action |
|--------|---------|----------|--------|
| CPU Usage | >70% | >90% | Scale horizontally |
| Memory Usage | >80% | >95% | Restart services |
| Disk Usage | >85% | >95% | Clean logs/expand storage |
| API Response Time | >500ms | >2s | Check database performance |
| Error Rate | >5% | >10% | Check logs, rollback if needed |

### Application Health Checks

**Health Check Endpoints:**

```bash
# Primary health check
curl https://api.hodos.ai/health
# Expected: {"status": "healthy", "timestamp": "2025-01-03T10:00:00Z"}

# Detailed health check with dependencies
curl https://api.hodos.ai/health/detailed
# Returns status of database, Redis, AI services, etc.

# Agent system health
curl https://api.hodos.ai/api/v1/agents/health
# Returns status of all AI agents and task queues
```

**Automated Health Monitoring:**

```bash
#!/bin/bash
# health_check.sh - Run every 1 minute

ENDPOINTS=(
  "https://api.hodos.ai/health"
  "https://app.hodos.ai/api/health" 
  "https://agents.hodos.ai/health"
)

for endpoint in "${ENDPOINTS[@]}"; do
  if ! curl -f -s "$endpoint" > /dev/null; then
    echo "ALERT: $endpoint is down" | mail -s "HODOS Health Check Failed" ops@hodos.ai
  fi
done
```

### Grafana Dashboards

**Key Dashboards:**

1. **System Overview Dashboard**
   - Infrastructure metrics (CPU, memory, disk)
   - Application performance metrics
   - Error rates and response times
   - Active user counts and sessions

2. **AI Agent Performance Dashboard**
   - Agent task completion rates
   - Queue depths and processing times
   - Agent error rates and failure modes
   - Platform API integration status

3. **Database Performance Dashboard**
   - Query performance and slow queries
   - Connection pool utilization
   - Lock contention and deadlocks
   - Replication lag (if using read replicas)

4. **Legal Compliance Dashboard**
   - Compliance check success rates
   - Content validation metrics
   - Audit trail completeness
   - Regulatory alert status

## Database Operations

### Daily Maintenance Tasks

**Automated Maintenance Script:**

```sql
-- maintenance.sql - Run daily at 2 AM
BEGIN;

-- Update table statistics
ANALYZE;

-- Vacuum tables to reclaim space
VACUUM (ANALYZE, VERBOSE);

-- Clean up old sessions (older than 7 days)
DELETE FROM user_sessions 
WHERE created_at < NOW() - INTERVAL '7 days';

-- Archive old audit logs (older than 90 days)
INSERT INTO audit_logs_archive 
SELECT * FROM audit_logs 
WHERE created_at < NOW() - INTERVAL '90 days';

DELETE FROM audit_logs 
WHERE created_at < NOW() - INTERVAL '90 days';

-- Clean up temporary files and cache
DELETE FROM temp_files 
WHERE created_at < NOW() - INTERVAL '1 day';

COMMIT;
```

**Performance Monitoring Queries:**

```sql
-- Check for slow queries
SELECT query, mean_time, calls, total_time
FROM pg_stat_statements
WHERE mean_time > 1000  -- Queries taking > 1 second
ORDER BY mean_time DESC
LIMIT 10;

-- Monitor connection usage
SELECT 
    count(*) as total_connections,
    count(*) FILTER (WHERE state = 'active') as active_connections,
    count(*) FILTER (WHERE state = 'idle') as idle_connections
FROM pg_stat_activity;

-- Check for lock contention
SELECT 
    locktype,
    database,
    relation::regclass,
    page,
    tuple,
    virtualxid,
    transactionid,
    mode,
    granted
FROM pg_locks
WHERE NOT granted;
```

### Database Backup Procedures

**Automated Backup Script:**

```bash
#!/bin/bash
# backup_database.sh - Run daily at 1 AM

BACKUP_DIR="/var/backups/hodos"
DATE=$(date +%Y%m%d_%H%M%S)
DB_NAME="hodos_production"

# Create backup directory
mkdir -p "$BACKUP_DIR"

# Full database backup
pg_dump \
    --host=$DB_HOST \
    --username=$DB_USER \
    --format=custom \
    --compress=9 \
    --verbose \
    "$DB_NAME" > "$BACKUP_DIR/hodos_full_$DATE.dump"

# Verify backup
if pg_restore --list "$BACKUP_DIR/hodos_full_$DATE.dump" > /dev/null 2>&1; then
    echo "Backup successful: hodos_full_$DATE.dump"
    
    # Upload to S3
    aws s3 cp "$BACKUP_DIR/hodos_full_$DATE.dump" \
        s3://hodos-backups/database/
    
    # Clean up old local backups (keep 7 days)
    find "$BACKUP_DIR" -name "hodos_full_*.dump" -mtime +7 -delete
else
    echo "Backup verification failed" | mail -s "HODOS Backup Failed" ops@hodos.ai
fi
```

**Point-in-Time Recovery Setup:**

```bash
# Enable WAL archiving in postgresql.conf
archive_mode = on
archive_command = 'aws s3 cp %p s3://hodos-wal-archive/%f'
wal_level = replica
max_wal_senders = 3
checkpoint_completion_target = 0.9
```

## Performance Optimization

### API Performance Tuning

**Connection Pool Optimization:**

```python
# Database connection pool settings
DATABASE_SETTINGS = {
    "pool_size": 50,  # Base connections
    "max_overflow": 100,  # Additional connections when needed
    "pool_timeout": 20,  # Timeout for getting connection
    "pool_recycle": 1800,  # Recycle connections every 30 minutes
    "pool_pre_ping": True,  # Validate connections before use
}
```

**Caching Strategy:**

```python
# Redis caching configuration
CACHE_SETTINGS = {
    "default_ttl": 300,  # 5 minutes
    "long_ttl": 3600,    # 1 hour
    "short_ttl": 60,     # 1 minute
}

# Cache expensive operations
@cache(expire=CACHE_SETTINGS["long_ttl"])
async def get_campaign_analytics(campaign_id: str):
    # Expensive analytics calculation
    return analytics_data

# Cache frequently accessed data
@cache(expire=CACHE_SETTINGS["default_ttl"])
async def get_user_permissions(user_id: str):
    # User permission lookup
    return permissions
```

### Agent Performance Optimization

**Agent Queue Management:**

```python
# Agent task queue configuration
AGENT_SETTINGS = {
    "max_concurrent_tasks": 10,  # Per agent instance
    "task_timeout": 300,         # 5 minutes
    "retry_attempts": 3,
    "retry_backoff": 2,          # Exponential backoff
    "priority_levels": 5,
    "batch_size": 50,            # Process tasks in batches
}

# Monitor agent performance
async def monitor_agent_performance():
    for agent_id in active_agents:
        metrics = await get_agent_metrics(agent_id)
        
        if metrics.queue_depth > 100:
            await scale_agent_instances(agent_id, scale_factor=2)
        
        if metrics.error_rate > 0.1:  # 10% error rate
            await alert_operations_team(agent_id, metrics)
```

## Security Operations

### Security Monitoring

**Security Event Monitoring:**

```python
# Security events to monitor
SECURITY_EVENTS = {
    "failed_login_attempts": {
        "threshold": 5,  # per IP per 5 minutes
        "action": "block_ip_temporarily"
    },
    "suspicious_api_usage": {
        "threshold": 1000,  # requests per minute
        "action": "rate_limit_user"
    },
    "privilege_escalation_attempts": {
        "threshold": 1,
        "action": "alert_security_team"
    },
    "data_export_anomalies": {
        "threshold": "unusual_volume",
        "action": "require_additional_auth"
    }
}
```

**Automated Security Scanning:**

```bash
#!/bin/bash
# security_scan.sh - Run daily

# Scan for vulnerabilities
nmap -sS -sV localhost

# Check for exposed secrets
truffleHog --regex --entropy=True .

# Scan Docker images for vulnerabilities
trivy image hodos/marketing-api:latest

# Check SSL certificate expiration
openssl x509 -in /etc/ssl/certs/hodos.crt -text -noout | grep "Not After"

# Log security scan results
echo "Security scan completed at $(date)" >> /var/log/hodos/security.log
```

### Incident Response Procedures

**Security Incident Response Playbook:**

1. **Detection and Analysis**
   - Identify the incident type and scope
   - Collect relevant logs and evidence
   - Assess the potential impact

2. **Containment**
   - Isolate affected systems
   - Revoke compromised credentials
   - Apply temporary security measures

3. **Eradication**
   - Remove malware or unauthorized access
   - Patch vulnerabilities
   - Update security configurations

4. **Recovery**
   - Restore systems from clean backups
   - Monitor for recurring issues
   - Implement additional security measures

5. **Post-Incident Activities**
   - Document lessons learned
   - Update security procedures
   - Conduct team training

## Scaling Procedures

### Horizontal Scaling

**API Server Scaling:**

```yaml
# Kubernetes HPA configuration
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: hodos-api-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: hodos-api
  minReplicas: 3
  maxReplicas: 20
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

**Database Scaling:**

```bash
# Read replica setup for scaling
# Primary database
postgresql://user:pass@primary.hodos.ai:5432/hodos

# Read replicas (for analytics and reporting)
postgresql://user:pass@replica1.hodos.ai:5432/hodos
postgresql://user:pass@replica2.hodos.ai:5432/hodos

# Connection routing
READ_DB_URLS = [
    "postgresql://user:pass@replica1.hodos.ai:5432/hodos",
    "postgresql://user:pass@replica2.hodos.ai:5432/hodos",
]
WRITE_DB_URL = "postgresql://user:pass@primary.hodos.ai:5432/hodos"
```

### Vertical Scaling

**Resource Allocation Guidelines:**

| Service | CPU (cores) | Memory (GB) | Storage (GB) | Notes |
|---------|-------------|-------------|--------------|-------|
| API Server | 2-4 | 4-8 | 20 | Scale based on request volume |
| AI Agents | 4-8 | 8-16 | 50 | CPU-intensive for AI processing |
| Database | 4-8 | 16-32 | 500+ | Memory for caching, SSD for performance |
| Redis Cache | 2 | 8-16 | 100 | Memory-intensive |
| Frontend | 1-2 | 2-4 | 10 | Minimal resources needed |

## Disaster Recovery

### Backup Strategy

**Multi-Tier Backup Approach:**

1. **Real-Time Replication**
   - Database streaming replication to secondary region
   - Redis persistence with AOF (Append Only File)
   - File system replication for user uploads

2. **Daily Backups**
   - Full database dump
   - Application configuration backup
   - User data and uploaded files backup

3. **Weekly Backups**
   - Complete system image backup
   - Long-term retention backup to cold storage
   - Security audit logs archive

**Recovery Time Objectives (RTO):**

- **Critical Services:** 15 minutes
- **Full Platform:** 1 hour
- **Complete Data Restoration:** 4 hours

**Recovery Point Objectives (RPO):**

- **Transactional Data:** 5 minutes
- **User Generated Content:** 30 minutes
- **Analytics Data:** 1 hour

### Disaster Recovery Testing

**Monthly DR Test Procedure:**

```bash
#!/bin/bash
# dr_test.sh - Run monthly DR test

echo "Starting disaster recovery test..."

# 1. Create isolated test environment
kubectl create namespace dr-test

# 2. Restore from backup
pg_restore --clean --create backup_file.dump

# 3. Deploy application to test namespace
helm install hodos-dr ./helm-charts/hodos --namespace dr-test

# 4. Run smoke tests
python tests/smoke_tests.py --environment dr-test

# 5. Cleanup test environment
kubectl delete namespace dr-test

echo "Disaster recovery test completed"
```

## Troubleshooting Guide

### Common Issues and Solutions

**High CPU Usage:**

```bash
# Identify CPU-intensive processes
top -p $(pgrep -d',' -f hodos)

# Check for runaway AI agent tasks
curl https://api.hodos.ai/api/v1/agents/status | \
  jq '.agents[] | select(.cpu_usage > 80)'

# Solution: Scale horizontally or restart agent services
kubectl scale deployment hodos-agents --replicas=5
```

**Database Connection Issues:**

```sql
-- Check current connections
SELECT count(*), state FROM pg_stat_activity GROUP BY state;

-- Kill long-running queries
SELECT pg_terminate_backend(pid) 
FROM pg_stat_activity 
WHERE state = 'active' AND query_start < NOW() - INTERVAL '30 minutes';

-- Check for lock contention
SELECT * FROM pg_locks WHERE NOT granted;
```

**Memory Leaks:**

```bash
# Monitor memory usage
while true; do
    ps -p $(pgrep -f hodos-api) -o pid,ppid,%mem,rss,vsz,comm
    sleep 60
done

# Check for memory leaks in Python application
python -m tracemalloc
```

**API Performance Issues:**

```bash
# Check API response times
curl -w "@curl-format.txt" -o /dev/null -s https://api.hodos.ai/health

# Monitor database queries
tail -f /var/log/postgresql/postgresql.log | grep "duration:"

# Check Redis performance
redis-cli --latency-history -i 1
```

### Log Analysis

**Centralized Logging Setup:**

```yaml
# Fluentd configuration for log aggregation
apiVersion: v1
kind: ConfigMap
metadata:
  name: fluentd-config
data:
  fluent.conf: |
    <source>
      @type tail
      path /var/log/hodos/*.log
      pos_file /var/log/fluentd-hodos.log.pos
      tag hodos.*
      format json
    </source>
    
    <match hodos.*>
      @type elasticsearch
      host elasticsearch.logging.svc.cluster.local
      port 9200
      index_name hodos
    </match>
```

**Log Analysis Queries:**

```bash
# Find error patterns
grep -E "(ERROR|CRITICAL)" /var/log/hodos/app.log | tail -100

# Analyze API response times
awk '$7 > 1000 {print $0}' /var/log/nginx/access.log

# Monitor agent performance
jq '.level == "ERROR" and .agent_id != null' /var/log/hodos/agents.log
```

## Maintenance Windows

### Scheduled Maintenance Procedures

**Monthly Maintenance Checklist:**

1. **System Updates**
   - [ ] Update operating system packages
   - [ ] Update Docker images to latest versions
   - [ ] Update Kubernetes cluster components
   - [ ] Review and apply security patches

2. **Database Maintenance**
   - [ ] Run VACUUM FULL on large tables
   - [ ] Update table statistics with ANALYZE
   - [ ] Check for and resolve index bloat
   - [ ] Review and optimize slow queries

3. **Security Updates**
   - [ ] Rotate API keys and certificates
   - [ ] Review and update access permissions
   - [ ] Run security vulnerability scans
   - [ ] Update firewall rules if needed

4. **Performance Review**
   - [ ] Analyze application performance metrics
   - [ ] Review and adjust scaling policies
   - [ ] Clean up old logs and temporary files
   - [ ] Test disaster recovery procedures

**Maintenance Window Communication:**

```bash
# Notification script for maintenance windows
#!/bin/bash
MAINTENANCE_START="2025-01-15 02:00:00 UTC"
MAINTENANCE_END="2025-01-15 04:00:00 UTC"

# Send notification to users
curl -X POST https://api.hodos.ai/api/v1/system/maintenance \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Scheduled maintenance window",
    "start_time": "'$MAINTENANCE_START'",
    "end_time": "'$MAINTENANCE_END'",
    "affected_services": ["API", "Dashboard", "AI Agents"]
  }'
```

## Support and Escalation

### On-Call Procedures

**Escalation Matrix:**

| Severity | Response Time | Escalation Path |
|----------|---------------|-----------------|
| P1 (Critical) | 15 minutes | On-call engineer → Engineering manager → CTO |
| P2 (High) | 1 hour | On-call engineer → Team lead |
| P3 (Medium) | 4 hours | Assigned engineer |
| P4 (Low) | Next business day | Ticket queue |

**Alert Fatigue Prevention:**

```yaml
# Alert configuration with proper thresholds
alerts:
  - name: APIResponseTimeHigh
    condition: avg(api_response_time) > 1000
    for: 5m  # Only alert if condition persists for 5 minutes
    
  - name: DatabaseConnectionsHigh  
    condition: db_connections > 80% of max_connections
    for: 2m
    
  - name: DiskSpaceLow
    condition: disk_usage > 90%
    for: 10m  # Longer duration for disk space alerts
```

### Knowledge Base

**Runbook Topics:**

- Service startup and shutdown procedures
- Database failover and recovery procedures
- SSL certificate renewal process
- User account and permission management
- Performance tuning and optimization
- Security incident response procedures

### Contact Information

**Operations Team:**

- **Primary On-Call:** +1-555-OPS-TEAM
- **Secondary On-Call:** +1-555-OPS-BACKUP
- **Escalation Manager:** +1-555-MANAGER
- **Emergency Contact:** +1-555-EMERGENCY

**Support Channels:**

- **Operations Slack:** #ops-alerts
- **Incident Response:** <ops@hodos.ai>
- **Security Issues:** <security@hodos.ai>
- **Platform Status:** <https://status.hodos.ai>

This operations guide should be reviewed and updated monthly to ensure all
procedures remain current and effective.
