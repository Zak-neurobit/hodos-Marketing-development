# HODOS Marketing Troubleshooting Guide

**Purpose:** Common issues and solutions for HODOS Marketing platform  
**Audience:** Users, administrators, developers  
**Scope:** Platform issues, API errors, deployment problems, performance  
**Last Updated:** 2025-01-10

## Quick Diagnostics

Run these commands to quickly diagnose common issues:

```bash
# Platform health check
curl https://api.yourdomain.com/api/v1/health

# Service status check
docker-compose ps

# View recent logs
docker-compose logs --tail=50

# Check disk space
df -h

# Check memory usage
free -h

# Test database connection
docker exec hodos-postgres pg_isready
```

## Common Issues

### 1. Login and Authentication

#### Cannot Login to Dashboard

**Symptoms:**

- Login form shows "Invalid credentials"
- User redirected back to login page
- Dashboard shows "Session expired"

**Causes:**

- Incorrect email/password
- Account deactivated
- JWT token expired
- Database connection issues

**Solutions:**

```bash
# Check if user exists in database
docker exec -it hodos-postgres psql -U hodos_user -d hodos_production \
  -c "SELECT email, is_active FROM users WHERE email = 'user@example.com';"

# Reset user password
docker exec -it hodos-postgres psql -U hodos_user -d hodos_production \
  -c "UPDATE users SET password_hash = crypt('newpassword', gen_salt('bf', 12)) \
      WHERE email = 'user@example.com';"

# Check JWT configuration
grep JWT_SECRET .env.production

# Restart authentication service
docker-compose restart backend
```

#### API Authentication Fails

**Symptoms:**

- API returns 401 Unauthorized
- "Invalid token" error messages
- JWT token rejected

**Solutions:**

```bash
# Test API token
curl -H "Authorization: Bearer YOUR_TOKEN" \
  https://api.yourdomain.com/api/v1/users/me

# Generate new API token
docker-compose exec backend python scripts/generate_api_token.py user@example.com

# Check token expiration
echo "YOUR_JWT_TOKEN" | base64 -d | jq '.exp'

# Verify JWT secret matches
docker-compose exec backend python -c "
import os
from core.config import settings
print('JWT Secret configured:', bool(settings.JWT_SECRET_KEY))
"
```

### 2. Campaign Management

#### Campaign Creation Fails

**Symptoms:**

- "Campaign creation failed" error
- Validation errors on campaign form
- API returns 400 Bad Request

**Common Causes and Solutions:**

**Missing Required Fields:**

```json
// Error response
{
  "error": "Validation failed",
  "details": {
    "budget": "Budget is required",
    "platforms": "At least one platform must be selected"
  }
}

// Solution: Ensure all required fields are provided
{
  "name": "Test Campaign",
  "type": "conversion",
  "platforms": ["facebook", "google"],
  "budget": {
    "total": 1000.00,
    "type": "lifetime"
  }
}
```

**Platform API Connection Issues:**

```bash
# Test platform connections
curl -H "Authorization: Bearer $API_KEY" \
  https://api.yourdomain.com/api/v1/platforms/facebook/accounts

# Check platform credentials in .env
grep FACEBOOK_APP_ID .env.production
grep GOOGLE_ADS_DEVELOPER_TOKEN .env.production

# Restart platform services
docker-compose restart backend celery-worker
```

#### Campaign Performance Not Updating

**Symptoms:**

- Metrics show zero or outdated data
- Dashboard charts not loading
- Performance API returns empty results

**Solutions:**

```bash
# Check data sync status
curl -H "Authorization: Bearer $API_KEY" \
  https://api.yourdomain.com/api/v1/campaigns/CAMPAIGN_ID/sync-status

# Trigger manual sync
curl -X POST -H "Authorization: Bearer $API_KEY" \
  https://api.yourdomain.com/api/v1/campaigns/CAMPAIGN_ID/sync

# Check Celery worker logs
docker-compose logs celery-worker | grep -i "sync\|error"

# Restart background workers
docker-compose restart celery-worker celery-beat
```

### 3. AI Agent Issues

#### AI Agents Not Responding

**Symptoms:**

- AI tasks stuck in "pending" status
- Agent dashboard shows agents as "inactive"
- Content generation requests timeout

**Diagnostic Steps:**

```bash
# Check agent status
curl -H "Authorization: Bearer $API_KEY" \
  https://api.yourdomain.com/api/v1/ai-agents

# View agent logs
docker-compose logs ai-dashboard | grep -i "agent\|error"

# Check OpenAI API connectivity
curl -H "Authorization: Bearer $OPENAI_API_KEY" \
  https://api.openai.com/v1/models

# Check Redis connection (agents use Redis for communication)
docker exec hodos-redis redis-cli ping
```

