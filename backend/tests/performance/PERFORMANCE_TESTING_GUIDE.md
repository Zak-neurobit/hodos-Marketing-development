# 🚀 HODOS Marketing API - Performance Testing Guide

## Overview

This comprehensive performance testing suite uses Locust to simulate realistic user behavior and test the HODOS Marketing API under various load conditions. The suite includes multiple test scenarios, monitoring capabilities, and detailed reporting.

## 📁 Directory Structure

```
backend/tests/performance/
├── locustfile.py              # Main load testing scenarios
├── locust_ai_load.py          # AI endpoint focused testing
├── locust_analytics_load.py   # Analytics heavy load testing  
├── locust_spike_test.py       # Spike/burst testing
├── run_tests.py               # Test runner with configurations
├── monitoring.py              # Real-time monitoring utilities
├── config/                    # Test configuration files
│   ├── baseline_test.json     # Standard baseline testing
│   ├── stress_test.json       # Stress testing configuration
│   ├── ai_load_test.json      # AI services load testing
│   ├── analytics_heavy_test.json  # Analytics focused testing
│   ├── spike_test.json        # Spike testing configuration
│   └── endurance_test.json    # Long-running stability testing
└── results/                   # Generated test results
```

## 🎯 Test Scenarios

### 1. Baseline Test (`baseline_test`)
**Purpose**: Establish performance baseline with normal load patterns
- **Users**: 50 concurrent users
- **Duration**: 10 minutes
- **Mix**: 60% Free, 30% Pro, 10% Enterprise users
- **Target**: <2s response time (95th percentile), <1% failure rate

### 2. Stress Test (`stress_test`)
**Purpose**: Find breaking point and maximum system capacity
- **Users**: 500 concurrent users
- **Duration**: 30 minutes  
- **Ramp-up**: Gradual increase over 20 minutes
- **Target**: <5s response time (95th percentile), <5% failure rate

### 3. AI Load Test (`ai_load_test`)
**Purpose**: Test AI content generation under heavy load
- **Users**: 100 concurrent users
- **Duration**: 20 minutes
- **Focus**: Content generation, optimization, batch processing
- **Target**: <15s response time (95th percentile), <2% failure rate

### 4. Analytics Heavy Test (`analytics_heavy_test`)
**Purpose**: Test analytics system with complex queries
- **Users**: 200 concurrent users
- **Duration**: 25 minutes
- **Focus**: Dashboard queries, reports, real-time data
- **Target**: <8s response time (95th percentile), <3% failure rate

### 5. Spike Test (`spike_test`)
**Purpose**: Test system behavior under sudden traffic surges
- **Users**: 1000 peak users
- **Duration**: 15 minutes
- **Pattern**: Sudden spikes with rapid ramp-up
- **Target**: System recovery within 5 minutes, <10% peak failure rate

### 6. Endurance Test (`endurance_test`)
**Purpose**: Test stability over extended periods
- **Users**: 100 concurrent users
- **Duration**: 2 hours
- **Focus**: Memory leaks, performance degradation
- **Target**: <5% performance degradation, stable resource usage

## 🚀 Quick Start

### Prerequisites

1. **Install Dependencies**:
   ```bash
   pip install locust psutil requests pandas
   ```

2. **Start HODOS API**:
   ```bash
   # From project root
   cd backend
   uvicorn main:app --host 0.0.0.0 --port 8000
   ```

3. **Verify API Health**:
   ```bash
   curl http://localhost:8000/health
   ```

### Running Tests

1. **List Available Tests**:
   ```bash
   python run_tests.py --list
   ```

2. **Run Single Test**:
   ```bash
   # Run baseline test
   python run_tests.py baseline_test
   
   # Run with dry-run to see what would execute
   python run_tests.py --dry-run spike_test
   ```

3. **Run Multiple Tests**:
   ```bash
   # Run test suite
   python run_tests.py --suite baseline_test stress_test ai_load_test
   ```

4. **Run with Custom Parameters**:
   ```bash
   # Direct Locust command
   locust -f locustfile.py --host http://localhost:8000 --users 100 --spawn-rate 10 --run-time 5m --headless
   ```

## 🎭 User Behavior Patterns

### Free Users (60% of traffic)
- **Characteristics**: Limited features, slower interaction rate
- **Behaviors**:
  - Browse templates and pricing
  - View basic analytics
  - Limited campaign creation (hit limits)
  - Check notifications occasionally
- **Wait Time**: 3-8 seconds between actions

