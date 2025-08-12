# Performance Testing Guide

## Overview

This directory contains comprehensive performance and load testing tools for the HODOS Marketing API platform. The tests simulate realistic user behavior patterns and help identify performance bottlenecks.

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Ensure the API server is running:
```bash
# In the backend directory
uvicorn main:app --reload
```

## Running Tests

### Quick Start - Run All Scenarios
```bash
python run_load_tests.py
```

### Run Specific Scenario
```bash
# Smoke test (light load)
python run_load_tests.py --scenario smoke

# Load test (normal expected load)
python run_load_tests.py --scenario load

# Stress test (beyond normal capacity)
python run_load_tests.py --scenario stress

# Spike test (sudden traffic increase)
python run_load_tests.py --scenario spike

# Soak test (extended duration)
python run_load_tests.py --scenario soak
```

### Custom Configuration
```bash
# Custom user count and duration
python run_load_tests.py --scenario load --users 200 --duration 10m

# Test against staging environment
python run_load_tests.py --host https://staging-api.hodos.com
```

## Test Scenarios

### 1. Smoke Test
- **Purpose**: Verify basic functionality under minimal load
- **Users**: 10
- **Duration**: 1 minute
- **Use Case**: Pre-deployment validation

### 2. Load Test
- **Purpose**: Test normal expected load
- **Users**: 100
- **Duration**: 5 minutes
- **Use Case**: Ensure system handles typical traffic

### 3. Stress Test
- **Purpose**: Find system limits
- **Users**: 500
- **Duration**: 10 minutes
- **Use Case**: Identify breaking points

### 4. Spike Test
- **Purpose**: Test sudden traffic increases
- **Users**: 1000
- **Duration**: 5 minutes
- **Use Case**: Marketing campaign launches

### 5. Soak Test
- **Purpose**: Test extended operation
- **Users**: 50
- **Duration**: 30 minutes
- **Use Case**: Memory leaks, resource exhaustion

## User Behavior Simulations

### MarketingAPIUser
Simulates typical marketing platform usage:
- View campaigns
- Create campaigns
- View analytics
- Generate AI content
- Optimize campaigns

### HeavyAPIUser
Simulates data-intensive operations:
- Export large datasets
- Bulk updates
- Comprehensive reports
- Customer searches

### AudioAdvertisingUser
Simulates audio advertising workflows:
- Create audio campaigns
- Generate AI voiceovers
- Platform-specific operations

## Metrics Collected

### Application Metrics
- Response times (avg, min, max, p95)
- Request success/failure rates
- Requests per second
- Concurrent users

### System Metrics
- CPU usage
- Memory usage
- Disk I/O
- Network I/O
- Process count

## Results Analysis

Results are saved in the `test_results/` directory:
- Individual scenario results: `{scenario}_{timestamp}.json`
- Summary report: `summary_{timestamp}.json`

### Key Metrics to Watch

1. **Response Time**
   - Target: < 200ms for reads
   - Target: < 500ms for writes
   - Alert: > 1000ms

2. **Error Rate**
   - Target: < 0.1%
   - Alert: > 1%

3. **Throughput**
   - Target: > 100 RPS
   - Minimum: > 50 RPS

4. **Resource Usage**
   - CPU: < 80% average
   - Memory: < 85% peak

## Using Locust Web UI

For interactive testing with real-time graphs:

```bash
# Start Locust web interface
locust -f locustfile.py --host http://localhost:8000

# Access UI at http://localhost:8089
```

## Performance Optimization Tips

Based on test results, consider:

1. **Database Optimization**
   - Add missing indexes
   - Optimize slow queries
   - Implement query caching

2. **API Optimization**
   - Implement response caching
   - Use pagination for large datasets
   - Optimize serialization

3. **Infrastructure Scaling**
   - Horizontal scaling (more instances)
   - Vertical scaling (larger instances)
   - Load balancer tuning

## CI/CD Integration

Add to your CI pipeline:

```yaml
# .github/workflows/performance.yml
- name: Run Performance Tests
  run: |
    python run_load_tests.py --scenario smoke --skip-health-check
    
- name: Check Performance Regression
  run: |
    python check_performance_regression.py
```

## Troubleshooting

### Common Issues

1. **Connection Refused**
   - Ensure API server is running
   - Check firewall settings
   - Verify correct host URL

2. **High Error Rate**
   - Check API logs for errors
   - Verify database connections
   - Monitor resource limits

3. **Inconsistent Results**
   - Run tests multiple times
   - Check for background processes
   - Ensure consistent test data

## Best Practices

1. **Baseline Testing**
   - Establish performance baselines
   - Track trends over time
   - Set up alerts for regressions

2. **Realistic Scenarios**
   - Use production-like data volumes
   - Simulate actual user patterns
   - Include think time between requests

3. **Regular Testing**
   - Run after significant changes
   - Include in release process
   - Monitor production performance