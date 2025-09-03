claude
# 🚀 HODOS Marketing Platform - EC2 Deployment Instructions

## Prerequisites Completed ✅
- [x] Fixed Python dependency conflicts
- [x] Created shell-safe passwords (no special characters)
- [x] Added SMTP configuration
- [x] Fixed environment variable issues
- [x] Created deployment scripts

## Current Status
All configuration files and deployment scripts are ready. The platform is configured with:
- **PostgreSQL Password**: `XdoWSpfpyZHtWotY9EzmsmrnibaKLu7P`
- **Redis Password**: `rCV879kIqGUE2bAfVcU6IgEN2hsO79GT`
- **SMTP Port**: `587` (configured)
- **All environment variables**: Set in `.env` and `.env.production`

## Manual Deployment Steps

### Step 1: Upload Files to EC2
If you have your SSH key file (e.g., `your-key.pem`), run:

```bash
# Set your SSH key
SSH_KEY_PATH="/path/to/your-key.pem"

# Upload using rsync with SSH key
rsync -avz -e "ssh -i $SSH_KEY_PATH" \
    --exclude 'node_modules' \
    --exclude '.next' \
    --exclude '__pycache__' \
    --exclude '*.pyc' \
    --exclude '.git' \
    --exclude 'venv' \
    backend frontend docker-compose.production.yml \
    .env.production .env deploy-ec2.sh nginx \
    ubuntu@18.222.124.178:/home/ubuntu/hodos-marketing/
```

Or use SCP:
```bash
# Create directory on server
ssh -i $SSH_KEY_PATH ubuntu@18.222.124.178 "mkdir -p /home/ubuntu/hodos-marketing"

# Upload files
scp -i $SSH_KEY_PATH -r backend frontend docker-compose.production.yml .env.production .env deploy-ec2.sh nginx ubuntu@18.222.124.178:/home/ubuntu/hodos-marketing/
```

### Step 2: SSH into EC2 Server
```bash
ssh -i $SSH_KEY_PATH ubuntu@18.222.124.178
```

### Step 3: Run Deployment
Once connected to the EC2 server:

```bash
# Navigate to project directory
cd /home/ubuntu/hodos-marketing

# Make deployment script executable
chmod +x deploy-ec2.sh

# Run deployment
./deploy-ec2.sh
```

### Step 4: Monitor Deployment
The deployment script will:
1. Stop any existing services
2. Build Docker images
3. Start PostgreSQL and Redis
4. Start Backend API
5. Run database migrations
6. Start Frontend and workers
7. Start Nginx reverse proxy
8. Verify all services

### Step 5: Access the Platform
Once deployment completes:

- **Main Application**: http://18.222.124.178
- **API Direct Access**: http://18.222.124.178:8001
- **Frontend Direct**: http://18.222.124.178:3000

**Default Admin Credentials**:
- Email: `admin@hodos.marketing`
- Password: `Admin123!`

## Quick One-Line Deployment
If you want to deploy everything in one command (requires SSH key):

```bash
# Set your SSH key path
SSH_KEY_PATH="/path/to/your-key.pem"

# Upload and deploy in one command
rsync -avz -e "ssh -i $SSH_KEY_PATH" --exclude 'node_modules' --exclude '.next' backend frontend docker-compose.production.yml .env.production .env deploy-ec2.sh nginx ubuntu@18.222.124.178:/home/ubuntu/hodos-marketing/ && \
ssh -i $SSH_KEY_PATH ubuntu@18.222.124.178 'cd /home/ubuntu/hodos-marketing && chmod +x deploy-ec2.sh && ./deploy-ec2.sh'
```

## Troubleshooting

### If Backend Fails to Start
Check logs:
```bash
docker-compose -f docker-compose.production.yml logs backend
```

### If Database Connection Fails
Verify PostgreSQL is running:
```bash
docker-compose -f docker-compose.production.yml ps postgres
docker-compose -f docker-compose.production.yml logs postgres
```

### If Redis Fails
Check Redis status:
```bash
docker-compose -f docker-compose.production.yml ps redis
docker-compose -f docker-compose.production.yml logs redis
```

### View All Service Logs
```bash
docker-compose -f docker-compose.production.yml logs -f
```

### Restart Services
```bash
docker-compose -f docker-compose.production.yml restart
```

### Complete Reset
```bash
docker-compose -f docker-compose.production.yml down --volumes
./deploy-ec2.sh
```

## Post-Deployment Configuration

### 1. Add OpenAI API Key
Edit `.env.production` on the server:
```bash
nano .env.production
# Add your OpenAI API key to OPENAI_API_KEY=
```

### 2. Configure Platform APIs
Add your production API keys for:
- Facebook Ads
- Google Ads
- TikTok Ads
- LinkedIn Ads
- GoHighLevel
- SendGrid/Email service

### 3. Set Up SSL Certificate
For production HTTPS:
```bash
# Install certbot
sudo apt-get update
sudo apt-get install certbot

# Get certificate
sudo certbot certonly --standalone -d your-domain.com
```

### 4. Configure DNS
Point your domain to the EC2 IP: `18.222.124.178`

## Security Checklist
- [ ] Change default admin password
- [ ] Set up SSL/HTTPS
- [ ] Configure firewall rules
- [ ] Enable automated backups
- [ ] Set up monitoring alerts
- [ ] Review and update API keys

## Support
For issues or questions:
1. Check logs: `docker-compose -f docker-compose.production.yml logs`
2. Verify services: `docker-compose -f docker-compose.production.yml ps`
3. Test health: `curl http://localhost:8001/health`

---
**Platform Version**: 2.0.0  
**Deployment Date**: September 2025  
**Status**: Ready for deployment