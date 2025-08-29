#!/usr/bin/env python3
"""
Simple development server for testing individual API instances.
"""

import os
import sys
from app import create_app

if __name__ == '__main__':
    # Get port from command line argument or environment
    port = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get('API_PORT', 8000))
    
    # Set environment variables
    os.environ['API_PORT'] = str(port)
    os.environ['NODE_ID'] = f'node-{port}'
    
    # Create and run app
    app = create_app()
    
    with app.app_context():
        # Create database tables
        from app import db
        db.create_all()
        
        # Create initial admin user
        from app.models import User
        admin_user = User.query.filter_by(username='admin').first()
        if not admin_user:
            admin_user = User(username='admin', email='admin@example.com')
            admin_user.set_password('admin123')
            db.session.add(admin_user)
            db.session.commit()
            print(f"Created admin user on port {port}")
    
    print(f"Starting development server on port {port}")
    app.run(host='0.0.0.0', port=port, debug=True)
