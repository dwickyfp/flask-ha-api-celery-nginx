"""
Flask application factory and main application module.
"""

import os
import logging
from datetime import datetime
from flask import Flask, request, g
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_cors import CORS
import redis

from config import config

# Initialize extensions
db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
redis_client = None


def create_app(config_name=None):
    """Application factory pattern."""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')
    
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    CORS(app)
    
    # JWT error handlers
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return {'error': 'Token has expired'}, 401
    
    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return {'error': 'Invalid token'}, 401
    
    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return {'error': 'Authorization token is required'}, 401
    
    # Initialize Redis
    global redis_client
    redis_client = redis.from_url(app.config['REDIS_URL'])
    
    # Configure logging
    if not app.debug:
        logging.basicConfig(level=logging.INFO)
    
    # Register blueprints
    from app.auth import bp as auth_bp
    from app.api import bp as api_bp
    from app.tasks import bp as tasks_bp
    from app.health import bp as health_bp
    
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(tasks_bp, url_prefix='/tasks')
    app.register_blueprint(health_bp, url_prefix='/health')
    
    # Request tracking middleware
    @app.before_request
    def track_request():
        """Track incoming requests for monitoring."""
        g.start_time = datetime.utcnow()
        
        # Increment request counter in Redis
        try:
            redis_client.incr('total_requests')
            redis_client.incr(f'requests:{datetime.utcnow().strftime("%Y-%m-%d")}')
        except Exception as e:
            app.logger.error(f"Failed to track request: {e}")
    
    @app.after_request
    def log_request(response):
        """Log request details after processing."""
        if hasattr(g, 'start_time'):
            duration = (datetime.utcnow() - g.start_time).total_seconds()
            app.logger.info(
                f"{request.method} {request.path} - "
                f"{response.status_code} - {duration:.3f}s"
            )
        return response
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        """Handle 404 errors."""
        return {'error': 'Resource not found'}, 404
    
    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 errors."""
        db.session.rollback()
        return {'error': 'Internal server error'}, 500
    
    return app


# Import models to ensure they're registered with SQLAlchemy
from app import models
