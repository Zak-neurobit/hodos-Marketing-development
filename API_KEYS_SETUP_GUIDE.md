# HODOS Marketing Platform - API Keys & SSL Setup Guide

**Last Updated: January 2025**

<div align="center">
  <img src="assets/logos/hodos-logo-transparent.png" alt="HODOS Marketing" width="200"/>
  
  # Complete API Keys & SSL Configuration
  ### Production Environment Setup Guide
</div>

## 🔑 Required API Keys

Below are all the API keys you need to configure in your `.env.production` file for full platform functionality:

### 1. **OpenAI API Key** (CRITICAL - Required for AI features)
```bash
OPENAI_API_KEY="sk-..."
```
- **Get it from**: https://platform.openai.com/api-keys
- **Usage**: AI content generation, GPT-4 Turbo, DALL-E 3
- **Cost**: Pay-as-you-go, ~$0.01-0.03 per request
- **Required for**: Ad copy generation, image creation, AI agents

### 2. **Stripe Payment Processing** (Required for billing)
```bash
STRIPE_SECRET_KEY="sk_live_..."
STRIPE_PUBLISHABLE_KEY="pk_live_..."
STRIPE_WEBHOOK_SECRET="whsec_..."
```
- **Get it from**: https://dashboard.stripe.com/apikeys
- **Usage**: Subscription billing, payment processing
- **Cost**: 2.9% + $0.30 per transaction
- **Webhook Setup**: 
  1. Go to Stripe Dashboard → Webhooks
  2. Add endpoint: `https://your-domain.com/api/v1/billing/webhooks/stripe`
  3. Copy the signing secret

### 3. **SendGrid Email Service** (Required for email features)
```bash
SENDGRID_API_KEY="SG...."
```
- **Get it from**: https://app.sendgrid.com/settings/api_keys
- **Usage**: Transactional emails, marketing campaigns
- **Cost**: Free up to 100 emails/day, then $19.95/month
- **Setup**: Create API key with "Mail Send" permission

### 4. **Facebook/Meta Ads API**
```bash
FACEBOOK_APP_ID="123456789"
FACEBOOK_APP_SECRET="abc123..."
```
- **Get it from**: https://developers.facebook.com/apps
- **Setup Process**:
  1. Create new app at Facebook Developers
  2. Add "Marketing API" product
  3. Generate access token with `ads_management` permission
  4. Get App ID and App Secret from Settings → Basic

### 5. **Google Ads API**
```bash
GOOGLE_ADS_DEVELOPER_TOKEN="..."
GOOGLE_ADS_CLIENT_ID="..."
GOOGLE_ADS_CLIENT_SECRET="..."
GOOGLE_ADS_REFRESH_TOKEN="..."
GOOGLE_ADS_LOGIN_CUSTOMER_ID="123-456-7890"
```
- **Get it from**: https://ads.google.com/home/tools/manager-accounts/
- **Setup Process**:
  1. Apply for developer token (may take 24-48 hours)
  2. Create OAuth2 credentials in Google Cloud Console
  3. Use provided script to generate refresh token:
     ```bash
     python backend/scripts/google_ads_auth.py
     ```

### 6. **TikTok Ads API**
```bash
TIKTOK_APP_ID="..."
TIKTOK_APP_SECRET="..."
```
- **Get it from**: https://ads.tiktok.com/marketing_api/
- **Requirements**: Business account with ads access
- **Approval**: May take 5-7 business days

### 7. **LinkedIn Marketing API**
```bash
LINKEDIN_CLIENT_ID="..."
LINKEDIN_CLIENT_SECRET="..."
```
- **Get it from**: https://www.linkedin.com/developers/apps
- **Products Required**: Marketing Developer Platform
- **Permissions**: r_ads, w_ads, r_ads_reporting

### 8. **GoHighLevel Integration**
```bash
GHL_API_KEY="..."
GHL_LOCATION_ID="..."
```
- **Get it from**: GoHighLevel Settings → API Keys
- **Location ID**: Found in Business Profile → Location Settings

