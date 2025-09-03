# Jaeger Distributed Tracing Setup

This directory contains the configuration for Jaeger distributed tracing for the HODOS Marketing platform.

## Quick Start

### Development Setup (All-in-One)

Start Jaeger with all components in a single container:

```bash
docker-compose -f docker/jaeger/docker-compose.jaeger.yml up -d jaeger-all-in-one
```

Access the Jaeger UI at: http://localhost:16686

### Production Setup

For production, uncomment the production services in `docker-compose.jaeger.yml` and run:

```bash
docker-compose -f docker/jaeger/docker-compose.jaeger.yml up -d
```

## Configuration

### Sampling Strategies

The `config/sampling_strategies.json` file defines sampling rates for different services and operations:

- **hodos-marketing**: Main API service (1% sampling)
- **hodos-marketing-agents**: AI agents (5% sampling)  
- **hodos-marketing-external**: External API calls (10% sampling)

### Key Ports

- **16686**: Jaeger UI
- **14268**: HTTP collector (for direct HTTP spans)
- **4317**: OTLP gRPC receiver
- **4318**: OTLP HTTP receiver
- **9411**: Zipkin compatible endpoint

### Environment Variables

Configure the HODOS application with these environment variables:

```env
# Jaeger Configuration
JAEGER_ENDPOINT=http://localhost:14268/api/traces
OTLP_ENDPOINT=http://localhost:4318
TRACING_ENABLED=true
TRACING_SAMPLING_RATE=0.01
```

## Integration with HODOS Marketing

The HODOS Marketing platform automatically integrates with Jaeger through:

1. **Core Tracing Module** (`backend/core/tracing.py`)
2. **Agent Tracing Mixin** (`backend/agents/tracing_mixin.py`)
3. **FastAPI Middleware** (`backend/middleware/tracing.py`)
4. **External Service Tracing** (`backend/services/tracing_integration.py`)

## Monitoring and Alerting

### Key Metrics to Monitor

- Trace ingestion rate
- Storage utilization
- Query performance
- Service dependency map coverage

### Grafana Integration

Add Jaeger as a data source in Grafana:

```yaml
apiVersion: 1
datasources:
  - name: Jaeger
    type: jaeger
    url: http://jaeger-query:16686
    access: proxy
    isDefault: false
```

### Prometheus Metrics

Jaeger exposes metrics at:
- All-in-one: http://localhost:14269/metrics
- Individual components: http://component:14269/metrics

## Storage Options

### Memory (Development)
- Default for all-in-one setup
- Limited to 50,000 traces
- No persistence across restarts

### Elasticsearch (Production)
- Scalable storage
- Configurable retention policies
- Full-text search capabilities

### Cassandra (High Scale)
- Best for very high throughput
- Requires more operational overhead
- Good for long-term retention

## Troubleshooting

### Common Issues

1. **No traces appearing**
   - Check sampling configuration
   - Verify network connectivity
   - Check application logs for tracing errors

2. **High memory usage**
   - Reduce sampling rate
   - Configure trace retention policies
   - Scale collector horizontally

3. **Missing dependencies**
   - Ensure all services are instrumented
   - Check service naming consistency
   - Verify span parent-child relationships

### Debug Commands

```bash
# Check Jaeger health
curl http://localhost:16686/

# View collector metrics
curl http://localhost:14269/metrics

# Test trace ingestion
curl -X POST http://localhost:14268/api/traces \
  -H 'Content-Type: application/json' \
  -d '{"spans": []}'
```

## Performance Considerations

### Sampling Strategy

- **Development**: 100% sampling for debugging
- **Staging**: 10-20% sampling for testing
- **Production**: 1-5% sampling for performance

### Resource Requirements

**Development (All-in-One)**:
- CPU: 0.5 cores
- Memory: 1GB
- Storage: 10GB

**Production (Distributed)**:
- Collector: 2 cores, 4GB RAM
- Query: 1 core, 2GB RAM
- Storage: Based on trace volume and retention

### Network Impact

- Trace data typically adds <1% to request size
- Use async span processing to minimize latency
- Configure batching for efficient network utilization

## Security

### Authentication

For production deployments:

1. Enable authentication on Jaeger Query
2. Use TLS for all communications
3. Implement network segmentation
4. Configure role-based access control

### Data Privacy

- Avoid including sensitive data in span attributes
- Configure span sanitization
- Implement trace data retention policies
- Consider trace data encryption at rest

## Maintenance

### Regular Tasks

1. **Monitor storage growth**
2. **Update sampling strategies**
3. **Review trace retention policies**
4. **Check component health**
5. **Analyze service dependency maps**

### Backup and Recovery

For Elasticsearch storage:
- Configure regular snapshots
- Test restoration procedures
- Monitor backup integrity
- Plan for disaster recovery scenarios