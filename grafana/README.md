# HODOS Grafana Security Monitoring Dashboards

## Overview

This directory contains comprehensive Grafana dashboards for security monitoring of
the HODOS Marketing Platform. The dashboards are designed to provide actionable
insights for quick identification and resolution of security issues.

## Dashboard Structure

### 1. Security Events Dashboard (`security-events-dashboard.json`)

**Purpose**: Monitor security threats and authentication issues
**Focus**: Actionable metrics for rapid security incident response

**Key Panels**:
- Security Events Overview (auth failures, rate limits, CSRF violations)
- Security Alert Status with color-coded thresholds
- Authentication Failures Over Time by endpoint
- Rate Limiting Events by client
- Top Sources of Security Events (IP-based analysis)
- CSRF Violations by endpoint
- Security Events by User Agent (bot detection)
- Security Score Trend (composite security health metric)

**Alert Integration**: Automatically annotates security alerts from Prometheus

### 2. System Health Dashboard (`system-health-dashboard.json`)

**Purpose**: Monitor infrastructure health and performance
**Focus**: System reliability and performance optimization

**Key Panels**:
- System Status Overview (Backend, Redis, Database)
- API Response Times (P95 and P50 percentiles)
- Redis Connection Pool Status and memory usage
- Database Performance (query times, connections)
- Error Rate by Endpoint with threshold alerts
- System Resource Usage (CPU, Memory, Disk)
- WebSocket Connections and Active Users
- Celery Task Status (success/failure rates)

**Features**: Dynamic thresholds, resource alerts, performance optimization

### 3. Business Metrics Dashboard (`business-metrics-dashboard.json`)

**Purpose**: Monitor API usage patterns and business performance
**Focus**: Usage analytics and business intelligence

**Key Panels**:
- API Usage Overview (requests/sec, requests/hour, daily totals)
- Top API Endpoints by volume with sortable table
- User Activity Trends (signups, active users, auth requests)
- API Response Time Distribution heatmap
- Top API Consumers by user/API key
- Error Rates by Endpoint with performance insights
- Campaign Performance Metrics (conversions, spend, ROI)
- Revenue and Business Metrics (daily revenue, subscriptions, signups)
- AI Agent Usage (generation rates and costs)

**Variables**: Filterable by endpoint and platform

## Alerting Configuration

### Alert Rules (`provisioning/alerting/hodos-alert-rules.yaml`)

**Security Alerts**:
- High Authentication Failure Rate (>5 failures/sec for 2 minutes)
- High Rate Limiting Events (>10 events/sec for 1 minute) 
- CSRF Violations Detected (any violations for 1 minute)

**System Health Alerts**:
- High API Error Rate (>5% for 3 minutes)
- Slow API Response Times (P95 >2s for 5 minutes)
- Redis Connection Issues (immediate alerting)
- High System Resource Usage (CPU >90% or Memory >85% for 5 minutes)

**Business Alerts**:
- Low API Usage (<10 requests/hour for 10 minutes)
- Campaign Conversion Drop (<1 conversion/hour for 15 minutes)
- Low Campaign ROI (<1.5x for 30 minutes)
- AI Cost Spike (>$100/hour for 5 minutes)

### Notification Policies (`provisioning/alerting/notification-policies.yaml`)

**Routing Strategy**:
- **Security Team**: Slack notifications with PagerDuty escalation for critical
- **Infrastructure Team**: PagerDuty with email backup
- **Backend Team**: Email notifications with PagerDuty for critical issues
- **Business Team**: Slack notifications during business hours
- **Marketing Team**: Email notifications with business team escalation

**Features**:
- Severity-based routing
- Inhibition rules to reduce alert noise
- Business hours filtering
- Escalation chains for critical issues

## Setup Instructions

### 1. Prerequisites

```bash
# Ensure Prometheus is running and scraping HODOS metrics
curl http://localhost:9090/targets

# Verify HODOS metrics endpoint
curl http://localhost:8000/metrics/health
```

### 2. Dashboard Installation

