#!/bin/bash
set -e

# Deployment script for HODOS Marketing Platform

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
ENVIRONMENT=${1:-staging}
NAMESPACE="hodos-marketing"
REGISTRY="ghcr.io/hodos"

echo -e "${GREEN}🚀 Deploying HODOS Marketing to ${ENVIRONMENT}${NC}"

# Function to check prerequisites
check_prerequisites() {
    echo -e "${YELLOW}Checking prerequisites...${NC}"
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        echo -e "${RED}Docker is not installed${NC}"
        exit 1
    fi
    
    # Check kubectl
    if ! command -v kubectl &> /dev/null; then
        echo -e "${RED}kubectl is not installed${NC}"
        exit 1
    fi
    
    # Check Helm
    if ! command -v helm &> /dev/null; then
        echo -e "${RED}Helm is not installed${NC}"
        exit 1
    fi
    
    echo -e "${GREEN}✓ All prerequisites met${NC}"
}

# Function to build Docker images
build_images() {
    echo -e "${YELLOW}Building Docker images...${NC}"
    
    # Build backend
    echo "Building backend image..."
    docker build -t ${REGISTRY}/backend:${GITHUB_SHA:-latest} ./backend
    
    # Build frontend
    echo "Building frontend image..."
    docker build -t ${REGISTRY}/frontend:${GITHUB_SHA:-latest} ./frontend
    
    # Build AI agents
    echo "Building AI agents image..."
    docker build -f ./backend/Dockerfile.agents -t ${REGISTRY}/ai-agents:${GITHUB_SHA:-latest} ./backend
    
    echo -e "${GREEN}✓ Docker images built successfully${NC}"
}

# Function to push images to registry
push_images() {
    echo -e "${YELLOW}Pushing images to registry...${NC}"
    
    # Login to registry
    echo $GITHUB_TOKEN | docker login ghcr.io -u $GITHUB_ACTOR --password-stdin
    
    # Push images
    docker push ${REGISTRY}/backend:${GITHUB_SHA:-latest}
    docker push ${REGISTRY}/frontend:${GITHUB_SHA:-latest}
    docker push ${REGISTRY}/ai-agents:${GITHUB_SHA:-latest}
    
    echo -e "${GREEN}✓ Images pushed successfully${NC}"
}

# Function to deploy to Kubernetes
deploy_kubernetes() {
    echo -e "${YELLOW}Deploying to Kubernetes...${NC}"
    
    # Apply Kubernetes manifests
    kubectl apply -k k8s/overlays/${ENVIRONMENT}/
    
    # Wait for deployments to be ready
    kubectl -n ${NAMESPACE} wait --for=condition=available --timeout=300s deployment/backend
    kubectl -n ${NAMESPACE} wait --for=condition=available --timeout=300s deployment/frontend
    
    # Check pod status
    kubectl -n ${NAMESPACE} get pods
    
    echo -e "${GREEN}✓ Deployment completed${NC}"
}

# Function to run database migrations
run_migrations() {
    echo -e "${YELLOW}Running database migrations...${NC}"
    
    # Run migration job
    kubectl -n ${NAMESPACE} apply -f - <<EOF
apiVersion: batch/v1
kind: Job
metadata:
  name: db-migration-$(date +%s)
spec:
  template:
    spec:
      restartPolicy: Never
      containers:
      - name: migration
        image: ${REGISTRY}/backend:${GITHUB_SHA:-latest}
        command: ["alembic", "upgrade", "head"]
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: hodos-secrets
              key: database-url
EOF
    
    # Wait for migration to complete
    kubectl -n ${NAMESPACE} wait --for=condition=complete --timeout=120s job/db-migration-*
    
    echo -e "${GREEN}✓ Migrations completed${NC}"
}

# Function to update secrets
update_secrets() {
    echo -e "${YELLOW}Updating secrets...${NC}"
    
    # Check if secrets file exists
    if [ -f "k8s/overlays/${ENVIRONMENT}/secrets.enc.yaml" ]; then
        # Decrypt secrets (using sops or similar)
        sops -d k8s/overlays/${ENVIRONMENT}/secrets.enc.yaml | kubectl apply -f -
        echo -e "${GREEN}✓ Secrets updated${NC}"
    else
        echo -e "${YELLOW}No secrets file found, skipping...${NC}"
    fi
}

# Function to run smoke tests
run_smoke_tests() {
    echo -e "${YELLOW}Running smoke tests...${NC}"
    
    # Get service URLs
    if [ "$ENVIRONMENT" == "production" ]; then
        API_URL="https://api.hodos.ai"
        APP_URL="https://app.hodos.ai"
    else
        API_URL="https://api-${ENVIRONMENT}.hodos.ai"
        APP_URL="https://app-${ENVIRONMENT}.hodos.ai"
    fi
    
    # Test API health
    if curl -f ${API_URL}/health; then
        echo -e "${GREEN}✓ API is healthy${NC}"
    else
        echo -e "${RED}✗ API health check failed${NC}"
        exit 1
    fi
    
    # Test frontend
    if curl -f ${APP_URL}; then
        echo -e "${GREEN}✓ Frontend is accessible${NC}"
    else
        echo -e "${RED}✗ Frontend check failed${NC}"
        exit 1
    fi
}

# Function to rollback deployment
rollback() {
    echo -e "${RED}Rolling back deployment...${NC}"
    
    kubectl -n ${NAMESPACE} rollout undo deployment/backend
    kubectl -n ${NAMESPACE} rollout undo deployment/frontend
    
    echo -e "${YELLOW}Rollback completed${NC}"
}

# Main deployment flow
main() {
    check_prerequisites
    
    # Build and push images (skip in production - done by CI/CD)
    if [ "$ENVIRONMENT" != "production" ]; then
        build_images
        push_images
    fi
    
    # Deploy
    update_secrets
    deploy_kubernetes
    run_migrations
    
    # Verify deployment
    sleep 30  # Wait for pods to stabilize
    run_smoke_tests
    
    echo -e "${GREEN}🎉 Deployment to ${ENVIRONMENT} completed successfully!${NC}"
    
    # Show deployment info
    echo -e "\n${YELLOW}Deployment Information:${NC}"
    kubectl -n ${NAMESPACE} get deployments
    kubectl -n ${NAMESPACE} get services
    kubectl -n ${NAMESPACE} get ingress
}

# Trap errors and rollback
trap 'rollback' ERR

# Run main deployment
main