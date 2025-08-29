"""
Main application entry point.
"""

import os
from app import create_app, db
from app.models import User, NodeHeartbeat, TaskHistory


def create_initial_user():
    """Create initial admin user if it doesn't exist."""
    admin_user = User.query.filter_by(username='admin').first()
    if not admin_user:
        admin_user = User(
            username='admin',
            email='admin@example.com'
        )
        admin_user.set_password('admin123')
        db.session.add(admin_user)
        db.session.commit()
        print("Created initial admin user: admin/admin123")


app = create_app()


@app.shell_context_processor
def make_shell_context():
    """Make database models available in shell context."""
    return {
        'db': db,
        'User': User,
        'NodeHeartbeat': NodeHeartbeat,
        'TaskHistory': TaskHistory
    }


if __name__ == '__main__':
    with app.app_context():
        # Create database tables
        db.create_all()
        
        # Create initial user
        create_initial_user()
        
        print("Starting Flask application...")
        app.run(
            host=app.config['API_HOST'],
            port=app.config['API_PORT'],
            debug=app.config['FLASK_ENV'] == 'development'
        )
