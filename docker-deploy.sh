#!/bin/bash

# Docker Compose Deployment Script for HA API
# Provides easy commands to manage the containerized deployment

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')] $1${NC}"
}

warn() {
    echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] WARNING: $1${NC}"
}

error() {
    echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ERROR: $1${NC}"
}

info() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')] INFO: $1${NC}"
}

check_docker() {
    if ! command -v docker &> /dev/null; then
        error "Docker is not installed or not in PATH"
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        error "Docker Compose is not installed or not in PATH"
        exit 1
    fi
}

build_images() {
    log "Building Docker images..."
    docker-compose build
}

start_services() {
    log "Starting HA API services with Docker Compose..."
    docker-compose up -d
    
    # Wait for services to be ready
    log "Waiting for services to be ready..."
    sleep 10
    
    # Check service health
    show_status
}

start_dev() {
    log "Starting HA API services in development mode..."
    docker-compose -f docker-compose.yml -f docker-compose.dev.yml up -d
    
    # Wait for services to be ready
    log "Waiting for services to be ready..."
    sleep 10
    
    show_status
}

stop_services() {
    log "Stopping HA API services..."
    docker-compose down
}

restart_services() {
    log "Restarting HA API services..."
    docker-compose restart
}

show_logs() {
    service=${1:-}
    if [ -n "$service" ]; then
        docker-compose logs -f "$service"
    else
        docker-compose logs -f
    fi
}

show_status() {
    log "Service Status:"
    echo
    
    # Check container status
    docker-compose ps
    
    echo
    info "Service URLs:"
    info "API (via NGINX): http://localhost"
    info "Direct API instances:"
    info "  - API 1: http://localhost:8000"
    info "  - API 2: http://localhost:8001" 
    info "  - API 3: http://localhost:8002"
    info "Monitoring Dashboard: http://localhost:8501"
    info "Redis: localhost:6379"
    
    echo
    info "Health Checks:"
    
    # Test API health
    if curl -s http://localhost/health/ping > /dev/null 2>&1; then
        echo -e "${GREEN}✓ API (NGINX) - Healthy${NC}"
    else
        echo -e "${RED}✗ API (NGINX) - Unhealthy${NC}"
    fi
    
    # Test individual instances
    for port in 8000 8001 8002; do
        if curl -s "http://localhost:$port/health/ping" > /dev/null 2>&1; then
            echo -e "${GREEN}✓ API Instance (port $port) - Healthy${NC}"
        else
            echo -e "${RED}✗ API Instance (port $port) - Unhealthy${NC}"
        fi
    done
    
    # Test dashboard
    if curl -s http://localhost:8501 > /dev/null 2>&1; then
        echo -e "${GREEN}✓ Dashboard - Healthy${NC}"
    else
        echo -e "${RED}✗ Dashboard - Unhealthy${NC}"
    fi
}

cleanup() {
    log "Cleaning up Docker resources..."
    docker-compose down -v --remove-orphans
    docker system prune -f
    log "Cleanup completed"
}

# Main script logic
case "${1:-start}" in
    "build")
        check_docker
        build_images
        ;;
    "start")
        check_docker
        start_services
        ;;
    "dev")
        check_docker
        start_dev
        ;;
    "stop")
        stop_services
        ;;
    "restart")
        restart_services
        ;;
    "logs")
        show_logs "$2"
        ;;
    "status")
        show_status
        ;;
    "cleanup")
        cleanup
        ;;
    *)
        echo "Usage: $0 {build|start|dev|stop|restart|logs [service]|status|cleanup}"
        echo
        echo "Commands:"
        echo "  build     - Build Docker images"
        echo "  start     - Start all services in production mode"
        echo "  dev       - Start all services in development mode"
        echo "  stop      - Stop all services"
        echo "  restart   - Restart all services"
        echo "  logs      - Show logs (optionally for specific service)"
        echo "  status    - Show service status and health"
        echo "  cleanup   - Clean up Docker resources"
        echo
        echo "Examples:"
        echo "  $0 start"
        echo "  $0 logs api1"
        echo "  $0 dev"
        exit 1
        ;;
esac