**Solutions:**

```bash
# Restart AI services
docker-compose restart ai-dashboard celery-worker

# Check OpenAI API key
grep OPENAI_API_KEY .env.production

# Clear stuck tasks
docker exec hodos-redis redis-cli FLUSHDB

# Check agent resource usage
docker stats hodos-ai-dashboard
```

#### AI Content Generation Fails

**Symptoms:**

- "Content generation failed" errors
- Poor quality generated content
- API quota exceeded messages

**Solutions:**

```bash
# Check OpenAI usage
curl -H "Authorization: Bearer $OPENAI_API_KEY" \
  https://api.openai.com/v1/usage

# Test content generation directly
curl -X POST -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "platform": "facebook",
    "product_info": {"name": "Test Product"},
    "variations": 1
  }' \
  https://api.yourdomain.com/api/v1/ai-content/generate/ad-copy

# Check content generation logs
docker-compose logs backend | grep -i "content\|openai"

# Update OpenAI configuration
# Edit .env.production:
# OPENAI_MODEL=gpt-3.5-turbo  # Use cheaper model if quota issues
# OPENAI_MAX_TOKENS=1000      # Reduce token usage
```

### 4. Platform Integration Issues

#### Facebook Ads Connection Problems

**Symptoms:**

- "Facebook connection failed" errors
- Unable to fetch ad accounts
- Campaign creation fails on Facebook

**Solutions:**

```bash
# Test Facebook API connectivity
curl "https://graph.facebook.com/v18.0/me?access_token=$FB_ACCESS_TOKEN"

# Check Facebook app configuration
echo "App ID: $FACEBOOK_APP_ID"
echo "App Secret: ${FACEBOOK_APP_SECRET:0:10}..."

# Test ad account access
curl "https://graph.facebook.com/v18.0/act_$AD_ACCOUNT_ID?access_token=$FB_ACCESS_TOKEN"

# Refresh Facebook tokens
# Go to https://developers.facebook.com/tools/debug/accesstoken/
# Generate new long-lived token

# Update token in database
docker exec -it hodos-postgres psql -U hodos_user -d hodos_production \
  -c "UPDATE platform_accounts SET access_token = 'new_token' WHERE platform = 'facebook';"
```

#### Google Ads API Errors

**Symptoms:**

- "Invalid developer token" errors
- "Customer not found" messages
- Authentication failures

**Solutions:**

```bash
# Verify Google Ads API access
# Check developer token status at:
# https://ads.google.com/aw/apicenter

# Test API connectivity
python -c "
from google.ads.googleads.client import GoogleAdsClient
client = GoogleAdsClient.load_from_env()
print('Client initialized successfully')
"

# Check customer ID format
echo $GOOGLE_ADS_CUSTOMER_ID  # Should be format: 123-456-7890

# Update Google Ads configuration
# Ensure these are set in .env.production:
# GOOGLE_ADS_DEVELOPER_TOKEN=your-token
# GOOGLE_ADS_CUSTOMER_ID=123-456-7890
# GOOGLE_CLIENT_ID=your-client-id
# GOOGLE_CLIENT_SECRET=your-client-secret
```

### 5. Performance Issues

#### Slow Dashboard Loading

**Symptoms:**

- Dashboard takes >10 seconds to load
- Timeout errors in browser console
- High server response times

**Diagnostic Commands:**

```bash
# Check API response times
curl -w "@curl-format.txt" -o /dev/null \
  -H "Authorization: Bearer $API_KEY" \
  https://api.yourdomain.com/api/v1/campaigns

# Monitor system resources
htop
iotop
docker stats

# Check database performance
docker exec hodos-postgres pg_stat_activity

# Analyze slow queries
docker exec hodos-postgres pg_stat_statements
```

**Solutions:**

```bash
# Clear Redis cache
docker exec hodos-redis redis-cli FLUSHDB

# Restart services
docker-compose restart

# Optimize database
docker exec hodos-postgres psql -U hodos_user -d hodos_production \
  -c "VACUUM ANALYZE;"

# Check for memory leaks
docker stats --no-stream

# Scale up if needed
docker-compose up -d --scale backend=3 --scale celery-worker=3
```

#### High Memory Usage

**Symptoms:**

- System running out of memory
- Docker containers being killed
- "Out of memory" errors in logs

**Solutions:**

```bash
# Check memory usage by container
docker stats --no-stream

# Find memory-intensive processes
docker exec CONTAINER_ID ps aux --sort=-%mem | head

# Set memory limits
# Add to docker-compose.yml:
deploy:
  resources:
    limits:
      memory: 2G
    reservations:
      memory: 1G

# Clear unnecessary data
docker system prune -a
docker volume prune

# Restart services with memory limits
docker-compose down
docker-compose up -d
```