**Option A: Manual Import**
1. Open Grafana UI (http://localhost:3000)
2. Navigate to Dashboards > Import
3. Upload each JSON file from `/dashboards/` directory
4. Configure data source as your Prometheus instance

**Option B: Automatic Provisioning**
```bash
# Copy provisioning configs to Grafana
cp -r grafana/provisioning/* /etc/grafana/provisioning/

# Copy dashboard files to mounted volume
cp grafana/dashboards/*.json /var/lib/grafana/dashboards/

# Restart Grafana to load configurations
docker restart grafana
```

### 3. Environment Variables

Set these environment variables for alerting:

```bash
# Slack Integration
export SECURITY_SLACK_WEBHOOK_URL="https://hooks.slack.com/services/..."
export BUSINESS_SLACK_WEBHOOK_URL="https://hooks.slack.com/services/..."

# PagerDuty Integration  
export PAGERDUTY_INTEGRATION_KEY="your-integration-key"

# Email Configuration
export SMTP_HOST="smtp.yourcompany.com"
export SMTP_PORT="587"
export SMTP_FROM="alerts@hodos.com"
export SMTP_USERNAME="your-username"
export SMTP_PASSWORD="your-password"

# Grafana Base URL for dashboard links
export GRAFANA_BASE_URL="http://grafana.yourcompany.com"
```

### 4. Data Source Configuration

Ensure Prometheus data source is configured with:
- URL: `http://prometheus:9090` (or your Prometheus URL)
- Access: Server (default)
- Scrape interval: 15s (matches HODOS metrics)

## Dashboard Features

### Security-Focused Design

- **Color-coded thresholds**: Green/Yellow/Red based on severity
- **Real-time monitoring**: 30-second refresh intervals for security events
- **Historical analysis**: 3-hour default time range with drill-down capability
- **Actionable metrics**: Focus on indicators that require immediate response

### Performance Optimization

- **Efficient queries**: Optimized PromQL for minimal resource usage
- **Intelligent caching**: Proper use of Grafana query caching
- **Responsive design**: Works on desktop and mobile devices
- **Variable filtering**: Dynamic filtering reduces query load

### Alert Integration

- **Annotation layers**: Alerts automatically appear as dashboard annotations
- **Alert correlation**: Dashboards show relationships between alerts
- **Drill-down paths**: Easy navigation from alerts to detailed views
- **Context preservation**: Time range and filters maintained across navigation

## Customization Guide

### Adding New Panels

1. **Security Metrics**:
   ```json
   {
     "expr": "sum(rate(your_security_metric[5m]))",
     "legendFormat": "Your Metric"
   }
   ```

2. **System Metrics**:
   ```json
   {
     "expr": "your_system_metric",
     "legendFormat": "{{instance}}"
   }
   ```

3. **Business Metrics**:
   ```json
   {
     "expr": "your_business_metric by (dimension)",
     "legendFormat": "{{dimension}}"
   }
   ```

### Modifying Thresholds

Update thresholds in dashboard JSON files:
```json
"thresholds": {
  "steps": [
    {"color": "green", "value": null},
    {"color": "yellow", "value": 5},
    {"color": "red", "value": 10}
  ]
}
```

### Adding Variables

Add template variables for dynamic filtering:
```json
{
  "name": "environment",
  "query": "label_values(up, environment)",
  "refresh": 1,
  "type": "query"
}
```

## Monitoring Best Practices

### Security Monitoring

1. **Monitor continuously**: Use real-time alerts for security events
2. **Investigate patterns**: Look for trends in authentication failures
3. **Track sources**: Monitor IP addresses for potential attacks
4. **Correlate events**: Use multiple panels to understand attack vectors

### System Health

1. **Set baselines**: Establish normal operating ranges
2. **Monitor trends**: Watch for gradual degradation
3. **Capacity planning**: Use resource metrics for scaling decisions
4. **Performance tuning**: Identify slow endpoints for optimization

### Business Intelligence

1. **Track usage patterns**: Understand API consumption trends
2. **Monitor conversions**: Watch for drops in business metrics
3. **Cost optimization**: Monitor AI usage costs and ROI
4. **User behavior**: Analyze authentication and activity patterns

## Troubleshooting

### Common Issues

**Dashboards not loading**:
- Check Prometheus data source configuration
- Verify HODOS metrics endpoint is accessible
- Ensure proper permissions in Grafana

**Missing metrics**:
- Verify HODOS application is exposing metrics
- Check Prometheus scraping configuration
- Confirm metric names match dashboard queries

**Alerts not firing**:
- Check alert rule syntax in Prometheus
- Verify notification channels are configured
- Test webhook URLs and email settings

**Performance issues**:
- Reduce time range for complex queries
- Optimize PromQL expressions
- Enable query caching in Grafana

### Support

For issues with these dashboards:
1. Check HODOS monitoring documentation
2. Verify Prometheus metrics are available
3. Review Grafana logs for errors
4. Contact the platform team for assistance

## Maintenance

### Regular Tasks

- **Weekly**: Review alert noise and tune thresholds
- **Monthly**: Update dashboard queries for new metrics
- **Quarterly**: Review and update business metric targets
- **Annually**: Archive old dashboards and clean up unused panels

### Version Control

All dashboard configurations are version-controlled. When making changes:
1. Export updated dashboard JSON from Grafana UI
2. Update the corresponding file in this repository
3. Test changes in development environment
4. Deploy through standard CI/CD process

---

**Dashboard Version**: 1.0.0  
**Last Updated**: January 2025  
**Compatible with**: Grafana 9.0+, Prometheus 2.40+  
**HODOS Platform**: v1.0.0+