### Pro Users (30% of traffic)
- **Characteristics**: Full feature access, moderate usage
- **Behaviors**:
  - Create and manage campaigns
  - Generate AI content
  - Run A/B tests
  - Access detailed analytics
  - Social media scheduling
- **Wait Time**: 1-5 seconds between actions

### Enterprise Users (10% of traffic)
- **Characteristics**: Heavy usage, bulk operations
- **Behaviors**:
  - Bulk campaign operations
  - Advanced analytics queries
  - Team management
  - API integrations
  - Real-time monitoring
  - Large data exports
- **Wait Time**: 0.5-3 seconds between actions

## 📊 Monitoring & Metrics

### Real-time Monitoring

The monitoring system tracks:

- **System Metrics**: CPU, memory, disk, network I/O
- **API Health**: Response times, error rates, availability
- **Database**: Connection counts, query performance
- **Cache**: Hit rates, response times
- **Custom Metrics**: Business-specific KPIs

**Start Monitoring**:
```python
from monitoring import PerformanceMonitor

monitor = PerformanceMonitor()
monitor.start_monitoring(interval=5)  # 5-second intervals
```

### Key Performance Indicators (KPIs)

| Metric | Baseline Target | Stress Target | Alert Threshold |
|--------|----------------|---------------|-----------------|
| Response Time (95p) | <2s | <5s | >10s |
| Error Rate | <1% | <5% | >10% |
| Throughput | >100 RPS | >200 RPS | <50 RPS |
| CPU Usage | <60% | <80% | >90% |
| Memory Usage | <70% | <85% | >95% |
| DB Connections | <100 | <500 | >1000 |

## 📈 Result Analysis

### Automated Analysis

Results are automatically analyzed for:

- ✅ **Performance vs Expectations**: Compare against configured thresholds
- 📊 **Trend Analysis**: Identify performance degradation over time  
- 🚨 **Bottleneck Detection**: Find slowest endpoints
- 💡 **Recommendations**: Suggest optimizations

### Generated Reports

Each test generates:

1. **HTML Report**: Visual performance summary with charts
2. **CSV Files**: Raw data for detailed analysis
3. **JSON Summary**: Machine-readable results
4. **Custom Metrics**: Business-specific measurements

### Example Analysis Output

```
📈 Analyzing results...
📊 Results saved to: baseline_test_20241214_143022_stats.csv

🔍 Quick Analysis:
  Total Requests: 45,678
  Total Failures: 23
  Failure Rate: 0.05%
  Average Response Time: 245.67ms
  95th Percentile: 1,234.56ms

📏 Performance vs Expectations:
  ✅ Failure Rate: 0.05% ≤ 1.0%
  ✅ 95th Percentile: 1,234.56ms ≤ 2,000ms
```

## 🔧 Configuration Guide

### Test Configuration Format

```json
{
  "name": "Test Name",
  "description": "Test description",
  "test_file": "locustfile.py",
  "users": 100,
  "spawn_rate": 10,
  "run_time": "10m",
  "host": "http://localhost:8000",
  "expected_metrics": {
    "max_response_time_95p": 2000,
    "max_failure_rate": 1.0
  },
  "user_distribution": {
    "FreeUser": 60,
    "ProUser": 30,
    "EnterpriseUser": 10
  }
}
```

### Custom Configuration

Create custom test configurations in `config/` directory:

```json
{
  "name": "Custom Load Test",
  "description": "My custom test scenario",
  "test_file": "locustfile.py",
  "users": 75,
  "spawn_rate": 5,
  "run_time": "15m",
  "host": "http://localhost:8000",
  "tags": ["custom", "validation"],
  "user_distribution": {
    "ProUser": 70,
    "EnterpriseUser": 30
  },
  "expected_metrics": {
    "max_response_time_95p": 3000,
    "max_failure_rate": 2.0,
    "min_requests_per_second": 80
  }
}
```

## 🎯 Test-Specific Scenarios

### AI Load Testing Focus Areas

- **Content Generation**: Text, images, video scripts
- **Batch Processing**: Multiple simultaneous generations
- **Optimization**: SEO, tone adjustment, personalization
- **Analysis**: Sentiment, predictive analytics
- **Moderation**: Content safety checks

### Analytics Testing Focus Areas

- **Dashboard Queries**: Real-time metrics, KPI calculations
- **Report Generation**: Custom reports, data exports
- **Real-time Streams**: Live data updates
- **Complex Queries**: Funnel analysis, cohort analysis, attribution
- **Data Aggregation**: Large dataset processing