### 9. **AWS S3 Storage** (Required for file uploads)
```bash
AWS_ACCESS_KEY_ID="AKIA..."
AWS_SECRET_ACCESS_KEY="..."
AWS_REGION="us-east-1"
S3_BUCKET_NAME="hodos-production"
```
- **Get it from**: AWS Console → IAM → Access Keys
- **Required Permissions**: S3 full access to specified bucket
- **Bucket Setup**:
  ```bash
  aws s3 mb s3://hodos-production
  aws s3api put-bucket-cors --bucket hodos-production --cors-configuration file://s3-cors.json
  ```

### 10. **SSO Providers** (Optional)
```bash
# Google OAuth
GOOGLE_CLIENT_ID="..."
GOOGLE_CLIENT_SECRET="..."

# Microsoft OAuth
MICROSOFT_CLIENT_ID="..."
MICROSOFT_CLIENT_SECRET="..."
```
- **Google**: https://console.cloud.google.com/apis/credentials
- **Microsoft**: https://portal.azure.com/#blade/Microsoft_AAD_RegisteredApps

### 11. **Monitoring** (Highly Recommended)
```bash
SENTRY_DSN="https://...@sentry.io/..."
```
- **Get it from**: https://sentry.io → Create Project → DSN
- **Purpose**: Error tracking and performance monitoring

## 🔐 SSL Certificate Configuration

### Option 1: Let's Encrypt (Free SSL) - Recommended

1. **Install Certbot**:
   ```bash
   # Ubuntu/Debian
   sudo apt-get update
   sudo apt-get install certbot
   
   # macOS
   brew install certbot
   ```

2. **Generate Certificate**:
   ```bash
   # Stop nginx temporarily
   docker-compose -f docker-compose.production.yml stop nginx
   
   # Generate certificate
   sudo certbot certonly --standalone -d hodos.ai -d app.hodos.ai -d api.hodos.ai
   
   # Certificates will be saved to:
   # /etc/letsencrypt/live/hodos.ai/fullchain.pem
   # /etc/letsencrypt/live/hodos.ai/privkey.pem
   ```

3. **Copy Certificates to Project**:
   ```bash
   # Create SSL directory
   mkdir -p nginx/ssl
   
   # Copy certificates
   sudo cp /etc/letsencrypt/live/hodos.ai/fullchain.pem nginx/ssl/cert.pem
   sudo cp /etc/letsencrypt/live/hodos.ai/privkey.pem nginx/ssl/key.pem
   
   # Set permissions
   chmod 644 nginx/ssl/cert.pem
   chmod 600 nginx/ssl/key.pem
   ```

4. **Update Nginx Configuration**:
   ```bash
   # Edit nginx/conf.d/default.conf
   # Uncomment the SSL configuration section (lines 88-134)
   ```

5. **Auto-Renewal Setup**:
   ```bash
   # Add to crontab
   sudo crontab -e
   
   # Add this line for auto-renewal
   0 2 * * * /usr/bin/certbot renew --quiet --post-hook "cd /path/to/hodos && ./deploy.sh restart nginx"
   ```

### Option 2: Commercial SSL Certificate

1. **Purchase SSL Certificate** from providers like:
   - DigiCert
   - Comodo
   - GoDaddy
   - Namecheap

2. **Generate CSR**:
   ```bash
   openssl req -new -newkey rsa:2048 -nodes -keyout nginx/ssl/key.pem -out nginx/ssl/csr.pem \
     -subj "/C=US/ST=State/L=City/O=HODOS Marketing/CN=hodos.ai"
   ```

3. **Submit CSR** to certificate provider and download certificates

4. **Install Certificate**:
   ```bash
   # Combine certificates
   cat your_domain.crt intermediate.crt root.crt > nginx/ssl/cert.pem
   
   # Ensure private key is in place
   # nginx/ssl/key.pem (from CSR generation)
   ```

### Option 3: Self-Signed Certificate (Development Only)

```bash
# Generate self-signed certificate
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout nginx/ssl/key.pem \
  -out nginx/ssl/cert.pem \
  -subj "/C=US/ST=State/L=City/O=HODOS Marketing/CN=localhost"
```

## 📝 Quick Setup Script

