"""
Main API blueprint for protected endpoints.
"""

from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity

from app import db, redis_client
from app.models import User

bp = Blueprint('api', __name__)


@bp.route('/status', methods=['GET'])
def status():
    """Public API status endpoint."""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'version': '1.0.0'
    }), 200


@bp.route('/protected', methods=['GET'])
@jwt_required()
def protected():
    """Protected endpoint requiring authentication."""
    try:
        current_user_id = int(get_jwt_identity())
        user = User.query.get(current_user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify({
            'message': f'Hello, {user.username}!',
            'user_id': current_user_id,
            'timestamp': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Protected endpoint error: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@bp.route('/users', methods=['GET'])
@jwt_required()
def list_users():
    """List all users (protected endpoint)."""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        per_page = min(per_page, 100)  # Limit max results
        
        users = User.query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        return jsonify({
            'users': [user.to_dict() for user in users.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': users.total,
                'pages': users.pages,
                'has_next': users.has_next,
                'has_prev': users.has_prev
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"List users error: {e}")
        return jsonify({'error': 'Failed to fetch users'}), 500


@bp.route('/data-processing', methods=['POST'])
@jwt_required()
def process_data():
    """Endpoint for data processing operations."""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Simulate data processing
        result = {
            'processed': True,
            'input_data': data,
            'processed_at': datetime.utcnow().isoformat(),
            'processed_by': int(get_jwt_identity())
        }
        
        return jsonify(result), 200
        
    except Exception as e:
        current_app.logger.error(f"Data processing error: {e}")
        return jsonify({'error': 'Data processing failed'}), 500


@bp.route('/metrics', methods=['GET'])
@jwt_required()
def get_metrics():
    """Get basic API metrics."""
    try:
        metrics = {}
        
        # Get request counters from Redis
        try:
            total_requests = redis_client.get('total_requests')
            today_requests = redis_client.get(
                f'requests:{datetime.utcnow().strftime("%Y-%m-%d")}'
            )
            
            metrics.update({
                'total_requests': int(total_requests) if total_requests else 0,
                'today_requests': int(today_requests) if today_requests else 0
            })
        except Exception as e:
            current_app.logger.warning(f"Failed to get metrics from Redis: {e}")
            metrics.update({
                'total_requests': 0,
                'today_requests': 0
            })
        
        # Get database metrics
        try:
            user_count = User.query.count()
            active_users = User.query.filter_by(is_active=True).count()
            
            metrics.update({
                'total_users': user_count,
                'active_users': active_users
            })
        except Exception as e:
            current_app.logger.warning(f"Failed to get database metrics: {e}")
            metrics.update({
                'total_users': 0,
                'active_users': 0
            })
        
        metrics['timestamp'] = datetime.utcnow().isoformat()
        
        return jsonify(metrics), 200
        
    except Exception as e:
        current_app.logger.error(f"Metrics error: {e}")
        return jsonify({'error': 'Failed to fetch metrics'}), 500