### Spike Testing Scenarios

- **Login Storms**: Mass authentication requests
- **Campaign Creation Bursts**: Sudden campaign creation spikes
- **Dashboard Refresh Storms**: Simultaneous dashboard loads
- **API Integration Spikes**: Webhook and API key requests

## 🚨 Troubleshooting

### Common Issues

1. **High Error Rates**
   - Check API availability: `curl http://localhost:8000/health`
   - Verify database connections
   - Check rate limiting configuration

2. **Slow Response Times**
   - Monitor system resources (CPU, memory, I/O)
   - Check database query performance
   - Verify cache hit rates

3. **Test Setup Issues**
   - Ensure all dependencies installed: `pip install -r requirements.txt`
   - Check Python version compatibility (3.8+)
   - Verify test configuration format

### Debug Mode

Run tests with verbose output:

```bash
# Enable debug logging
LOCUST_LOGLEVEL=DEBUG python run_tests.py baseline_test

# Monitor system resources during test
top -p $(pgrep -f "uvicorn main:app")
```

### Performance Optimization Tips

1. **Database Optimization**:
   - Add indexes for frequently queried fields
   - Use connection pooling
   - Implement query result caching

2. **API Optimization**:
   - Enable response compression
   - Implement request rate limiting
   - Use async request handling

3. **Infrastructure**:
   - Scale horizontally with load balancing  
   - Use CDN for static assets
   - Implement Redis for session/cache storage

## 📋 Test Environment Requirements

### Minimum System Requirements

- **CPU**: 4 cores, 2.5GHz+
- **RAM**: 8GB minimum, 16GB recommended
- **Storage**: 50GB available space
- **Network**: 1Gbps connection for accurate network testing

### Recommended Test Environment

- **Dedicated Test Server**: Isolated from production
- **Database**: Populated with realistic test data
- **Monitoring**: System resource monitoring enabled
- **Network**: Simulate production network conditions

### Production-Like Data

For realistic testing, ensure:

- **Users**: 1000+ test user accounts across tiers
- **Campaigns**: Various campaign types and states
- **Content**: Diverse content library
- **Analytics Data**: Historical performance data
- **Integrations**: Active third-party connections

## 🔄 CI/CD Integration

### GitHub Actions Integration

```yaml
name: Performance Tests
on:
  schedule:
    - cron: '0 2 * * *'  # Daily at 2 AM
  workflow_dispatch:

jobs:
  performance:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Setup Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.9'
      - name: Install dependencies
        run: pip install -r backend/requirements.txt
      - name: Start API
        run: cd backend && uvicorn main:app --host 0.0.0.0 --port 8000 &
      - name: Wait for API
        run: sleep 30
      - name: Run baseline test
        run: cd backend/tests/performance && python run_tests.py baseline_test
      - name: Upload results
        uses: actions/upload-artifact@v3
        with:
          name: performance-results
          path: backend/tests/performance/results/
```

### Performance Regression Detection

Set up automated performance regression detection:

```bash
# Compare current results with baseline
python compare_results.py baseline_20241201.json current_test.json
```

## 🎖️ Best Practices

### Test Design
1. **Realistic User Behavior**: Model actual usage patterns
2. **Data Variety**: Use diverse test data
3. **Progressive Load**: Start small, scale gradually
4. **Monitor Everything**: System + application metrics

### Test Execution
1. **Clean Environment**: Fresh state for each test
2. **Warm-up Period**: Allow system to stabilize
3. **Multiple Runs**: Average results across runs
4. **Document Changes**: Track configuration changes

### Result Analysis
1. **Trend Analysis**: Compare with historical results
2. **Root Cause Analysis**: Identify bottlenecks
3. **Business Impact**: Relate to user experience
4. **Action Items**: Create concrete improvement tasks

## 📞 Support & Resources

### Documentation
- [Locust Documentation](https://docs.locust.io/)
- [Performance Testing Best Practices](https://martinfowler.com/articles/practical-test-pyramid.html)

### Monitoring Tools
- **System**: htop, iotop, nethogs
- **Database**: pgAdmin, MySQL Workbench  
- **Application**: New Relic, DataDog, Grafana

### Contact
- **Team**: Backend Performance Team
- **Slack**: #performance-testing
- **Wiki**: [Internal Performance Testing Wiki]

---

*Happy Load Testing! 🚀*