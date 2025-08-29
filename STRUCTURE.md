"""
Project Structure Overview

ha-api-celery/
├── README.md # Comprehensive documentation
├── requirements.txt # Python dependencies
├── .env # Environment variables (development)
├── .env.example # Example environment file
├── .gitignore # Git ignore rules
├── Dockerfile # Docker container configuration
├── docker-compose.yml # Multi-container Docker setup
├── deploy.sh # Deployment script for local setup
├── test_api.py # Comprehensive API test suite
├── dev_server.py # Development server script
├── run.py # Main application entry point
├── celery_worker.py # Celery worker entry point
├── config.py # Application configuration
├── gunicorn.conf.py # Gunicorn WSGI server configuration
│
├── app/ # Main application package
│ ├── **init**.py # Application factory
│ ├── models.py # Database models
│ ├── celery_app.py # Celery configuration and tasks
│ ├── auth/ # Authentication blueprint
│ │ └── **init**.py # JWT authentication endpoints
│ ├── api/ # Main API blueprint
│ │ └── **init**.py # Protected API endpoints
│ ├── tasks/ # Task management blueprint
│ │ └── **init**.py # Celery task management endpoints
│ └── health/ # Health monitoring blueprint
│ └── **init**.py # Health check and monitoring endpoints
│
├── monitoring/ # Monitoring dashboard
│ └── dashboard.py # Streamlit monitoring dashboard
│
├── nginx/ # NGINX configurations
│ ├── api.conf # Development NGINX config
│ └── api_production.conf # Production NGINX config
│
└── logs/ # Application logs (created at runtime)
├── api_8000.log
├── api_8001.log
├── api_8002.log
├── celery_worker.log
├── celery_beat.log
└── dashboard.log

Key Components:

1. Flask Application (app/)

   - JWT-based authentication
   - RESTful API endpoints
   - Database models with SQLAlchemy
   - Blueprint-based architecture

2. High Availability (nginx/, deploy.sh)

   - NGINX load balancer
   - Multiple API instances
   - Health checks and failover
   - Rate limiting and security

3. Asynchronous Processing (celery_app.py, celery_worker.py)

   - Background task processing
   - Periodic heartbeat tasks
   - Task monitoring and history
   - Redis message broker

4. Monitoring (monitoring/dashboard.py)

   - Real-time system metrics
   - Node status tracking
   - Task execution monitoring
   - API usage statistics

5. Deployment Options

   - Local deployment (deploy.sh)
   - Docker containers (Dockerfile, docker-compose.yml)
   - Production configurations

6. Testing and Development
   - Comprehensive test suite (test_api.py)
   - Development server (dev_server.py)
   - Configuration management (config.py)
     """
