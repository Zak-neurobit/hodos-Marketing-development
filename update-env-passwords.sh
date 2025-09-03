#!/bin/bash

# Update passwords in .env to be shell-safe

echo "Updating passwords in .env file to be shell-safe..."

# Generate shell-safe passwords
POSTGRES_PASSWORD="XdoWSpfpyZHtWotY9EzmsmrnibaKLu7P"
REDIS_PASSWORD="rCV879kIqGUE2bAfVcU6IgEN2hsO79GT"

# Update PostgreSQL password
sed -i.bak "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=\"$POSTGRES_PASSWORD\"|" .env
sed -i.bak "s|^DATABASE_URL=.*|DATABASE_URL=\"postgresql+asyncpg://hodos_prod:$POSTGRES_PASSWORD@postgres:5432/hodos_production\"|" .env

# Update Redis password
sed -i.bak "s|^REDIS_PASSWORD=.*|REDIS_PASSWORD=\"$REDIS_PASSWORD\"|" .env
sed -i.bak "s|^REDIS_URL=.*|REDIS_URL=\"redis://:$REDIS_PASSWORD@redis:6379\"|" .env
sed -i.bak "s|^CELERY_BROKER_URL=.*|CELERY_BROKER_URL=\"redis://:$REDIS_PASSWORD@redis:6379/0\"|" .env
sed -i.bak "s|^CELERY_RESULT_BACKEND=.*|CELERY_RESULT_BACKEND=\"redis://:$REDIS_PASSWORD@redis:6379/0\"|" .env

echo "Passwords updated successfully."
