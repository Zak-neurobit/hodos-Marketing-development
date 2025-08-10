.PHONY: help install dev test build deploy clean

# Default target
help:
	@echo "HODOS Marketing Platform - Development Commands"
	@echo "=============================================="
	@echo "install      - Install all dependencies"
	@echo "dev          - Start development environment"
	@echo "test         - Run all tests"
	@echo "build        - Build Docker images"
	@echo "deploy       - Deploy to Kubernetes"
	@echo "clean        - Clean up generated files"
	@echo "db-migrate   - Run database migrations"
	@echo "db-upgrade   - Upgrade database to latest"
	@echo "security     - Run security checks"

# Install dependencies
install:
	@echo "Installing backend dependencies..."
	cd backend && pip install -r requirements.txt
	@echo "Installing frontend dependencies..."
	cd frontend && npm install

# Development environment
dev:
	@echo "Starting development environment..."
	docker-compose up -d postgres redis rabbitmq
	@echo "Waiting for services to be ready..."
	sleep 5
	@echo "Starting backend..."
	cd backend && uvicorn main:app --reload &
	@echo "Starting frontend..."
	cd frontend && npm run dev

# Run tests
test:
	@echo "Running backend tests..."
	cd backend && pytest -v --cov=. --cov-report=term-missing
	@echo "Running frontend tests..."
	cd frontend && npm test

# Build Docker images
build:
	@echo "Building backend image..."
	docker build -t hodos-marketing/backend:latest ./backend
	@echo "Building frontend image..."
	docker build -t hodos-marketing/frontend:latest ./frontend

# Database operations
db-migrate:
	cd backend && alembic revision --autogenerate -m "Auto migration"

db-upgrade:
	cd backend && alembic upgrade head

db-downgrade:
	cd backend && alembic downgrade -1

# Security checks
security:
	@echo "Running security checks..."
	cd backend && safety check
	cd frontend && npm audit

# Deploy to Kubernetes
deploy:
	@echo "Deploying to Kubernetes..."
	kubectl apply -f infrastructure/k8s/

# Clean up
clean:
	@echo "Cleaning up..."
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".coverage" -exec rm -rf {} +
	find . -type d -name "node_modules" -exec rm -rf {} +
	find . -type d -name ".next" -exec rm -rf {} +

# Development shortcuts
backend:
	cd backend && uvicorn main:app --reload

frontend:
	cd frontend && npm run dev

worker:
	cd backend && celery -A workers.main worker --loglevel=info

flower:
	cd backend && celery -A workers.main flower