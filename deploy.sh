#!/bin/bash
# HODOS Marketing Platform - Production Deployment Script
# Usage: ./deploy.sh [build|start|stop|restart|logs|status]

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="HODOS Marketing Platform"
COMPOSE_FILE="docker-compose.production.yml"
ENV_FILE=".env.production"

# Functions
print_header() {
    echo -e "\n${GREEN}========================================${NC}"
    echo -e "${GREEN}$1${NC}"
    echo -e "${GREEN}========================================${NC}\n"
}

print_error() {
    echo -e "${RED}ERROR: $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}WARNING: $1${NC}"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

check_prerequisites() {
    print_header "Checking Prerequisites"
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed"
        exit 1
    fi
    print_success "Docker is installed"
    
    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        print_error "Docker Compose is not installed"
        exit 1
    fi
    print_success "Docker Compose is installed"
    
    # Check environment file
    if [ ! -f "$ENV_FILE" ]; then
        print_error "Environment file '$ENV_FILE' not found"
        exit 1
    fi
    print_success "Environment file found"
    
    # Check compose file
    if [ ! -f "$COMPOSE_FILE" ]; then
        print_error "Compose file '$COMPOSE_FILE' not found"
        exit 1
    fi
    print_success "Compose file found"
}

build_images() {
    print_header "Building Docker Images"
    docker-compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" build --no-cache
    print_success "Images built successfully"
}

start_services() {
    print_header "Starting Services"
    docker-compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" up -d
    print_success "Services started"
    
    echo -e "\n${YELLOW}Waiting for services to be healthy...${NC}"
    sleep 10
    
    show_status
}

stop_services() {
    print_header "Stopping Services"
    docker-compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" down
    print_success "Services stopped"
}

restart_services() {
    print_header "Restarting Services"
    stop_services
    start_services
}

show_logs() {
    service=$1
    if [ -z "$service" ]; then
        docker-compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" logs -f --tail=100
    else
        docker-compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" logs -f --tail=100 "$service"
    fi
}

show_status() {
    print_header "Service Status"
    docker-compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" ps
    
    echo -e "\n${GREEN}Health Checks:${NC}"
    
    # Check backend health
    if curl -f http://localhost:8001/health &> /dev/null; then
        print_success "Backend API is healthy"
    else
        print_error "Backend API is not responding"
    fi
    
    # Check frontend health
    if curl -f http://localhost:3002 &> /dev/null; then
        print_success "Frontend is healthy"
    else
        print_error "Frontend is not responding"
    fi
    
    # Check database
    if docker exec hodos-postgres pg_isready -U hodos_prod &> /dev/null; then
        print_success "PostgreSQL is healthy"
    else
        print_error "PostgreSQL is not responding"
    fi
    
    # Check Redis
    if docker exec hodos-redis redis-cli --auth "$(grep REDIS_PASSWORD $ENV_FILE | cut -d'=' -f2 | tr -d '"')" ping &> /dev/null; then
        print_success "Redis is healthy"
    else
        print_error "Redis is not responding"
    fi
}

run_migrations() {
    print_header "Running Database Migrations"
    docker-compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" exec backend alembic upgrade head
    print_success "Migrations completed"
}

create_superuser() {
    print_header "Creating Superuser"
    docker-compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" exec backend python -m backend.create_superuser
}

backup_database() {
    print_header "Backing Up Database"
    timestamp=$(date +%Y%m%d_%H%M%S)
    backup_file="backup_${timestamp}.sql"
    
    docker-compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" exec postgres pg_dump -U hodos_prod hodos_production > "$backup_file"
    print_success "Database backed up to $backup_file"
}

# Main script
case "$1" in
    build)
        check_prerequisites
        build_images
        ;;
    start)
        check_prerequisites
        start_services
        ;;
    stop)
        stop_services
        ;;
    restart)
        check_prerequisites
        restart_services
        ;;
    logs)
        show_logs "$2"
        ;;
    status)
        show_status
        ;;
    migrate)
        run_migrations
        ;;
    createsuperuser)
        create_superuser
        ;;
    backup)
        backup_database
        ;;
    deploy)
        check_prerequisites
        build_images
        start_services
        run_migrations
        print_header "Deployment Complete!"
        echo -e "${GREEN}Access the application at:${NC}"
        echo -e "  Frontend: ${YELLOW}http://localhost:3002${NC}"
        echo -e "  Backend API: ${YELLOW}http://localhost:8001${NC}"
        echo -e "  AI Agents UI: ${YELLOW}http://localhost:7860${NC}"
        echo -e "  Flower (Celery): ${YELLOW}http://localhost:5555${NC}"
        ;;
    *)
        echo "Usage: $0 {build|start|stop|restart|logs|status|migrate|createsuperuser|backup|deploy}"
        echo ""
        echo "Commands:"
        echo "  build          - Build all Docker images"
        echo "  start          - Start all services"
        echo "  stop           - Stop all services"
        echo "  restart        - Restart all services"
        echo "  logs [service] - Show logs (optionally for specific service)"
        echo "  status         - Show service status and health"
        echo "  migrate        - Run database migrations"
        echo "  createsuperuser - Create admin user"
        echo "  backup         - Backup database"
        echo "  deploy         - Full deployment (build, start, migrate)"
        exit 1
        ;;
esac