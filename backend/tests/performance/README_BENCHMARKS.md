# HODOS Marketing Performance Benchmarking Suite

A comprehensive performance benchmarking suite that ensures 10/10 performance across all HODOS Marketing components with automated regression detection, detailed reporting, and CI/CD integration.

## 🎯 Overview

This benchmarking suite provides:

- **API Performance Testing** - Response times, load testing, latency analysis (P50, P95, P99)
- **Database Performance Testing** - Query optimization, connection pooling, transaction throughput
- **Agent Performance Testing** - Initialization time, execution performance, memory usage
- **Automated Regression Detection** - Compare against performance baselines
- **Rich HTML Reports** - Interactive graphs and detailed metrics
- **CI/CD Integration** - Ready for automated testing pipelines

## 📁 Suite Structure

```
backend/tests/performance/
├── benchmark_api.py              # API endpoint performance testing
├── benchmark_database.py         # Database performance testing  
├── benchmark_agents.py           # AI agent performance testing
├── run_benchmarks.py            # Main benchmark runner with reporting
├── requirements.txt             # Performance testing dependencies
├── config/                      # Locust test configurations
├── results/                     # Benchmark results and data
├── reports/                     # Generated HTML reports
└── baselines/                   # Performance baselines for regression detection
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
# From the performance directory
cd backend/tests/performance
pip install -r requirements.txt
```

### 2. Run All Benchmarks

```bash
# Run complete benchmark suite
python run_benchmarks.py --suites api database agents

# Run specific suites
python run_benchmarks.py --suites api database

# Save results as new baseline
python run_benchmarks.py --suites api --save-baseline
```

### 3. View Results

After running benchmarks, check the generated HTML report in the `reports/` directory for interactive graphs and detailed analysis.

## 📊 Individual Benchmark Suites

### API Performance Benchmarks

Tests all API endpoints with comprehensive metrics:

```bash
# Run API benchmarks directly
python benchmark_api.py

# Run via pytest with benchmarking
pytest benchmark_api.py --benchmark-only --benchmark-sort=mean
```

**Key Metrics:**
- Response times (P50, P95, P99)
- Concurrent user load testing
- Failure rates and error analysis
- Throughput (requests per second)

**Tested Endpoints:**
- Authentication (login, refresh)
- Campaign management (CRUD operations)
- AI content generation
- Analytics and reporting
- Platform integrations
- User management

### Database Performance Benchmarks

Comprehensive database performance analysis:

```bash
# Run database benchmarks
python benchmark_database.py

# Test with pytest
pytest benchmark_database.py --benchmark-only
```

**Key Metrics:**
- Query execution times
- Connection pool efficiency
- Transaction throughput
- Index effectiveness
- Concurrent query performance

**Test Categories:**
- Simple SELECT queries
- Complex JOINs and aggregations
- INSERT/UPDATE operations
- Analytics queries with CTEs
- Bulk operations

### Agent Performance Benchmarks

AI agent performance and resource usage:

```bash
# Run agent benchmarks
python benchmark_agents.py

# Test specific agents with pytest
pytest benchmark_agents.py -k "test_agent_initialization" --benchmark-only
```

**Key Metrics:**
- Agent initialization time
- Task execution performance
- Memory usage and peaks
- Concurrent agent operations

**Agent Categories:**
- Content agents (blog, copy, video scripts)
- Platform agents (Facebook, Google, LinkedIn ads)
- Analytics agents (performance, attribution)
- Automation agents (GHL, N8N)
- Strategy agents (campaign, budget, SEO)
- Specialized agents (law firm, brand foundation)

## 📈 Automated Regression Detection

The suite automatically detects performance regressions by comparing current results with saved baselines:

### Setting Baselines

```bash
# Save current performance as baseline
python run_benchmarks.py --suites api database agents --save-baseline
```

### Regression Thresholds

- **API**: P95 < 2s, P99 < 5s, Failure rate < 5%
- **Database**: P95 < 1s, P99 < 2s, Failure rate < 1%
- **Agents**: Init time P95 < 5s, Task time P95 < 30s, Memory < 200MB

### Regression Reports

Regressions are automatically detected and reported in:
- Console output with detailed analysis
- HTML reports with visual indicators
- Exit codes for CI/CD integration (non-zero on regression)

## 🎨 HTML Reports with Graphs

Rich, interactive HTML reports include:

- **Performance Overview** - Summary metrics and status
- **Interactive Charts** - Plotly.js graphs for trend analysis
- **Detailed Tables** - Complete benchmark results
- **Regression Analysis** - Baseline comparisons with visual indicators
- **Recommendations** - Actionable insights for performance optimization

Example report sections:
- Executive summary with key metrics
- Per-suite performance charts
- Benchmark detail tables
- Regression detection results
- Performance recommendations

## 🔧 Configuration and Customization

### Performance Baselines

Edit the baseline thresholds in each benchmark file:

```python
# benchmark_api.py
self.performance_baselines = {
    "health": {"p95": 50, "p99": 100},
    "campaigns_list": {"p95": 300, "p99": 800},
    "ai_generate_content": {"p95": 15000, "p99": 30000}
}
```

### Custom Test Scenarios

Add custom endpoints to test in `benchmark_api.py`:

```python
self.endpoints = {
    "custom_endpoint": {
        "method": "POST",
        "path": "/api/custom",
        "auth": True,
        "payload": {"test": "data"}
    }
}
```

### Database Test Queries

Add custom queries in `benchmark_database.py`:

```python
self.benchmark_queries = {
    "custom_query": {
        "type": "SELECT",
        "query": "SELECT * FROM custom_table WHERE condition = %s",
        "description": "Custom performance test query"
    }
}
```

## 🔄 CI/CD Integration

### GitHub Actions Integration

```yaml
name: Performance Benchmarks
on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
  schedule:
    - cron: '0 2 * * *'  # Daily at 2 AM

jobs:
  performance:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Setup Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.9'
          
      - name: Install dependencies
        run: |
          cd backend/tests/performance
          pip install -r requirements.txt
          
      - name: Start services
        run: |
          # Start your API and database services here
          docker-compose up -d
          
      - name: Wait for services
        run: sleep 30
        
      - name: Run performance benchmarks
        run: |
          cd backend/tests/performance
          python run_benchmarks.py --suites api database agents
          
      - name: Upload results
        uses: actions/upload-artifact@v3
        if: always()
        with:
          name: performance-reports
          path: backend/tests/performance/reports/
          
      - name: Comment PR with results
        if: github.event_name == 'pull_request'
        uses: actions/github-script@v6
        with:
          script: |
            // Add logic to comment performance results on PR
```

### Exit Codes

- **0**: All benchmarks passed, no regressions
- **1**: Performance regressions detected or benchmark failures

### Alerting Integration

Integrate with monitoring systems:

```bash
# Run benchmarks and send alerts on regression
python run_benchmarks.py --suites api database agents
if [ $? -ne 0 ]; then
    # Send alert to Slack, PagerDuty, etc.
    curl -X POST -H 'Content-type: application/json' \
         --data '{"text":"🚨 Performance regression detected in HODOS!"}' \
         $SLACK_WEBHOOK_URL
fi
```

## 🧪 Advanced Usage

### Memory Profiling

```bash
# Run with memory profiling
python -m memory_profiler benchmark_agents.py

# Generate memory reports
pytest benchmark_agents.py::test_memory_usage_limits --benchmark-only
```

### Custom Load Testing

```bash
# Run with custom load parameters
CONCURRENT_USERS=50 REQUESTS_PER_USER=10 python benchmark_api.py
```

### Database Connection Testing

```bash
# Test different connection pool sizes
python benchmark_database.py --pool-sizes 5,10,20,50
```

### Stress Testing

```bash
# Extended stress testing
pytest benchmark_*.py -m "slow" --benchmark-only
```

## 📋 Best Practices

### Running Benchmarks

1. **Clean Environment** - Run on dedicated hardware or containers
2. **Consistent Conditions** - Same time of day, similar system load
3. **Multiple Runs** - Average results across multiple executions
4. **Baseline Management** - Update baselines when architectural changes occur

### Performance Targets

- **API Response Times**: P95 < 2s for standard endpoints, P95 < 15s for AI endpoints
- **Database Queries**: P95 < 1s for simple queries, P95 < 5s for complex analytics
- **Agent Performance**: Initialization < 5s, task execution varies by complexity
- **Memory Usage**: < 200MB per agent, < 500MB for complex AI operations

### Monitoring Integration

1. Set up automated daily benchmarks
2. Configure alerts for regression detection
3. Track performance trends over time
4. Correlate performance with deployment events

## 🆘 Troubleshooting

### Common Issues

**Import Errors**
```bash
# Ensure all dependencies are installed
pip install -r requirements.txt

# Check Python path
export PYTHONPATH="${PYTHONPATH}:/path/to/backend"
```

**Database Connection Issues**
```bash
# Check database connectivity
psql postgresql://user:password@localhost:5432/database

# Verify connection string in benchmark_database.py
```

**Agent Import Failures**
```bash
# Verify agent modules exist and are importable
python -c "from agents.blog_writer_agent import BlogWriterAgent"
```

**High Memory Usage**
```bash
# Monitor system resources during benchmarks
top -p $(pgrep -f "python.*benchmark")

# Reduce concurrent operations if needed
```

### Performance Debugging

1. **Enable Verbose Logging**
   ```bash
   python run_benchmarks.py --suites api --verbose
   ```

2. **Profile Individual Components**
   ```bash
   python -m cProfile -o profile.stats benchmark_api.py
   python -c "import pstats; pstats.Stats('profile.stats').sort_stats('cumulative').print_stats(20)"
   ```

3. **Monitor System Resources**
   ```bash
   # Monitor during benchmark execution
   iostat -x 1 & htop & python run_benchmarks.py --suites database
   ```

## 📞 Support

For issues or questions about the performance benchmarking suite:

1. Check the [troubleshooting section](#troubleshooting) above
2. Review the generated HTML reports for detailed diagnostics
3. Examine the console output for specific error messages
4. Verify system requirements and dependencies

## 🔄 Version History

- **v1.0** - Initial comprehensive benchmark suite
  - API, database, and agent performance testing
  - Automated regression detection
  - HTML reports with interactive graphs
  - CI/CD integration ready
  - Baseline performance targets established

---

*Built for HODOS Marketing to ensure 10/10 performance across all components! 🚀*