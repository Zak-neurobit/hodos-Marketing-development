# 🔐 SSL Setup Complete - HODOS Marketing

## ✅ What's Been Set Up

### 1. **Development SSL (Self-Signed)**
- ✓ Self-signed certificate generated: `nginx/ssl/dev-cert.pem`
- ✓ Private key created: `nginx/ssl/dev-key.pem`
- ✓ DH parameters generated: `nginx/ssl/dhparam.pem`
- ✓ Nginx config ready: `nginx/conf.d/ssl-dev.conf`

### 2. **Production SSL (Let's Encrypt)**
- ✓ Setup script ready: `letsencrypt-setup.sh`
- ✓ Nginx config ready: `nginx/conf.d/ssl-production.conf`
- ✓ Auto-renewal will be configured during setup

## 🚀 Quick Start Commands

### For Development (Immediate Use):
```bash
# 1. Enable SSL for development
mv nginx/conf.d/default.conf nginx/conf.d/default.conf.backup
cp nginx/conf.d/ssl-dev.conf nginx/conf.d/default.conf

# 2. Start with SSL
./deploy.sh restart

# 3. Access via HTTPS (accept self-signed cert warning)
https://localhost
```

### For Production:
```bash
# 1. Ensure your domain points to this server
# 2. Run Let's Encrypt setup
sudo ./letsencrypt-setup.sh

# 3. Enable production SSL
mv nginx/conf.d/default.conf nginx/conf.d/default.conf.backup
cp nginx/conf.d/ssl-production.conf nginx/conf.d/default.conf

# 4. Update .env.production
APP_DOMAIN="hodos.ai"
CORS_ORIGINS="https://hodos.ai,https://www.hodos.ai,https://app.hodos.ai,https://api.hodos.ai"

# 5. Deploy with SSL
./deploy.sh restart
```

## 📁 File Structure Created

```
nginx/
├── ssl/
│   ├── dev-cert.pem      # Self-signed certificate
│   ├── dev-key.pem       # Private key for dev
│   ├── dhparam.pem       # DH parameters
│   └── .gitkeep          # Git placeholder
├── conf.d/
│   ├── default.conf      # Original non-SSL config
│   ├── ssl-dev.conf      # Development SSL config
│   └── ssl-production.conf # Production SSL config
```

## 🔒 Security Features Enabled

- **TLS 1.2 & 1.3** only (no older protocols)
- **Strong cipher suites** (ECDHE, no weak ciphers)
- **HSTS headers** (forces HTTPS)
- **DH parameters** (2048-bit)
- **Session caching** (improved performance)
- **OCSP stapling** (faster certificate validation)
- **Security headers** (X-Frame-Options, CSP, etc.)

## 🧪 Testing SSL

```bash
# Test development SSL
./test-ssl.sh

# Test production SSL
./test-ssl.sh production

# Manual certificate check
openssl x509 -in nginx/ssl/dev-cert.pem -text -noout
```

## 📝 Environment Variables to Update

Add to `.env.production`:
```bash
# For production domains
APP_DOMAIN="hodos.ai"
CORS_ORIGINS="https://hodos.ai,https://www.hodos.ai,https://app.hodos.ai,https://api.hodos.ai"
FRONTEND_URL="https://app.hodos.ai"
API_URL="https://api.hodos.ai"

# For development
# APP_DOMAIN="localhost"
# CORS_ORIGINS="https://localhost"
```

## 🔄 Certificate Renewal (Production)

Let's Encrypt certificates expire every 90 days. Auto-renewal is set up via:
- Cron job runs daily at 2 AM
- Automatically renews if < 30 days left
- Restarts nginx after renewal

Manual renewal:
```bash
sudo certbot renew
docker-compose -f docker-compose.production.yml restart nginx
```

## 🚨 Troubleshooting

**Browser shows security warning for dev cert?**
- This is normal for self-signed certificates
- Click "Advanced" → "Proceed to localhost"

**Let's Encrypt fails?**
- Ensure ports 80/443 are open
- Check DNS points to your server
- Verify domain ownership

**Services not accessible via HTTPS?**
- Check nginx logs: `docker-compose logs nginx`
- Verify certificates exist: `ls -la nginx/ssl/`
- Test nginx config: `docker run --rm -v $(pwd)/nginx:/etc/nginx:ro nginx nginx -t`

## 🎯 You're All Set!

Your HODOS Marketing platform now has both development and production SSL configurations ready to use. The development environment can be used immediately with the self-signed certificate.