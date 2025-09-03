#!/bin/bash

# Fix backend environment configuration

echo "Fixing backend environment configuration..."

# Ensure .env.production exists with proper SMTP settings
if [ ! -f .env.production ]; then
    cp .env.production.example .env.production
fi

# Update SMTP settings in .env.production
sed -i.bak 's/^SMTP_HOST=.*/SMTP_HOST=localhost/' .env.production
sed -i.bak 's/^SMTP_PORT=.*/SMTP_PORT=587/' .env.production
sed -i.bak 's/^SMTP_USER=.*/SMTP_USER=noreply@hodos.marketing/' .env.production
sed -i.bak 's/^SMTP_PASSWORD=.*/SMTP_PASSWORD=placeholder123/' .env.production

# Create a .env file from .env.production for the backend
cp .env.production .env

echo "Environment files updated. SMTP settings configured."
