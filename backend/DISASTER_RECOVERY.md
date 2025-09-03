# HODOS Marketing Disaster Recovery Guide

## Overview

This comprehensive disaster recovery system provides automated backups, health
monitoring, failover capabilities, and recovery procedures to ensure business
continuity with minimal downtime.

**RTO (Recovery Time Objective): 15 minutes**  
**RPO (Recovery Point Objective): 1 hour**

---

## 🚀 Quick Recovery Checklist

### Immediate Response (0-5 minutes)

1. **Assess the situation** - Check monitoring dashboards
2. **Notify stakeholders** - Alert key personnel  
3. **Activate failover** - If systems are responsive
4. **Document incident** - Start incident log

### Recovery Process (5-15 minutes)

1. **Run recovery scripts** - Execute automated procedures
2. **Validate systems** - Ensure all components are healthy
3. **Resume operations** - Bring services back online
4. **Monitor closely** - Watch for additional issues

---

## 📋 System Architecture

### Core Components

#### 1. Automated Backup System (`core/disaster_recovery.py`)

- **Database backups**: Every 4 hours with point-in-time recovery
- **File system snapshots**: Every 6 hours for uploaded media
- **Configuration backups**: Daily with encryption
- **Retention**: 30 days standard, 1 year critical

#### 2. Health Monitoring (`core/health_monitor.py`)

- **Service checks**: Every 30 seconds (database, Redis, filesystem)
- **System metrics**: CPU, memory, disk usage monitoring
- **External API monitoring**: Availability checks every 5 minutes
- **Automatic alerting**: Configurable thresholds and notifications

#### 3. Failover System (`core/failover.py`)

- **Database failover**: Automatic failover to read replicas
- **Redis Sentinel**: High availability configuration
- **Circuit breakers**: Protection for external services
- **Graceful degradation**: Fallback patterns for service failures

#### 4. Recovery Scripts (`scripts/recovery/`)

- **Database restoration** with validation
- **Service recovery** in correct order
- **System validation** after recovery
- **Deployment rollback** capabilities

---

## 🔧 Configuration

### Environment Variables

```bash
# Disaster Recovery Settings
BACKUP_BASE_PATH=/var/backups/hodos
BACKUP_RETENTION_DAYS=30
BACKUP_ENCRYPTION_ENABLED=true

# Health Monitoring
HEALTH_CHECK_INTERVAL=30
ALERT_CPU_THRESHOLD=80
ALERT_MEMORY_THRESHOLD=85
ALERT_DISK_THRESHOLD=90

# Failover Configuration
ENABLE_DB_FAILOVER=true
DB_REPLICA_URLS=postgresql://replica1:5432/hodos,postgresql://replica2:5432/hodos
ENABLE_REDIS_FAILOVER=true
REDIS_SENTINEL_HOSTS=localhost:26379,localhost:26380,localhost:26381
```

### Directory Structure

```text
/var/backups/hodos/          # Backup storage
/var/log/hodos/              # Application logs
/tmp/hodos_backups/          # Temporary backup files
```

---

## 🛠️ Recovery Procedures

### 1. Database Recovery

#### Full Database Restore

```bash
# List available backups
python scripts/recovery/restore_database.py --list

# Restore from specific backup with validation
python scripts/recovery/restore_database.py \
  --backup-id db_20241201_143022_a1b2c3d4 \
  --force

# Restore to different database (testing)
python scripts/recovery/restore_database.py \
  --backup-id db_20241201_143022_a1b2c3d4 \
  --target-db "postgresql://user:pass@localhost/test_restore"
```

#### Point-in-Time Recovery

```bash
# Create backup at specific time (manual process)
# 1. Stop application services
# 2. Restore base backup
# 3. Apply WAL files to target time
# 4. Start services
```

### 2. Service Recovery

#### Recover All Services

```bash
# Check service status
python scripts/recovery/recover_services.py --status-only

# Recover all services in correct order
python scripts/recovery/recover_services.py --force

# Skip specific services
python scripts/recovery/recover_services.py \
  --skip redis monitoring \
  --wait-for-healthy 300
```

#### Individual Service Recovery

```bash
# Database only
systemctl restart postgresql
python -c "from core.database import db_manager; import asyncio; asyncio.run(db_manager.initialize())"

# Redis only
systemctl restart redis-server

# Application services
systemctl restart hodos-api
systemctl restart hodos-workers
```

### 3. System Validation

#### Comprehensive Validation

```bash
# Run full validation suite
python scripts/recovery/validate_recovery.py

# Critical checks only (faster)
python scripts/recovery/validate_recovery.py --critical-only

# Output as JSON for automation
python scripts/recovery/validate_recovery.py --output json
```

#### Manual Validation Checklist

- [ ] Database connectivity working
- [ ] Redis operations functional
- [ ] All API endpoints responding
- [ ] Background jobs processing
- [ ] File uploads/downloads working
- [ ] External integrations active
- [ ] Monitoring systems operational

### 4. Deployment Rollback

#### Quick Rollback

```bash
# List available rollback points
python scripts/recovery/rollback_deployment.py --list

# Rollback to previous version
python scripts/recovery/rollback_deployment.py --force

# Rollback to specific backup
python scripts/recovery/rollback_deployment.py \
  --backup-id db_20241201_143022_a1b2c3d4_pre_restore
```

---

## 📊 API Endpoints

### Health & Status

- **GET** `/health/detailed` - Comprehensive health check with DR status
- **GET** `/recovery/status` - Disaster recovery system status
- **POST** `/recovery/test` - Test DR capabilities (safe mode)

### Backup Management

- **POST** `/recovery/backup?backup_type=database` - Trigger manual backup
- **GET** `/recovery/backup/list` - List available backups
- **DELETE** `/recovery/backup/{backup_id}` - Delete backup (admin only)

