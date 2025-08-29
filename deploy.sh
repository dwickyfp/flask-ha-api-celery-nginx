#!/bin/bash

# High Availability API Deployment Script
# This script sets up and runs multiple instances of the API for high availability

set -e

# Configuration
PROJECT_DIR="/Users/dwickyferiansyahputra/Public/portofolio/ha-api-celery"
VENV_DIR="$PROJECT_DIR/venv"
API_PORTS=(8000 8001 8002)
NGINX_CONFIG="/usr/local/etc/nginx/servers/api.conf"
REDIS_PORT=6379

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

# Function to check if a service is running
check_service() {
    local service_name=$1
    local port=$2
    
    if lsof -ti:$port > /dev/null 2>&1; then
        log "$service_name is running on port $port"
        return 0
    else
        warn "$service_name is not running on port $port"
        return 1
    fi
}

# Function to start Redis
start_redis() {
    log "Starting Redis..."
    
    if check_service "Redis" $REDIS_PORT; then
        log "Redis is already running"
    else
        if command -v redis-server > /dev/null 2>&1; then
            redis-server --daemonize yes --port $REDIS_PORT
            sleep 2
            if check_service "Redis" $REDIS_PORT; then
                log "Redis started successfully"
            else
                error "Failed to start Redis"
                exit 1
            fi
        else
            error "Redis not found. Please install Redis first."
            error "On macOS: brew install redis"
            exit 1
        fi
    fi
}

# Function to setup Python virtual environment
setup_venv() {
    log "Setting up Python virtual environment..."
    
    if [ ! -d "$VENV_DIR" ]; then
        python3 -m venv "$VENV_DIR"
        log "Created virtual environment"
    fi
    
    source "$VENV_DIR/bin/activate"
    
    # Upgrade pip
    pip install --upgrade pip
    
    # Install requirements
    pip install -r "$PROJECT_DIR/requirements.txt"
    
    log "Virtual environment setup complete"
}

# Function to initialize database
init_database() {
    log "Initializing database..."
    
    cd "$PROJECT_DIR"
    source "$VENV_DIR/bin/activate"
    
    # Set environment variables
    export FLASK_APP=run.py
    export FLASK_ENV=development
    
    # Create database tables
    python -c "from run import app; from app import db; app.app_context().push(); db.create_all(); print('Database initialized')"
    
    log "Database initialization complete"
}

# Function to start API instances
start_api_instances() {
    log "Starting API instances..."
    
    cd "$PROJECT_DIR"
    source "$VENV_DIR/bin/activate"
    
    for port in "${API_PORTS[@]}"; do
        if check_service "API" $port; then
            log "API instance already running on port $port"
        else
            log "Starting API instance on port $port"
            
            # Set environment variables for this instance
            export FLASK_APP=run.py
            export FLASK_ENV=development
            export API_PORT=$port
            export NODE_ID="node-$port"
            
            # Start API instance in background
            nohup gunicorn --bind 0.0.0.0:$port --workers 2 --timeout 30 run:app > "logs/api_$port.log" 2>&1 &
            
            sleep 3
            
            if check_service "API" $port; then
                log "API instance started successfully on port $port"
            else
                error "Failed to start API instance on port $port"
                cat "logs/api_$port.log"
            fi
        fi
    done
}

# Function to start Celery worker
start_celery_worker() {
    log "Starting Celery worker..."
    
    cd "$PROJECT_DIR"
    source "$VENV_DIR/bin/activate"
    
    # Check if Celery worker is already running
    if pgrep -f "celery.*worker" > /dev/null; then
        log "Celery worker is already running"
    else
        # Start Celery worker
        nohup celery -A celery_worker.celery worker --loglevel=info --concurrency=4 > logs/celery_worker.log 2>&1 &
        
        sleep 3
        
        if pgrep -f "celery.*worker" > /dev/null; then
            log "Celery worker started successfully"
        else
            error "Failed to start Celery worker"
            cat logs/celery_worker.log
        fi
    fi
}

# Function to start Celery beat scheduler
start_celery_beat() {
    log "Starting Celery beat scheduler..."
    
    cd "$PROJECT_DIR"
    source "$VENV_DIR/bin/activate"
    
    # Check if Celery beat is already running
    if pgrep -f "celery.*beat" > /dev/null; then
        log "Celery beat is already running"
    else
        # Start Celery beat
        nohup celery -A celery_worker.celery beat --loglevel=info > logs/celery_beat.log 2>&1 &
        
        sleep 3
        
        if pgrep -f "celery.*beat" > /dev/null; then
            log "Celery beat started successfully"
        else
            error "Failed to start Celery beat"
            cat logs/celery_beat.log
        fi
    fi
}

