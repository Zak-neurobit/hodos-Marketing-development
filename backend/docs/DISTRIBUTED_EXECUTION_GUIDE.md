# Distributed Execution System Guide

## Overview

The HODOS Marketing distributed execution system provides global-scale orchestration for AI agents with multi-region support, automatic failover, and edge computing capabilities.

## Architecture

### Core Components

1. **DistributedExecutionSystem**: Main orchestrator
2. **LoadBalancer**: Intelligent node selection and health monitoring
3. **CircuitBreaker**: Fault tolerance and service protection
4. **EdgeNode**: Low-latency edge computing
5. **DataLocalityManager**: Data-aware task scheduling
6. **AgentMigrationManager**: Cross-region agent migration

### Supported Regions

- **US East** (us-east-1): Primary US region
- **US West** (us-west-2): Secondary US region
- **EU West** (eu-west-1): Primary European region
- **EU Central** (eu-central-1): Secondary European region
- **APAC Northeast** (ap-northeast-1): Asia Pacific (Tokyo)
- **APAC Southeast** (ap-southeast-1): Asia Pacific (Singapore)

### Cloud Provider Support

- **AWS**: EC2 instances, CloudWatch metrics
- **GCP**: Compute Engine, Cloud Monitoring
- **Azure**: Virtual Machines, Azure Monitor

## Quick Start

### Basic Usage

```python
from backend.core.distributed_execution import (
    submit_distributed_task,
    get_task_result,
    TaskPriority,
    RegionCode
)

# Submit a task
task_id = await submit_distributed_task(
    agent_type="content_generator",
    payload={
        "prompt": "Generate marketing copy for new product",
        "target_audience": "young professionals"
    },
    priority=TaskPriority.HIGH,
    region_preference=RegionCode.US_EAST
)

# Monitor execution
while True:
    status = await get_task_result(task_id)
    if status["status"] in ["completed", "failed"]:
        break
    await asyncio.sleep(1)

print(f"Task result: {status['result']}")
```

### Edge Computing

```python
# Submit task with edge optimization
task_id = await submit_distributed_task(
    agent_type="analytics_agent",
    payload={
        "query": "user engagement metrics",
        "required_capabilities": ["analytics"],
        "cache_enabled": True
    },
    priority=TaskPriority.MEDIUM
)
```

### Data Locality Optimization

```python
# Submit task with data locality requirements
task_id = await submit_distributed_task(
    agent_type="ml_predictor",
    payload={
        "model_type": "conversion_prediction",
        "data_sources": ["user_behavior", "campaign_data"]
    },
    data_locality_requirements=["user_data", "ml_models"]
)
```

## Configuration

### Environment Variables

```bash
# Cloud Provider (choose one)
AWS_ACCESS_KEY_ID=your_aws_key
AWS_SECRET_ACCESS_KEY=your_aws_secret
AWS_REGION=us-east-1

# Or GCP
GOOGLE_APPLICATION_CREDENTIALS=path/to/credentials.json
GCP_PROJECT_ID=your_project_id

# Or Azure
AZURE_SUBSCRIPTION_ID=your_subscription_id
AZURE_TENANT_ID=your_tenant_id
AZURE_CLIENT_ID=your_client_id
AZURE_CLIENT_SECRET=your_client_secret

# Redis for coordination (optional)
REDIS_URL=redis://localhost:6379

# Monitoring
SENTRY_DSN=your_sentry_dsn
```

### System Configuration

```python
from backend.core.distributed_execution import (
    DistributedExecutionSystem,
    create_cloud_provider
)

# Create cloud provider
provider = create_cloud_provider("aws", 
    access_key=os.getenv("AWS_ACCESS_KEY_ID"),
    secret_key=os.getenv("AWS_SECRET_ACCESS_KEY")
)

# Initialize system
system = DistributedExecutionSystem(
    cloud_provider=provider,
    redis_url=os.getenv("REDIS_URL")
)

await system.start()
```

## Features

### 1. Multi-Region Orchestration

- Automatic region selection based on performance metrics
- Cross-region task distribution
- Regional capacity management
- Latency-optimized routing

### 2. Agent Migration

- Seamless agent movement between regions
- State preservation during migration
- Migration throttling and safety limits
- Automatic rollback on failure

### 3. Load Balancing

- Health-aware node selection
- Capacity-based routing
- Performance optimization
- Automatic node registration/deregistration

### 4. Failover Mechanisms

