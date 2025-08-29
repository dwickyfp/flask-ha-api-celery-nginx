"""
Tasks blueprint for managing Celery tasks.
"""

from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity

from app import db
from app.models import TaskHistory
from app.celery_app import (
    sample_task,
    data_processing_task,
    send_notification_task
)

bp = Blueprint('tasks', __name__)


@bp.route('/submit', methods=['POST'])
@jwt_required()
def submit_task():
    """Submit a background task."""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        task_type = data.get('task_type')
        task_data = data.get('data', {})
        
        if not task_type:
            return jsonify({'error': 'Task type is required'}), 400
        
        # Route to appropriate task
        if task_type == 'sample':
            task = sample_task.delay(task_data)
        elif task_type == 'data_processing':
            if not isinstance(task_data, (list, dict)):
                return jsonify({'error': 'Data processing requires list or dict data'}), 400
            task = data_processing_task.delay(task_data)
        elif task_type == 'notification':
            message = task_data.get('message')
            recipient = task_data.get('recipient')
            if not message or not recipient:
                return jsonify({'error': 'Message and recipient are required for notifications'}), 400
            task = send_notification_task.delay(message, recipient)
        else:
            return jsonify({'error': 'Invalid task type'}), 400
        
        return jsonify({
            'task_id': task.id,
            'status': 'submitted',
            'task_type': task_type
        }), 202
        
    except Exception as e:
        current_app.logger.error(f"Task submission error: {e}")
        return jsonify({'error': 'Failed to submit task'}), 500


@bp.route('/status/<task_id>', methods=['GET'])
@jwt_required()
def get_task_status(task_id):
    """Get status of a specific task."""
    try:
        from app.celery_app import celery
        
        # Get task result from Celery
        task_result = celery.AsyncResult(task_id)
        
        response = {
            'task_id': task_id,
            'status': task_result.status,
            'result': task_result.result if task_result.ready() else None
        }
        
        # Add progress info if available
        if task_result.status == 'PROGRESS':
            response['progress'] = task_result.info
        
        # Get additional info from database
        task_history = TaskHistory.query.filter_by(task_id=task_id).first()
        if task_history:
            response['history'] = task_history.to_dict()
        
        return jsonify(response), 200
        
    except Exception as e:
        current_app.logger.error(f"Task status error: {e}")
        return jsonify({'error': 'Failed to get task status'}), 500


@bp.route('/history', methods=['GET'])
@jwt_required()
def get_task_history():
    """Get task execution history."""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        per_page = min(per_page, 100)  # Limit max results
        
        status_filter = request.args.get('status')
        task_name_filter = request.args.get('task_name')
        
        query = TaskHistory.query
        
        if status_filter:
            query = query.filter_by(status=status_filter)
        
        if task_name_filter:
            query = query.filter_by(task_name=task_name_filter)
        
        tasks = query.order_by(TaskHistory.created_at.desc()).paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        return jsonify({
            'tasks': [task.to_dict() for task in tasks.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': tasks.total,
                'pages': tasks.pages,
                'has_next': tasks.has_next,
                'has_prev': tasks.has_prev
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Task history error: {e}")
        return jsonify({'error': 'Failed to get task history'}), 500


@bp.route('/cancel/<task_id>', methods=['POST'])
@jwt_required()
def cancel_task(task_id):
    """Cancel a running task."""
    try:
        from app.celery_app import celery
        
        # Revoke the task
        celery.control.revoke(task_id, terminate=True)
        
        # Update task history
        task_history = TaskHistory.query.filter_by(task_id=task_id).first()
        if task_history:
            task_history.status = 'REVOKED'
            task_history.completed_at = datetime.utcnow()
            db.session.commit()
        
        return jsonify({
            'task_id': task_id,
            'status': 'cancelled'
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Task cancellation error: {e}")
        return jsonify({'error': 'Failed to cancel task'}), 500


@bp.route('/stats', methods=['GET'])
@jwt_required()
def get_task_stats():
    """Get task execution statistics."""
    try:
        from sqlalchemy import func
        
        # Get task counts by status
        status_counts = db.session.query(
            TaskHistory.status,
            func.count(TaskHistory.id).label('count')
        ).group_by(TaskHistory.status).all()
        
        # Get task counts by name
        task_counts = db.session.query(
            TaskHistory.task_name,
            func.count(TaskHistory.id).label('count')
        ).group_by(TaskHistory.task_name).all()
        
        # Get recent tasks
        recent_tasks = TaskHistory.query.order_by(
            TaskHistory.created_at.desc()
        ).limit(10).all()
        
        stats = {
            'status_distribution': {status: count for status, count in status_counts},
            'task_distribution': {task: count for task, count in task_counts},
            'recent_tasks': [task.to_dict() for task in recent_tasks],
            'total_tasks': TaskHistory.query.count()
        }
        
        return jsonify(stats), 200
        
    except Exception as e:
        current_app.logger.error(f"Task stats error: {e}")
        return jsonify({'error': 'Failed to get task statistics'}), 500
