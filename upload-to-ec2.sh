#!/bin/bash

# Script to upload HODOS Marketing platform to EC2 server

EC2_IP="18.222.124.178"
EC2_USER="ubuntu"
EC2_PATH="/home/ubuntu/hodos-marketing"

echo "================================================"
echo "Uploading HODOS Marketing to EC2 Server"
echo "Server: $EC2_IP"
echo "================================================"

# Create directory on EC2 if it doesn't exist
echo "Creating directory on EC2..."
ssh $EC2_USER@$EC2_IP "mkdir -p $EC2_PATH"

# Files and directories to upload
echo "Preparing files for upload..."

# Create a temporary directory for clean upload
TEMP_DIR=$(mktemp -d)
echo "Using temporary directory: $TEMP_DIR"

# Copy essential files
cp -r backend $TEMP_DIR/
cp -r frontend $TEMP_DIR/
cp docker-compose.production.yml $TEMP_DIR/
cp .env.production $TEMP_DIR/
cp .env $TEMP_DIR/
cp deploy-ec2.sh $TEMP_DIR/
cp -r nginx $TEMP_DIR/ 2>/dev/null || mkdir -p $TEMP_DIR/nginx

# Create nginx config if it doesn't exist
if [ ! -f $TEMP_DIR/nginx/nginx.conf ]; then
    cat > $TEMP_DIR/nginx/nginx.conf << 'EOF'
upstream backend {
    server backend:8001;
}

upstream frontend {
    server frontend:3000;
}

server {
    listen 80;
    server_name _;
    
    client_max_body_size 100M;
    
    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    
    # Backend API
    location /api {
        proxy_pass http://backend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    # WebSocket support
    location /ws {
        proxy_pass http://backend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    # Frontend
    location / {
        proxy_pass http://frontend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
EOF
fi

# Remove any __pycache__ and .pyc files
find $TEMP_DIR -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find $TEMP_DIR -name "*.pyc" -delete 2>/dev/null || true

# Remove node_modules and .next from frontend (will be rebuilt on server)
rm -rf $TEMP_DIR/frontend/node_modules 2>/dev/null || true
rm -rf $TEMP_DIR/frontend/.next 2>/dev/null || true

echo "Uploading files to EC2..."
# Use rsync for efficient transfer
rsync -avz --progress \
    --exclude 'node_modules' \
    --exclude '.next' \
    --exclude '__pycache__' \
    --exclude '*.pyc' \
    --exclude '.git' \
    --exclude 'venv' \
    --exclude '.env.local' \
    --exclude '.env.development' \
    $TEMP_DIR/ $EC2_USER@$EC2_IP:$EC2_PATH/

echo "Setting permissions on EC2..."
ssh $EC2_USER@$EC2_IP "chmod +x $EC2_PATH/deploy-ec2.sh"

# Clean up
rm -rf $TEMP_DIR

echo ""
echo "================================================"
echo "Upload Complete!"
echo "================================================"
echo ""
echo "Next steps:"
echo "1. SSH into the server:"
echo "   ssh $EC2_USER@$EC2_IP"
echo ""
echo "2. Navigate to the project:"
echo "   cd $EC2_PATH"
echo ""
echo "3. Run the deployment:"
echo "   ./deploy-ec2.sh"
echo ""
echo "Or run remotely:"
echo "   ssh $EC2_USER@$EC2_IP 'cd $EC2_PATH && ./deploy-ec2.sh'"
echo ""