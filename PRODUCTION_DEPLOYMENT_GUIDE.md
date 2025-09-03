# HODOS Marketing Platform - Production Deployment Guide

This comprehensive guide covers the complete production deployment setup for the HODOS Marketing Platform with enterprise-grade security, monitoring, and scalability features.

## 📋 Quick Start

```bash
# 1. Copy environment template
cp .env.production.example .env.production

# 2. Configure your production values
nano .env.production

# 3. Make deployment script executable
chmod +x deploy-production.sh

# 4. Run production deployment
./deploy-production.sh
```

## 🏗️ Architecture Overview

The production setup includes:

- **Backend**: FastAPI with Uvicorn (Python)
- **Frontend**: Next.js with Bun (TypeScript/React)
- **Database**: PostgreSQL 16 with optimized configuration
- **Cache**: Redis with persistence and clustering support
- **Queue**: Celery with Redis broker and Flower monitoring
- **Proxy**: Nginx with SSL/TLS, rate limiting, and security headers
- **Monitoring**: Prometheus metrics collection and Grafana dashboards
- **Security**: Comprehensive hardening, secrets management, and backup automation

## 📁 File Structure

```
/
├── docker-compose.production.yml    # Production Docker Compose configuration
├── .env.production.example          # Environment variables template
├── deploy-production.sh             # Automated deployment script
├── nginx/
│   ├── nginx.production.conf        # Production Nginx configuration
│   ├── conf.d/production.conf       # Server-specific configuration
│   ├── ssl/                         # SSL certificates directory
│   └── dhparam/                     # DH parameters for SSL
├── config/
│   ├── postgresql.conf              # PostgreSQL optimization
│   └── redis.conf                   # Redis configuration
├── monitoring/
│   ├── prometheus.yml               # Prometheus configuration
│   └── grafana/                     # Grafana dashboards and config
├── scripts/
│   ├── postgres-backup.sh           # Database backup automation
│   └── system-backup.sh             # System configuration backup
└── /opt/hodos-marketing/            # Production data directory
    ├── data/                        # Persistent data volumes
    ├── logs/                        # Application logs
    ├── backups/                     # Automated backups
    └── uploads/                     # User-uploaded files
```

## 🔧 Configuration Details

### Docker Compose Features

- **Security Hardening**: Read-only containers, no-new-privileges, resource limits
- **Health Checks**: Comprehensive monitoring for all services
- **Logging**: Structured JSON logging with rotation
- **Networking**: Isolated bridge network with proper service communication
- **Volumes**: Persistent data storage with bind mounts for production paths

### Environment Variables

The `.env.production.example` file contains over 150 configuration options including:

- **Core Settings**: Application secrets, JWT tokens, encryption keys
- **Database**: PostgreSQL connection and optimization settings
- **Cache**: Redis configuration and connection pooling
- **AI Services**: OpenAI, LangChain, LangGraph API keys and settings
- **Advertising Platforms**: Facebook, Google Ads, LinkedIn, TikTok, Twitter, Pinterest
- **CRM Integration**: GoHighLevel, HubSpot, Salesforce
- **Email Services**: SendGrid, Amazon SES, SMTP fallback
- **Payment Processing**: Stripe, PayPal configuration
- **Cloud Storage**: AWS S3, Google Cloud Storage
- **Monitoring**: Sentry, Prometheus, Grafana settings
- **Security**: MFA, rate limiting, session configuration
- **SSL/TLS**: Certificate paths and Let's Encrypt settings
- **Feature Flags**: Enable/disable platform features

### Nginx Configuration

Production-ready reverse proxy with:

- **SSL/TLS**: Modern cipher suites, HSTS, OCSP stapling
- **Security Headers**: CSP, XSS protection, frame options
- **Rate Limiting**: API endpoints, authentication, uploads
- **Compression**: Gzip and Brotli for optimal performance
- **Caching**: Static assets, API responses, media files
- **Load Balancing**: Upstream server configuration
- **Admin Protection**: IP-restricted access to monitoring tools
- **Bot Protection**: User-agent filtering and request validation

## 🚀 Deployment Steps

### Prerequisites

1. **Server Requirements**:
   - Ubuntu 20.04+ / CentOS 8+ / Debian 11+
   - 4+ CPU cores, 8GB+ RAM, 100GB+ storage
   - Docker Engine 20.10+
   - Docker Compose 2.0+

2. **Domain Setup**:
   - Point your domain to the server IP
   - Configure DNS A records for www and root domain
   - Optional: Configure CAA records for certificate authority

