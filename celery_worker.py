"""
Celery worker entry point.
"""

import os
from app import create_app
from app.celery_app import make_celery

# Create Flask app and Celery instance
flask_app = create_app()
celery = make_celery(flask_app)

if __name__ == '__main__':
    # Start Celery worker
    celery.start()
