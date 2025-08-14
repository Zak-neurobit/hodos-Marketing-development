# 🚀 Start HODOS with SSL - Quick Steps

## 1. Start Docker Desktop
Open Docker Desktop application on your Mac first.

## 2. Once Docker is Running, Execute:

```bash
# Navigate to project directory
cd "/Users/williamvasquez/Documents/HODOS Marketing"

# Start all services with SSL
./deploy.sh deploy
```

## 3. Access Your Secure Platform

After services start (about 30-60 seconds), access:

- **Frontend**: https://localhost
- **API**: https://localhost/api
- **AI Agents**: https://localhost/ai

⚠️ **Browser Warning**: You'll see a security warning because we're using a self-signed certificate. This is normal for development:
1. Click "Advanced" 
2. Click "Proceed to localhost (unsafe)"

## 4. Verify SSL is Working

```bash
# Run the SSL test
./test-ssl.sh
```

## ✅ SSL is Already Configured!

- Nginx is configured to use SSL
- Self-signed certificates are in place
- HTTP automatically redirects to HTTPS
- All security headers are enabled

## 🔧 If You Need to Switch Back to HTTP

```bash
# Restore non-SSL config
mv nginx/conf.d/default.conf nginx/conf.d/ssl-dev.conf
mv nginx/conf.d/default.conf.backup nginx/conf.d/default.conf
./deploy.sh restart
```

## 📝 For Production SSL (Let's Encrypt)

When ready for production:
```bash
# Switch to production SSL config
sudo ./letsencrypt-setup.sh
mv nginx/conf.d/default.conf nginx/conf.d/default.conf.backup
cp nginx/conf.d/ssl-production.conf nginx/conf.d/default.conf
./deploy.sh restart
```