3. **Firewall Configuration**:
   ```bash
   # Allow essential ports
   ufw allow 22/tcp      # SSH
   ufw allow 80/tcp      # HTTP
   ufw allow 443/tcp     # HTTPS
   ufw enable
   ```

### Step-by-Step Deployment

1. **Clone and Setup**:
   ```bash
   git clone <repository-url>
   cd hodos-marketing
   ```

2. **Configure Environment**:
   ```bash
   cp .env.production.example .env.production
   # Edit .env.production with your actual values
   nano .env.production
   ```

3. **Run Deployment Script**:
   ```bash
   chmod +x deploy-production.sh
   ./deploy-production.sh
   ```

4. **Verify Deployment**:
   ```bash
   docker-compose -f docker-compose.production.yml ps
   curl -k https://localhost/health
   ```

### SSL Certificate Setup

#### Option 1: Let's Encrypt (Recommended)
```bash
# Install certbot
sudo apt-get update
sudo apt-get install certbot python3-certbot-nginx

# Get certificates
sudo certbot certonly --standalone \
  --email admin@yourdomain.com \
  --agree-tos \
  --domains yourdomain.com,www.yourdomain.com

# Copy certificates to nginx directory
sudo cp /etc/letsencrypt/live/yourdomain.com/fullchain.pem nginx/ssl/cert.pem
sudo cp /etc/letsencrypt/live/yourdomain.com/privkey.pem nginx/ssl/private.key

# Set up auto-renewal
echo "0 2 * * 0 certbot renew --quiet --deploy-hook 'docker-compose -f $(pwd)/docker-compose.production.yml restart nginx'" | sudo crontab -
```

#### Option 2: Custom SSL Certificates
```bash
# Copy your certificates to nginx/ssl/
cp your-certificate.pem nginx/ssl/cert.pem
cp your-private-key.key nginx/ssl/private.key
chmod 600 nginx/ssl/*
```

## 🔐 Security Hardening

### Container Security
- **Non-root users**: All containers run as non-privileged users
- **Read-only filesystems**: Containers have minimal write access
- **Resource limits**: CPU and memory constraints prevent resource exhaustion
- **Secret management**: Sensitive data stored in environment variables only

### Network Security
- **Isolated networks**: Services communicate only through defined networks
- **Port binding**: Services bind to localhost only, accessed via Nginx proxy
- **Rate limiting**: Comprehensive request throttling
- **IP whitelisting**: Admin interfaces restricted to authorized IPs

### Application Security
- **Input validation**: All inputs validated and sanitized
- **SQL injection protection**: Parameterized queries only
- **XSS protection**: Content Security Policy and output encoding
- **CSRF protection**: Anti-CSRF tokens for state-changing operations
- **Authentication**: Multi-factor authentication support

## 📊 Monitoring and Alerting

### Prometheus Metrics
- Application performance metrics
- Database connection and query metrics
- Redis cache hit rates and memory usage
- Nginx request rates and response times
- System resource utilization

### Grafana Dashboards
- **Application Overview**: Request rates, response times, error rates
- **Infrastructure**: CPU, memory, disk, network utilization
- **Database**: Connection pools, slow queries, cache performance
- **Security**: Failed login attempts, rate limit violations
- **Business Metrics**: User registrations, campaign performance

### Log Management
- **Structured logging**: JSON format with correlation IDs
- **Log rotation**: Automatic cleanup to prevent disk exhaustion
- **Error tracking**: Integration with Sentry for error aggregation
- **Audit trails**: All administrative actions logged

## 💾 Backup and Recovery

### Automated Backups
- **Database**: Daily PostgreSQL dumps with 30-day retention
- **System configuration**: Weekly backup of all config files
- **File uploads**: Daily backup of user-uploaded content
- **Encrypted storage**: All backups encrypted at rest

### Recovery Procedures
```bash
# Database restore
gunzip -c /opt/hodos-marketing/backups/postgres/backup_YYYYMMDD_HHMMSS.sql.gz | \
  docker-compose -f docker-compose.production.yml exec -T postgres psql -U $POSTGRES_USER -d $POSTGRES_DB

# System configuration restore
tar -xzf /opt/hodos-marketing/backups/system_backup_YYYYMMDD_HHMMSS.tar.gz
```

### Disaster Recovery Plan
1. **Data backup verification**: Regular restore testing
2. **Infrastructure as Code**: All configuration version controlled
3. **Multi-region deployment**: Setup guide for geographic redundancy
4. **Recovery time objectives**: Target RTO < 4 hours, RPO < 1 hour