### 6. Database Issues

#### Database Connection Failures

**Symptoms:**

- "Database connection failed" errors
- API returns 500 internal server errors
- Application won't start

**Solutions:**

```bash
# Check PostgreSQL status
docker-compose ps postgres

# Test connection manually
docker exec -it hodos-postgres psql -U hodos_user -d hodos_production

# Check connection string
echo $DATABASE_URL

# View PostgreSQL logs
docker-compose logs postgres

# Reset database connections
docker-compose restart postgres
sleep 10
docker-compose restart backend

# Check database disk space
docker exec hodos-postgres df -h
```

#### Database Migrations Fail

**Symptoms:**

- "Migration failed" errors during startup
- Database schema out of sync
- Application fails to start

**Solutions:**

```bash
# Check current migration status
docker-compose exec backend alembic current

# List available migrations
docker-compose exec backend alembic history

# Run migrations manually
docker-compose exec backend alembic upgrade head

# Reset migrations (CAUTION: Only in development)
docker-compose exec backend alembic stamp head

# Check for migration conflicts
docker-compose exec backend alembic branches
```

#### Database Performance Issues

**Symptoms:**

- Slow query responses
- High database CPU usage
- Timeout errors

**Solutions:**

```bash
# Check slow queries
docker exec hodos-postgres psql -U hodos_user -d hodos_production \
  -c "SELECT query, mean_time, calls FROM pg_stat_statements 
      ORDER BY mean_time DESC LIMIT 10;"

# Update table statistics
docker exec hodos-postgres psql -U hodos_user -d hodos_production \
  -c "ANALYZE;"

# Reindex tables
docker exec hodos-postgres psql -U hodos_user -d hodos_production \
  -c "REINDEX DATABASE hodos_production;"

# Check database connections
docker exec hodos-postgres psql -U hodos_user -d hodos_production \
  -c "SELECT count(*) FROM pg_stat_activity;"
```

### 7. SSL and Security Issues

#### SSL Certificate Problems

**Symptoms:**

- Browser shows "Not secure" warning
- SSL certificate expired errors
- Mixed content warnings

**Solutions:**

```bash
# Check certificate status
openssl x509 -in /etc/letsencrypt/live/yourdomain.com/cert.pem -noout -dates

# Test SSL configuration
curl -I https://yourdomain.com

# Renew Let's Encrypt certificate
certbot renew --dry-run
certbot renew

# Check Nginx SSL configuration
nginx -t

# Update certificate in Docker
docker-compose restart nginx

# Generate new self-signed cert (development)
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout nginx/ssl/key.pem -out nginx/ssl/cert.pem
```

#### CORS Errors

**Symptoms:**

- Browser console shows CORS errors
- API requests blocked by browser
- "Access-Control-Allow-Origin" errors

**Solutions:**

```bash
# Check CORS configuration
grep CORS_ORIGINS .env.production

# Update CORS settings
# Edit .env.production:
CORS_ORIGINS="https://yourdomain.com,https://www.yourdomain.com"

# Test CORS headers
curl -H "Origin: https://yourdomain.com" \
  -H "Access-Control-Request-Method: POST" \
  -X OPTIONS \
  https://api.yourdomain.com/api/v1/campaigns

# Restart backend
docker-compose restart backend
```

### 8. Deployment Issues

#### Docker Container Won't Start

**Symptoms:**

- Container exits immediately
- "Container failed to start" errors
- Service shows "Exited (1)" status

**Solutions:**

```bash
# Check container logs
docker-compose logs [service-name]

# Run container interactively
docker-compose run --rm backend bash

# Check environment variables
docker-compose exec backend env | grep -E "(DATABASE|REDIS|OPENAI)"

# Validate Docker compose file
docker-compose config

# Check disk space
df -h

# Rebuild containers
docker-compose build --no-cache
docker-compose up -d
```

#### Port Conflicts

**Symptoms:**

- "Port already in use" errors
- Services can't bind to ports
- Connection refused errors

**Solutions:**

```bash
# Check what's using ports
sudo netstat -tlnp | grep -E "(80|443|5432|6379|8001)"
sudo lsof -i :8001

# Kill conflicting processes
sudo kill -9 PID

# Change ports in docker-compose.yml
# Example: Change port 8001 to 8002
ports:
  - "8002:8001"

# Update environment variables
echo "API_URL=https://api.yourdomain.com:8002" >> .env.production
```

### 9. Monitoring and Logging

#### Logs Not Appearing

**Symptoms:**

- No logs in dashboard
- Log files empty
- Missing error information

**Solutions:**

