# 📋 Let's Encrypt SSL Setup Commands

Run these commands in your terminal to set up Let's Encrypt SSL:

## Prerequisites

Make sure you have:
1. ✅ A domain pointing to your server's IP address
2. ✅ Ports 80 and 443 open on your firewall
3. ✅ Root/sudo access

## Step 1: Install Certbot (if not installed)

```bash
# For macOS:
brew install certbot

# For Ubuntu/Debian:
sudo apt-get update
sudo apt-get install certbot

# For CentOS/RHEL:
sudo yum install certbot
```

## Step 2: Stop Nginx (to free port 80)

```bash
cd "/Users/williamvasquez/Documents/HODOS Marketing"
docker-compose -f docker-compose.production.yml stop nginx
```

## Step 3: Generate SSL Certificate

Replace `your-domain.com` with your actual domain:

```bash
# For a single domain:
sudo certbot certonly --standalone -d your-domain.com

# For multiple subdomains (recommended):
sudo certbot certonly --standalone \
  -d your-domain.com \
  -d www.your-domain.com \
  -d app.your-domain.com \
  -d api.your-domain.com
```

You'll be prompted for:
- Email address (for renewal notifications)
- Agreement to terms of service (type 'A' to agree)
- Whether to share email with EFF (optional)

## Step 4: Copy Certificates to Project

```bash
# Copy the generated certificates
sudo cp /etc/letsencrypt/live/your-domain.com/fullchain.pem nginx/ssl/cert.pem
sudo cp /etc/letsencrypt/live/your-domain.com/privkey.pem nginx/ssl/key.pem

# Set proper permissions
sudo chown $USER:$USER nginx/ssl/*.pem
chmod 644 nginx/ssl/cert.pem
chmod 600 nginx/ssl/key.pem
```

## Step 5: Switch to Production SSL Config

```bash
# Backup current config
mv nginx/conf.d/default.conf nginx/conf.d/default.conf.dev

# Use production SSL config
cp nginx/conf.d/ssl-production.conf nginx/conf.d/default.conf

# Update the domain in the config
sed -i '' 's/hodos.ai/your-domain.com/g' nginx/conf.d/default.conf
```

## Step 6: Update Environment Variables

Edit `.env.production`:
```bash
APP_DOMAIN="your-domain.com"
CORS_ORIGINS="https://your-domain.com,https://www.your-domain.com,https://app.your-domain.com,https://api.your-domain.com"
FRONTEND_URL="https://app.your-domain.com"
API_URL="https://api.your-domain.com"
```

## Step 7: Start Services with SSL

```bash
./deploy.sh restart
```

## Step 8: Set Up Auto-Renewal

```bash
# Test renewal
sudo certbot renew --dry-run

# Add to crontab for auto-renewal
(crontab -l 2>/dev/null; echo "0 2 * * * /usr/bin/certbot renew --quiet --post-hook 'cd /Users/williamvasquez/Documents/HODOS Marketing && docker-compose -f docker-compose.production.yml restart nginx'") | crontab -
```

## 🧪 Verify SSL

```bash
# Test SSL connection
curl -I https://your-domain.com

# Run SSL test script
./test-ssl.sh production

# Check certificate details
openssl s_client -connect your-domain.com:443 -servername your-domain.com < /dev/null
```

## 🚨 Troubleshooting

**"Connection refused" error?**
- Make sure DNS is pointing to your server
- Check firewall allows ports 80/443
- Ensure no other service is using these ports

**"Unauthorized" error?**
- Domain must be publicly accessible
- DNS must be properly configured

**Certificate not working?**
- Check nginx logs: `docker-compose -f docker-compose.production.yml logs nginx`
- Verify files exist: `ls -la nginx/ssl/`

## 📝 Quick Example for hodos.ai

If your domain is `hodos.ai`, here's the exact sequence:

```bash
# 1. Stop nginx
docker-compose -f docker-compose.production.yml stop nginx

# 2. Generate certificate
sudo certbot certonly --standalone \
  -d hodos.ai \
  -d www.hodos.ai \
  -d app.hodos.ai \
  -d api.hodos.ai \
  --email admin@hodos.ai

# 3. Copy certificates
sudo cp /etc/letsencrypt/live/hodos.ai/fullchain.pem nginx/ssl/cert.pem
sudo cp /etc/letsencrypt/live/hodos.ai/privkey.pem nginx/ssl/key.pem
sudo chown $USER:$USER nginx/ssl/*.pem
chmod 644 nginx/ssl/cert.pem
chmod 600 nginx/ssl/key.pem

# 4. Use production config
mv nginx/conf.d/default.conf nginx/conf.d/default.conf.dev
cp nginx/conf.d/ssl-production.conf nginx/conf.d/default.conf

# 5. Start with SSL
./deploy.sh restart
```

Your site will then be accessible at https://hodos.ai with a valid SSL certificate!