## 🚦 Health Checks and Monitoring

### Service Health Endpoints
- **Backend**: `/health` - Application and database connectivity
- **Frontend**: `/api/health` - Next.js application status
- **Database**: PostgreSQL `pg_isready` checks
- **Cache**: Redis `PING` commands
- **Queue**: Celery worker inspection

### External Monitoring Integration
```bash
# Add external monitoring checks
curl -f https://your-domain.com/health || alert_system_failure
```

## 🔄 Maintenance and Updates

### Regular Maintenance Tasks
- **Security updates**: Monthly OS and container image updates
- **Certificate renewal**: Automated via Let's Encrypt hooks
- **Log rotation**: Automated cleanup of old log files
- **Backup verification**: Weekly restore testing
- **Performance tuning**: Monthly review of metrics and optimization

### Update Procedures
```bash
# Update application code
git pull origin main

# Rebuild and deploy
./deploy-production.sh --skip-migrations

# Run database migrations (if needed)
docker-compose -f docker-compose.production.yml exec backend alembic upgrade head

# Restart services
docker-compose -f docker-compose.production.yml restart
```

## 🚨 Troubleshooting

### Common Issues and Solutions

#### Service Won't Start
```bash
# Check service logs
docker-compose -f docker-compose.production.yml logs [service-name]

# Check resource usage
docker stats

# Verify environment configuration
docker-compose -f docker-compose.production.yml config
```

#### Database Connection Issues
```bash
# Test database connectivity
docker-compose -f docker-compose.production.yml exec postgres pg_isready

# Check database logs
docker-compose -f docker-compose.production.yml logs postgres

# Verify credentials
grep POSTGRES .env.production
```

#### SSL Certificate Problems
```bash
# Check certificate validity
openssl x509 -in nginx/ssl/cert.pem -text -noout

# Test SSL configuration
docker-compose -f docker-compose.production.yml exec nginx nginx -t

# Check certificate expiration
echo | openssl s_client -servername your-domain.com -connect your-domain.com:443 2>/dev/null | openssl x509 -noout -dates
```

### Performance Optimization

#### Database Performance
- Regular `VACUUM` and `ANALYZE` operations
- Query optimization using `EXPLAIN ANALYZE`
- Connection pooling tuning
- Index maintenance and optimization

#### Application Performance
- Redis cache optimization
- CDN integration for static assets
- Database query optimization
- Code profiling and optimization

## 📞 Support and Maintenance

### System Administration
- **Log locations**: `/opt/hodos-marketing/logs/`
- **Backup locations**: `/opt/hodos-marketing/backups/`
- **Configuration**: Version controlled in Git repository
- **Secrets**: Stored in `.env.production` (never committed)

### Emergency Procedures
1. **Service outage**: Check health endpoints, review logs, restart affected services
2. **Security incident**: Rotate secrets, check audit logs, update security policies
3. **Data corruption**: Restore from backups, verify data integrity
4. **Certificate expiry**: Renew certificates, update configuration

## 📚 Additional Resources

- **Docker Compose Reference**: https://docs.docker.com/compose/
- **Nginx Configuration Guide**: https://nginx.org/en/docs/
- **PostgreSQL Performance Tuning**: https://www.postgresql.org/docs/current/performance-tips.html
- **Redis Configuration**: https://redis.io/topics/config
- **Let's Encrypt Documentation**: https://letsencrypt.org/docs/

## 🏁 Deployment Checklist

- [ ] Server meets minimum requirements (4+ CPU, 8GB+ RAM, 100GB+ storage)
- [ ] Docker and Docker Compose installed and updated
- [ ] Domain DNS configured and propagated
- [ ] Firewall configured (ports 22, 80, 443 open)
- [ ] `.env.production` configured with all required values
- [ ] SSL certificates obtained and installed
- [ ] Deployment script executed successfully
- [ ] All services healthy and responding
- [ ] Monitoring dashboards accessible
- [ ] Backup procedures configured and tested
- [ ] Security headers verified
- [ ] Performance benchmarks established
- [ ] Documentation updated with environment-specific details

---

## Support

For deployment issues or questions:
- Review this documentation thoroughly
- Check service logs for specific error messages
- Verify all environment variables are correctly configured
- Ensure all prerequisites are met
- Test individual components to isolate issues

The HODOS Marketing Platform is now ready for production use with enterprise-grade security, monitoring, and scalability features.