```bash
# Check logging configuration
grep LOG_LEVEL .env.production

# View logs directly
docker-compose logs -f [service]

# Check log file permissions
docker exec backend ls -la logs/

# Increase log level
# Edit .env.production:
LOG_LEVEL=DEBUG

# Restart services
docker-compose restart

# Test logging
docker-compose exec backend python -c "
import logging
logging.getLogger().info('Test log message')
"
```

#### Monitoring Alerts Not Working

**Symptoms:**

- No alerts received
- Metrics not collected
- Dashboards show no data

**Solutions:**

```bash
# Check Prometheus targets
curl http://localhost:9090/api/v1/targets

# Test metrics endpoint
curl http://localhost:8001/metrics

# Check Grafana data sources
curl -u admin:password http://localhost:3001/api/datasources

# Restart monitoring stack
docker-compose -f docker-compose.monitoring.yml restart

# Check alert rules
curl http://localhost:9090/api/v1/rules
```

## Error Code Reference

### HTTP Status Codes

| Code | Meaning | Common Causes | Solutions |
|------|---------|---------------|-----------|
| 400 | Bad Request | Invalid JSON, missing fields | Validate request data |
| 401 | Unauthorized | Invalid/expired token | Refresh authentication |
| 403 | Forbidden | Insufficient permissions | Check user role |
| 404 | Not Found | Resource doesn't exist | Verify resource ID |
| 429 | Too Many Requests | Rate limit exceeded | Implement backoff |
| 500 | Internal Server Error | Server-side error | Check logs |
| 503 | Service Unavailable | Service down | Check service status |

### Application Error Codes

| Code | Description | Solution |
|------|-------------|----------|
| `CAMPAIGN_CREATE_FAILED` | Campaign creation error | Check platform creds |
| `AI_GENERATION_FAILED` | Content generation error | Verify OpenAI API key |
| `PLATFORM_CONNECTION_ERROR` | Platform API error | Refresh platform tokens |
| `DATABASE_CONNECTION_ERROR` | Database unavailable | Check database status |
| `INSUFFICIENT_CREDITS` | Account credits depleted | Add credits or upgrade |

## Performance Optimization

### Database Optimization

```sql
-- Add indexes for common queries
CREATE INDEX CONCURRENTLY idx_campaigns_workspace_status 
  ON campaigns(workspace_id, status);
CREATE INDEX CONCURRENTLY idx_analytics_events_campaign_date 
  ON analytics_events(campaign_id, occurred_at);

-- Update table statistics
ANALYZE campaigns;
ANALYZE analytics_events;

-- Check for unused indexes
SELECT schemaname, tablename, attname, n_distinct, correlation
FROM pg_stats WHERE tablename IN ('campaigns', 'analytics_events');
```

### Cache Optimization

```bash
# Clear all caches
docker exec hodos-redis redis-cli FLUSHALL

# Set optimal Redis configuration
docker exec hodos-redis redis-cli CONFIG SET maxmemory-policy allkeys-lru
docker exec hodos-redis redis-cli CONFIG SET maxmemory 1gb

# Monitor cache hit rates
docker exec hodos-redis redis-cli INFO stats | grep hit_rate
```

### Application Optimization

```bash
# Enable production optimizations
# Edit .env.production:
DEBUG=false
ENABLE_METRICS=true
CACHE_TIMEOUT=3600

# Scale workers based on CPU cores
docker-compose up -d --scale celery-worker=4

# Use connection pooling
# DATABASE_POOL_SIZE=20
# DATABASE_MAX_OVERFLOW=30
```

## Getting Help

### Before Contacting Support

1. **Check this troubleshooting guide**
2. **Run diagnostic commands** listed above
3. **Collect logs** from relevant services
4. **Note error messages** and timestamps
5. **Document steps to reproduce** the issue

### Information to Include

When contacting support, include:

- **Platform version**: Check `/api/v1/health` endpoint
- **Environment**: Development, staging, or production
- **Error messages**: Full error text and stack traces
- **Browser/client information**: If frontend issue
- **Recent changes**: Any configuration or code changes
- **System information**: OS, Docker version, available resources

### Support Channels

- **Documentation**: <https://docs.hodos.marketing>
- **Community Forum**: <https://community.hodos.marketing>
- **Email Support**: <support@hodos.marketing>
- **Enterprise Support**: <enterprise@hodos.marketing>
- **Emergency Support**: +1-555-HODOS-911 (Enterprise customers)

### Escalation Process

1. **Level 1**: Community forum and documentation
2. **Level 2**: Email support with detailed information
3. **Level 3**: Emergency support for production issues
4. **Level 4**: Engineering escalation for critical bugs

---

This troubleshooting guide covers the most common issues with HODOS Marketing.
Keep it bookmarked for quick reference during problem resolution.