### Examples

```bash
# Check system health
curl -H "Authorization: Bearer $ADMIN_TOKEN" \
  https://api.hodos.ai/health/detailed

# Trigger database backup
curl -X POST -H "Authorization: Bearer $ADMIN_TOKEN" \
  "https://api.hodos.ai/recovery/backup?backup_type=database"

# Test disaster recovery
curl -X POST -H "Authorization: Bearer $ADMIN_TOKEN" \
  "https://api.hodos.ai/recovery/test?test_type=full"
```

---

## 🚨 Common Disaster Scenarios

### Scenario 1: Database Corruption

**Symptoms:** Application errors, data inconsistency  
**Response:**

1. Stop application services
2. Assess corruption extent
3. Restore from latest backup
4. Validate data integrity
5. Resume operations

```bash
systemctl stop hodos-api hodos-workers
python scripts/recovery/restore_database.py --backup-id latest
python scripts/recovery/validate_recovery.py --critical-only
systemctl start hodos-api hodos-workers
```

### Scenario 2: Server Hardware Failure

**Symptoms:** Complete system unavailability  
**Response:**

1. Provision new server
2. Install dependencies
3. Restore from backups
4. Update DNS/load balancer
5. Validate functionality

```bash
# On new server
./deploy/setup_server.sh
python scripts/recovery/restore_database.py --backup-id latest
python scripts/recovery/recover_services.py
python scripts/recovery/validate_recovery.py
```

### Scenario 3: Data Center Outage

**Symptoms:** All services unavailable  
**Response:**

1. Activate secondary data center
2. Update DNS to failover location
3. Restore services from backups
4. Validate all integrations
5. Monitor performance

### Scenario 4: Security Breach

**Symptoms:** Unauthorized access detected  
**Response:**

1. Isolate affected systems
2. Change all credentials
3. Restore from clean backup
4. Apply security patches
5. Enhanced monitoring

---

## 📞 Emergency Contacts

### Escalation Chain

1. **On-Call Engineer** - Primary responder
2. **Lead Developer** - Technical decisions
3. **CTO** - Business critical decisions
4. **CEO** - Public communications

### Contact Methods

- **Slack**: #emergency-response
- **Phone**: Emergency hotline
- **Email**: <disaster-recovery@hodos.ai>

### External Vendors

- **AWS Support**: Business tier support
- **Database Vendor**: Priority support contract
- **Monitoring Service**: 24/7 escalation

---

## 🧪 Testing Schedule

### Regular Testing

- **Weekly**: Basic failover tests
- **Monthly**: Full recovery simulation
- **Quarterly**: Complete disaster scenario
- **Annually**: External audit

### Test Types

- **Backup Restoration**: Verify backup integrity
- **Failover Testing**: Database/Redis failover
- **Recovery Scripts**: Automated recovery procedures
- **Communication**: Team response coordination

### Test Documentation

All tests must be documented with:

- Test date and duration
- Components tested
- Issues identified
- Resolution actions
- Lessons learned

---

## 📈 Monitoring & Alerting

### Key Metrics

- **Backup Success Rate**: >99%
- **Recovery Time**: <15 minutes
- **Data Loss**: <1 hour
- **System Availability**: >99.9%

### Alert Thresholds

- **Critical**: System down, data corruption
- **Warning**: Performance degradation
- **Info**: Successful operations

### Monitoring Tools

- **Health Monitor**: Real-time system status
- **Prometheus**: Metrics collection
- **Grafana**: Visualization dashboards
- **PagerDuty**: Alert management

---

## 📝 Incident Response

### Incident Classification

- **P0**: Complete system failure
- **P1**: Major functionality impacted
- **P2**: Minor functionality impacted
- **P3**: Cosmetic issues

### Response Process

1. **Detection** - Automated or manual
2. **Assessment** - Determine severity
3. **Response** - Execute recovery procedures
4. **Resolution** - Restore full functionality
5. **Post-mortem** - Document lessons learned

### Documentation Requirements

- Incident timeline
- Root cause analysis
- Actions taken
- Prevention measures
- System improvements

---

## 🔒 Security Considerations

### Backup Security

- **Encryption**: AES-256 for all backups
- **Access Control**: Role-based permissions
- **Key Management**: Automatic rotation
- **Audit Logging**: All access recorded

### Network Security

- **VPN Access**: Required for recovery operations
- **Firewall Rules**: Restricted access during recovery
- **Certificate Management**: Valid SSL certificates
- **Authentication**: Multi-factor required

---

## 📚 Additional Resources

### Documentation

- [System Architecture](../docs/ARCHITECTURE.md)
- [API Documentation](../docs/API.md)
- [Deployment Guide](../DEPLOYMENT_GUIDE.md)

### Training Materials

- Disaster Recovery Runbook
- Emergency Response Procedures
- Recovery Script Usage Guide
- Monitoring Dashboard Guide

### Legal & Compliance

- Data retention policies
- Regulatory requirements
- Insurance coverage
- SLA commitments

---

## ✅ Recovery Validation Checklist

### Post-Recovery Validation

- [ ] All services responding
- [ ] Database integrity verified
- [ ] User authentication working
- [ ] API endpoints functional
- [ ] Background jobs processing
- [ ] External integrations active
- [ ] Monitoring systems operational
- [ ] Performance within SLA
- [ ] Security controls active
- [ ] Backup systems running

### Sign-off Requirements

- [ ] Technical lead approval
- [ ] Operations team verification
- [ ] Business stakeholder confirmation
- [ ] Customer communication sent
- [ ] Incident documentation complete

---

*Last updated: December 2024*  
*Next review: March 2025*

For questions or updates to this guide, contact the DevOps team or create an
issue in the infrastructure repository.