# Function to configure NGINX
configure_nginx() {
    log "Configuring NGINX..."
    
    # Check if NGINX is installed
    if ! command -v nginx > /dev/null 2>&1; then
        error "NGINX not found. Please install NGINX first."
        error "On macOS: brew install nginx"
        exit 1
    fi
    
    # Create NGINX servers directory if it doesn't exist
    local nginx_servers_dir="/usr/local/etc/nginx/servers"
    if [ ! -d "$nginx_servers_dir" ]; then
        sudo mkdir -p "$nginx_servers_dir"
    fi
    
    # Copy NGINX configuration
    if [ -f "$PROJECT_DIR/nginx/api.conf" ]; then
        sudo cp "$PROJECT_DIR/nginx/api.conf" "$nginx_servers_dir/"
        log "NGINX configuration copied"
    else
        error "NGINX configuration file not found"
        exit 1
    fi
    
    # Test NGINX configuration
    if sudo nginx -t; then
        log "NGINX configuration is valid"
        
        # Reload NGINX
        if sudo nginx -s reload; then
            log "NGINX reloaded successfully"
        else
            error "Failed to reload NGINX"
        fi
    else
        error "NGINX configuration is invalid"
        exit 1
    fi
}

# Function to start monitoring dashboard
start_dashboard() {
    log "Starting monitoring dashboard..."
    
    cd "$PROJECT_DIR"
    source "$VENV_DIR/bin/activate"
    
    # Check if dashboard is already running
    if pgrep -f "streamlit.*dashboard" > /dev/null; then
        log "Monitoring dashboard is already running"
    else
        # Start dashboard
        nohup streamlit run monitoring/dashboard.py --server.port 8501 > logs/dashboard.log 2>&1 &
        
        sleep 5
        
        if pgrep -f "streamlit.*dashboard" > /dev/null; then
            log "Monitoring dashboard started successfully"
            info "Dashboard URL: http://localhost:8501"
        else
            error "Failed to start monitoring dashboard"
            cat logs/dashboard.log
        fi
    fi
}

# Function to show status
show_status() {
    log "System Status:"
    echo
    
    # Check Redis
    if check_service "Redis" $REDIS_PORT; then
        echo -e "${GREEN}✓ Redis (port $REDIS_PORT)${NC}"
    else
        echo -e "${RED}✗ Redis (port $REDIS_PORT)${NC}"
    fi
    
    # Check API instances
    for port in "${API_PORTS[@]}"; do
        if check_service "API" $port; then
            echo -e "${GREEN}✓ API Instance (port $port)${NC}"
        else
            echo -e "${RED}✗ API Instance (port $port)${NC}"
        fi
    done
    
    # Check Celery worker
    if pgrep -f "celery.*worker" > /dev/null; then
        echo -e "${GREEN}✓ Celery Worker${NC}"
    else
        echo -e "${RED}✗ Celery Worker${NC}"
    fi
    
    # Check Celery beat
    if pgrep -f "celery.*beat" > /dev/null; then
        echo -e "${GREEN}✓ Celery Beat${NC}"
    else
        echo -e "${RED}✗ Celery Beat${NC}"
    fi
    
    # Check NGINX
    if pgrep nginx > /dev/null; then
        echo -e "${GREEN}✓ NGINX${NC}"
    else
        echo -e "${RED}✗ NGINX${NC}"
    fi
    
    # Check Dashboard
    if pgrep -f "streamlit.*dashboard" > /dev/null; then
        echo -e "${GREEN}✓ Monitoring Dashboard${NC}"
    else
        echo -e "${RED}✗ Monitoring Dashboard${NC}"
    fi
    
    echo
    info "API URL: http://localhost/api/status"
    info "Dashboard URL: http://localhost:8501"
}

# Function to stop all services
stop_services() {
    log "Stopping all services..."
    
    # Stop API instances
    for port in "${API_PORTS[@]}"; do
        if pids=$(lsof -ti:$port 2>/dev/null); then
            log "Stopping API instance on port $port"
            kill $pids
        fi
    done
    
    # Stop Celery worker
    if pids=$(pgrep -f "celery.*worker"); then
        log "Stopping Celery worker"
        kill $pids
    fi
    
    # Stop Celery beat
    if pids=$(pgrep -f "celery.*beat"); then
        log "Stopping Celery beat"
        kill $pids
    fi
    
    # Stop dashboard
    if pids=$(pgrep -f "streamlit.*dashboard"); then
        log "Stopping monitoring dashboard"
        kill $pids
    fi
    
    # Stop Redis (optional)
    read -p "Stop Redis? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        if pids=$(lsof -ti:$REDIS_PORT 2>/dev/null); then
            log "Stopping Redis"
            kill $pids
        fi
    fi
    
    log "Services stopped"
}

# Create logs directory
mkdir -p "$PROJECT_DIR/logs"

# Main script logic
case "${1:-start}" in
    "start")
        log "Starting HA API system..."
        start_redis
        setup_venv
        init_database
        start_api_instances
        start_celery_worker
        start_celery_beat
        configure_nginx
        start_dashboard
        show_status
        ;;
    "stop")
        stop_services
        ;;
    "restart")
        stop_services
        sleep 3
        $0 start
        ;;
    "status")
        show_status
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|status}"
        echo
        echo "Commands:"
        echo "  start   - Start all services"
        echo "  stop    - Stop all services"
        echo "  restart - Restart all services"
        echo "  status  - Show service status"
        exit 1
        ;;
esac