- Circuit breakers for service protection
- Automatic failover to healthy regions
- Graceful degradation
- Service recovery detection

### 5. Edge Computing

- Low-latency processing at edge locations
- Intelligent caching
- Capability-based task routing
- Data proximity optimization

### 6. Data Locality

- Data-aware task scheduling
- Cross-region data replication
- Locality optimization algorithms
- Data governance compliance

## Production Deployment

### 1. Infrastructure Setup

```yaml
# Kubernetes deployment example
apiVersion: apps/v1
kind: Deployment
metadata:
  name: distributed-execution-system
spec:
  replicas: 3
  selector:
    matchLabels:
      app: distributed-execution
  template:
    metadata:
      labels:
        app: distributed-execution
    spec:
      containers:
      - name: orchestrator
        image: hodos/distributed-execution:latest
        env:
        - name: CLOUD_PROVIDER
          value: "aws"
        - name: AWS_ACCESS_KEY_ID
          valueFrom:
            secretKeyRef:
              name: cloud-credentials
              key: aws-access-key
        - name: REDIS_URL
          value: "redis://redis-service:6379"
```

### 2. Monitoring Setup

```python
# Prometheus metrics
from backend.core.distributed_execution import (
    distributed_tasks_total,
    agent_migrations_total,
    region_latency,
    active_agents_per_region
)

# Grafana dashboard queries
# - Rate of task distribution: rate(distributed_tasks_total[5m])
# - Regional performance: region_latency by region
# - System utilization: active_agents_per_region
```

### 3. Security Considerations

- **Network Security**: VPC isolation, security groups
- **Authentication**: IAM roles, service accounts
- **Encryption**: TLS in transit, encryption at rest
- **Access Control**: RBAC for admin operations

## API Reference

### submit_distributed_task

Submit a task for distributed execution.

**Parameters:**
- `agent_type` (str): Type of agent to execute the task
- `payload` (Dict): Task-specific data and parameters
- `priority` (TaskPriority): Task execution priority
- `region_preference` (RegionCode, optional): Preferred execution region
- `data_locality_requirements` (List[str], optional): Required data sources

**Returns:** `str` - Task ID for monitoring

### get_task_result

Get task execution status and result.

**Parameters:**
- `task_id` (str): Task identifier

**Returns:** `Dict` - Task status, result, and metadata

### get_system_health

Get comprehensive system health status.

**Returns:** `Dict` - System status, regional metrics, and component health

### scale_system

Scale system capacity in specific region.

**Parameters:**
- `region` (RegionCode): Target region
- `target_capacity` (int): Desired capacity

## Best Practices

### 1. Task Design

- **Idempotent**: Tasks should be safe to retry
- **Stateless**: Avoid shared state between tasks
- **Bounded**: Set appropriate timeouts
- **Documented**: Clear agent_type and payload structure

### 2. Error Handling

- **Graceful Degradation**: Handle partial failures
- **Retry Logic**: Implement exponential backoff
- **Circuit Breakers**: Protect downstream services
- **Logging**: Comprehensive error tracking

### 3. Performance

- **Edge Optimization**: Use edge computing for cacheable operations
- **Data Locality**: Co-locate compute with data
- **Resource Management**: Monitor and optimize capacity
- **Caching**: Leverage edge and regional caches

### 4. Security

- **Input Validation**: Sanitize all task payloads
- **Access Control**: Implement proper authentication
- **Data Protection**: Encrypt sensitive data
- **Audit Logging**: Track all operations

## Troubleshooting

### Common Issues

1. **"No available nodes"**: Check regional capacity and node health
2. **"Circuit breaker open"**: Service is experiencing failures, check logs
3. **"Redis connection failed"**: Verify Redis configuration and connectivity
4. **"Task timeout"**: Increase timeout or optimize task processing

### Debugging

```python
# Get system status
health = await get_system_health()
print(f"System status: {health['status']}")

# Check regional metrics
for region, data in health['regions'].items():
    print(f"{region}: {data['metrics']}")

# Monitor task queues
queue_status = health['task_queue']
print(f"Pending: {queue_status['pending']}")
print(f"Running: {queue_status['running']}")
```

## Support

For issues and questions:
- Check logs: `tail -f logs/hodos_*.log`
- Monitor metrics: Visit Prometheus/Grafana dashboards
- System health: Call `get_system_health()` endpoint
- Documentation: Review this guide and code comments