Create a file `setup-production.sh`:

```bash
#!/bin/bash

echo "HODOS Marketing Production Setup"
echo "================================"

# Check if .env.production exists
if [ ! -f .env.production ]; then
    echo "Error: .env.production not found!"
    exit 1
fi

# Function to update env variable
update_env() {
    local key=$1
    local value=$2
    sed -i.bak "s|^${key}=.*|${key}=\"${value}\"|" .env.production
}

# Prompt for API keys
echo ""
echo "Enter your API keys (press Enter to skip):"
echo ""

read -p "OpenAI API Key (sk-...): " openai_key
[ ! -z "$openai_key" ] && update_env "OPENAI_API_KEY" "$openai_key"

read -p "Stripe Secret Key (sk_live_...): " stripe_secret
[ ! -z "$stripe_secret" ] && update_env "STRIPE_SECRET_KEY" "$stripe_secret"

read -p "Stripe Publishable Key (pk_live_...): " stripe_pub
[ ! -z "$stripe_pub" ] && update_env "STRIPE_PUBLISHABLE_KEY" "$stripe_pub"

read -p "SendGrid API Key (SG...): " sendgrid_key
[ ! -z "$sendgrid_key" ] && update_env "SENDGRID_API_KEY" "$sendgrid_key"

# SSL Setup
echo ""
echo "SSL Certificate Setup"
echo "1) Let's Encrypt (Free)"
echo "2) Commercial Certificate"
echo "3) Self-Signed (Dev Only)"
echo "4) Skip SSL Setup"
read -p "Choose option (1-4): " ssl_option

case $ssl_option in
    1)
        read -p "Enter your domain (e.g., hodos.ai): " domain
        echo "Run these commands:"
        echo "sudo certbot certonly --standalone -d $domain -d app.$domain -d api.$domain"
        echo "Then copy certificates to nginx/ssl/"
        ;;
    2)
        echo "Place your certificate files in:"
        echo "  nginx/ssl/cert.pem (certificate chain)"
        echo "  nginx/ssl/key.pem (private key)"
        ;;
    3)
        echo "Generating self-signed certificate..."
        mkdir -p nginx/ssl
        openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
            -keyout nginx/ssl/key.pem \
            -out nginx/ssl/cert.pem \
            -subj "/C=US/ST=State/L=City/O=HODOS Marketing/CN=localhost"
        echo "Self-signed certificate created!"
        ;;
esac

echo ""
echo "Setup complete! Run './deploy.sh deploy' to start the platform."
```

Make it executable:
```bash
chmod +x setup-production.sh
./setup-production.sh
```

## 🚀 Final Deployment Steps

1. **Run the setup script** to configure API keys
2. **Configure SSL certificates** using one of the options above
3. **Update domain settings** in `.env.production`:
   ```bash
   APP_DOMAIN="your-domain.com"
   CORS_ORIGINS="https://your-domain.com,https://app.your-domain.com"
   ```
4. **Deploy the platform**:
   ```bash
   ./deploy.sh deploy
   ```

## 📊 API Key Priority

### Must Have (Platform Won't Work Without):
1. **OpenAI API Key** - Core AI functionality
2. **Database passwords** - Already configured

### Should Have (Major Features):
1. **Stripe** - Payment processing
2. **SendGrid** - Email functionality
3. **AWS S3** - File uploads

### Nice to Have (Platform-Specific):
1. **Facebook/Meta Ads** - Facebook campaign management
2. **Google Ads** - Google campaign management
3. **TikTok Ads** - TikTok campaign management
4. **LinkedIn** - LinkedIn campaign management
5. **GoHighLevel** - CRM integration

### Optional:
1. **SSO Providers** - Enterprise login options
2. **Sentry** - Error monitoring
3. **Slack** - Team notifications

## 🔒 Security Notes

- Keep your `.env.production` file secure and never commit it to version control
- Use strong, unique API keys for production
- Rotate API keys regularly (every 90 days recommended)
- Monitor API usage in each platform's dashboard
- Set up API key restrictions where possible (IP restrictions, referrer restrictions)

---

For support with API key setup: support@hodos.marketing