#!/bin/bash

# High Availability API Docker Management Script

set -e

PROJECT_NAME="ha-api-celery"
COMPOSE_FILES="docker-compose.yml"

show_help() {
    cat << EOF
High Availability API Docker Management Script

Usage: $0 [COMMAND] [OPTIONS]

Commands:
    start         Start all services (development mode)
    start-prod    Start all services (production mode)
    stop          Stop all services
    restart       Restart all services
    logs          Show logs from all services
    logs-f        Follow logs from all services
    status        Show status of all services
    ps            Show running containers
    build         Build all images
    rebuild       Rebuild all images (no cache)
    clean         Stop and remove all containers, networks, and volumes
    shell         Open shell in API container
    db-shell      Open PostgreSQL shell
    test          Run API tests
    fix-migrations Fix database migration issues
    reset-db      Complete database reset
    init-db       Initialize database only
    validate      Validate database setup
    help          Show this help message

Examples:
    $0 start           # Start in development mode
    $0 start-prod      # Start in production mode
    $0 logs api1       # Show logs for specific service
    $0 shell           # Open shell in API container
    $0 db-shell        # Open PostgreSQL shell

EOF
}

# Check if docker and docker-compose are installed
check_dependencies() {
    if ! command -v docker &> /dev/null; then
        echo "❌ Docker is not installed. Please install Docker first."
        exit 1
    fi

    if ! command -v docker-compose &> /dev/null; then
        echo "❌ Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
}

case "${1:-help}" in
    start)
        echo "🚀 Starting HA API services in development mode..."
        check_dependencies
        docker-compose up -d
        echo "✅ Services started successfully!"
        echo "📊 Dashboard: http://localhost:8501"
        echo "🌐 API: http://localhost"
        echo "📝 Logs: $0 logs-f"
        ;;
    
    start-prod)
        echo "🚀 Starting HA API services in production mode..."
        check_dependencies
        docker-compose -f docker-compose.yml up -d
        echo "✅ Services started successfully!"
        echo "🌐 API: http://localhost"
        echo "📊 Dashboard: http://localhost:8501"
        ;;
    
    stop)
        echo "🛑 Stopping HA API services..."
        docker-compose down
        echo "✅ Services stopped successfully!"
        ;;
    
    restart) 
        echo "🔄 Restarting HA API services..."
        docker-compose down
        docker-compose up -d
        echo "✅ Services restarted successfully!"
        ;;
    
    logs)
        if [ -n "$2" ]; then
            docker-compose logs "$2"
        else
            docker-compose logs
        fi
        ;;
    
    logs-f)
        if [ -n "$2" ]; then
            docker-compose logs -f "$2"
        else
            docker-compose logs -f
        fi
        ;;
    
    status)
        echo "📊 Service Status:"
        docker-compose ps
        echo ""
        echo "🌐 Health Checks:"
        echo "API: $(curl -s http://localhost/health/ping 2>/dev/null || echo 'Not responding')"
        echo "Dashboard: $(curl -s http://localhost:8501/health 2>/dev/null || echo 'Not responding')"
        ;;
    
    ps)
        docker-compose ps
        ;;
    
    build)
        echo "🔨 Building images..."
        docker-compose build
        echo "✅ Build completed!"
        ;;
    
    rebuild)
        echo "🔨 Rebuilding images (no cache)..."
        docker-compose build --no-cache
        echo "✅ Rebuild completed!"
        ;;
    
    clean)
        echo "🧹 Cleaning up all containers, networks, and volumes..."
        read -p "Are you sure? This will remove all data! (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            docker-compose down -v --remove-orphans
            docker system prune -f
            echo "✅ Cleanup completed!"
        else
            echo "❌ Cleanup cancelled."
        fi
        ;;
    
    shell)
        echo "🐚 Opening shell in API container..."
        docker-compose exec api1 bash
        ;;
    
    db-shell)
        echo "🗄️ Opening PostgreSQL shell..."
        docker-compose exec postgres psql -U postgres -d postgres
        ;;
    
    test)
        echo "🧪 Running API tests..."
        # Wait for services to be ready
        sleep 5
        python test_api.py
        ;;
    
    fix-migrations)
        echo "🔧 Fixing database migration issues..."
        echo "This will reset the database and recreate migrations."
        read -p "Continue? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            # Stop services except postgres and redis
            echo "🛑 Stopping API services..."
            docker-compose stop api1 api2 api3 celery_worker celery_beat dashboard nginx 2>/dev/null || true
            
            # Run database reset script
            echo "🗑️ Resetting database..."
            docker-compose run --rm db_init python reset_database.py
            
            # Restart db_init to create fresh migrations
            echo "🚀 Initializing fresh database..."
            docker-compose up db_init
            
            # Restart all services
            echo "🔄 Restarting all services..."
            docker-compose up -d
            
            echo "✅ Migration issues fixed successfully!"
        else
            echo "❌ Operation cancelled."
        fi
        ;;
    
    reset-db)
        echo "🗑️ Resetting database completely..."
        echo "⚠️  This will delete ALL data permanently!"
        read -p "Are you absolutely sure? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            # Stop all services
            docker-compose down -v --remove-orphans
            
            # Clean local migrations
            if [ -d "migrations" ]; then
                rm -rf migrations
                echo "✅ Local migrations cleaned"
            fi
            
            # Clean Python cache
            find . -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
            find . -name "*.pyc" -delete 2>/dev/null || true
            
            echo "✅ Database reset completed!"
            echo "💡 Run '$0 start' to initialize fresh database."
        else
            echo "❌ Reset cancelled."
        fi
        ;;
    
    init-db)
        echo "🚀 Initializing database only..."
        check_dependencies
        
        # Start infrastructure services
        docker-compose up -d postgres redis
        echo "⏳ Waiting for infrastructure services..."
        sleep 10
        
        # Initialize database
        docker-compose up db_init
        echo "✅ Database initialized successfully!"
        ;;
    
    validate)
        echo "🧪 Validating database setup..."
        check_dependencies
        
        # Ensure infrastructure is running
        docker-compose up -d postgres redis
        echo "⏳ Waiting for infrastructure services..."
        sleep 5
        
        # Run validation
        docker-compose run --rm db_init python validate_db.py
        ;;
    
    help|--help|-h)
        show_help
        ;;
    
    *)
        echo "❌ Unknown command: $1"
        echo "Use '$0 help' for usage information."
        exit 1
        ;;
esac
