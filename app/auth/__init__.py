"""
Authentication blueprint for JWT-based authentication.
"""

from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import (
    create_access_token, 
    create_refresh_token,
    jwt_required, 
    get_jwt_identity,
    get_jwt
)
from werkzeug.exceptions import BadRequest
import redis

from app import db, redis_client
from app.models import User

bp = Blueprint('auth', __name__)

# Blacklist for revoked tokens
blacklist = set()


@bp.route('/register', methods=['POST'])
def register():
    """Register a new user."""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '')
        
        # Validate input
        if not username or not email or not password:
            return jsonify({'error': 'Username, email, and password are required'}), 400
        
        if len(password) < 8:
            return jsonify({'error': 'Password must be at least 8 characters long'}), 400
        
        # Check if user already exists
        if User.query.filter_by(username=username).first():
            return jsonify({'error': 'Username already exists'}), 409
        
        if User.query.filter_by(email=email).first():
            return jsonify({'error': 'Email already exists'}), 409
        
        # Create new user
        user = User(username=username, email=email)
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        current_app.logger.info(f"New user registered: {username}")
        
        return jsonify({
            'message': 'User registered successfully',
            'user': user.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Registration error: {e}")
        return jsonify({'error': 'Registration failed'}), 500


@bp.route('/login', methods=['POST'])
def login():
    """Authenticate user and return JWT tokens."""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        username = data.get('username', '').strip()
        password = data.get('password', '')
        
        if not username or not password:
            return jsonify({'error': 'Username and password are required'}), 400
        
        # Find user
        user = User.query.filter_by(username=username).first()
        
        if not user or not user.check_password(password):
            return jsonify({'error': 'Invalid username or password'}), 401
        
        if not user.is_active:
            return jsonify({'error': 'Account is disabled'}), 401
        
        # Create tokens
        access_token = create_access_token(identity=str(user.id))
        refresh_token = create_refresh_token(identity=str(user.id))
        
        # Store tokens in Redis for tracking
        try:
            redis_client.setex(f"user_session:{user.id}", 3600, access_token)
        except Exception as e:
            current_app.logger.warning(f"Failed to store session in Redis: {e}")
        
        current_app.logger.info(f"User logged in: {username}")
        
        return jsonify({
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Login error: {e}")
        return jsonify({'error': 'Login failed'}), 500


@bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """Refresh access token using refresh token."""
    try:
        current_user_id = int(get_jwt_identity())
        user = User.query.get(current_user_id)
        
        if not user or not user.is_active:
            return jsonify({'error': 'User not found or inactive'}), 401
        
        new_access_token = create_access_token(identity=str(current_user_id))
        
        # Update session in Redis
        try:
            redis_client.setex(f"user_session:{user.id}", 3600, new_access_token)
        except Exception as e:
            current_app.logger.warning(f"Failed to update session in Redis: {e}")
        
        return jsonify({'access_token': new_access_token}), 200
        
    except Exception as e:
        current_app.logger.error(f"Token refresh error: {e}")
        return jsonify({'error': 'Token refresh failed'}), 500


@bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """Logout user and revoke tokens."""
    try:
        current_user_id = int(get_jwt_identity())
        jti = get_jwt()['jti']  # JWT ID
        
        # Add token to blacklist
        blacklist.add(jti)
        
        # Remove session from Redis
        try:
            redis_client.delete(f"user_session:{current_user_id}")
        except Exception as e:
            current_app.logger.warning(f"Failed to remove session from Redis: {e}")
        
        return jsonify({'message': 'Successfully logged out'}), 200
        
    except Exception as e:
        current_app.logger.error(f"Logout error: {e}")
        return jsonify({'error': 'Logout failed'}), 500


@bp.route('/validate', methods=['GET'])
@jwt_required()
def validate_token():
    """Validate JWT token - used by NGINX auth_request."""
    try:
        current_user_id = int(get_jwt_identity())
        jti = get_jwt()['jti']
        
        # Check if token is blacklisted
        if jti in blacklist:
            return '', 401
        
        # Check if user exists and is active
        user = User.query.get(current_user_id)
        if not user or not user.is_active:
            return '', 401
        
        # Return 200 for valid token (NGINX auth_request expects this)
        return '', 200
        
    except Exception as e:
        current_app.logger.error(f"Token validation error: {e}")
        return '', 401


@bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """Get current user profile."""
    try:
        current_user_id = int(get_jwt_identity())
        user = User.query.get(current_user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify({'user': user.to_dict()}), 200
        
    except Exception as e:
        current_app.logger.error(f"Profile fetch error: {e}")
        return jsonify({'error': 'Failed to fetch profile'}), 500
