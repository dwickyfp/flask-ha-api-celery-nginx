"""
Health check and monitoring blueprint.
"""

import socket
import psutil
from datetime import datetime, timedelta
from flask import Blueprint, jsonify, current_app
from sqlalchemy import text

from app import db, redis_client
from app.models import NodeHeartbeat

bp = Blueprint('health', __name__)


@bp.route('/ping', methods=['GET'])
def ping():
    """Simple ping endpoint."""
    return jsonify({
        'status': 'ok',
        'timestamp': datetime.utcnow().isoformat()
    }), 200


@bp.route('/status', methods=['GET'])
def health_status():
    """Comprehensive health check."""
    try:
        health_data = {
            'status': 'healthy',
            'timestamp': datetime.utcnow().isoformat(),
            'node_id': current_app.config.get('NODE_ID', socket.gethostname()),
            'hostname': socket.gethostname()
        }
        
        # Check database connectivity
        try:
            db.session.execute(text('SELECT 1'))
            health_data['database'] = 'connected'
        except Exception as e:
            health_data['database'] = f'error: {str(e)}'
            health_data['status'] = 'unhealthy'
        
        # Check Redis connectivity
        try:
            redis_client.ping()
            health_data['redis'] = 'connected'
        except Exception as e:
            health_data['redis'] = f'error: {str(e)}'
            health_data['status'] = 'degraded'
        
        # Get system metrics
        try:
            health_data['system'] = {
                'cpu_usage': psutil.cpu_percent(interval=1),
                'memory_usage': psutil.virtual_memory().percent,
                'disk_usage': psutil.disk_usage('/').percent,
                'load_average': psutil.getloadavg() if hasattr(psutil, 'getloadavg') else None
            }
        except Exception as e:
            health_data['system'] = f'error: {str(e)}'
        
        # Get Celery worker status
        try:
            from app.celery_app import celery
            inspect = celery.control.inspect()
            active_workers = inspect.active()
            health_data['celery'] = {
                'workers': len(active_workers) if active_workers else 0,
                'active': bool(active_workers)
            }
        except Exception as e:
            health_data['celery'] = f'error: {str(e)}'
        
        return jsonify(health_data), 200 if health_data['status'] == 'healthy' else 503
        
    except Exception as e:
        current_app.logger.error(f"Health check error: {e}")
        return jsonify({
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500


@bp.route('/nodes', methods=['GET'])
def get_nodes():
    """Get all registered nodes and their status."""
    try:
        # Get nodes from database
        nodes = NodeHeartbeat.query.all()
        
        # Check which nodes are active (heartbeat within last 2 minutes)
        threshold = datetime.utcnow() - timedelta(minutes=2)
        
        node_data = []
        for node in nodes:
            node_dict = node.to_dict()
            
            # Determine if node is active based on last heartbeat
            last_heartbeat = datetime.fromisoformat(node_dict['last_heartbeat'].replace('Z', '+00:00'))
            if hasattr(last_heartbeat, 'replace'):
                last_heartbeat = last_heartbeat.replace(tzinfo=None)
            
            node_dict['is_active'] = last_heartbeat > threshold
            node_dict['time_since_heartbeat'] = (datetime.utcnow() - last_heartbeat).total_seconds()
            
            node_data.append(node_dict)
        
        return jsonify({
            'nodes': node_data,
            'total_nodes': len(node_data),
            'active_nodes': len([n for n in node_data if n['is_active']]),
            'timestamp': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Get nodes error: {e}")
        return jsonify({'error': 'Failed to get nodes'}), 500


@bp.route('/metrics', methods=['GET'])
def get_health_metrics():
    """Get system health metrics."""
    try:
        metrics = {}
        
        # System metrics
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            metrics['system'] = {
                'cpu_usage_percent': cpu_percent,
                'memory_total_gb': round(memory.total / (1024**3), 2),
                'memory_used_gb': round(memory.used / (1024**3), 2),
                'memory_usage_percent': memory.percent,
                'disk_total_gb': round(disk.total / (1024**3), 2),
                'disk_used_gb': round(disk.used / (1024**3), 2),
                'disk_usage_percent': round(disk.percent, 2)
            }
        except Exception as e:
            metrics['system'] = f'error: {str(e)}'
        
        # Database metrics
        try:
            total_users = db.session.execute('SELECT COUNT(*) FROM users').scalar()
            total_heartbeats = db.session.execute('SELECT COUNT(*) FROM node_heartbeats').scalar()
            total_tasks = db.session.execute('SELECT COUNT(*) FROM task_history').scalar()
            
            metrics['database'] = {
                'total_users': total_users,
                'total_heartbeats': total_heartbeats,
                'total_tasks': total_tasks
            }
        except Exception as e:
            metrics['database'] = f'error: {str(e)}'
        
        # Redis metrics
        try:
            redis_info = redis_client.info()
            metrics['redis'] = {
                'used_memory_mb': round(redis_info.get('used_memory', 0) / (1024*1024), 2),
                'total_connections': redis_info.get('total_connections_received', 0),
                'connected_clients': redis_info.get('connected_clients', 0),
                'keyspace_hits': redis_info.get('keyspace_hits', 0),
                'keyspace_misses': redis_info.get('keyspace_misses', 0)
            }
        except Exception as e:
            metrics['redis'] = f'error: {str(e)}'
        
        metrics['timestamp'] = datetime.utcnow().isoformat()
        
        return jsonify(metrics), 200
        
    except Exception as e:
        current_app.logger.error(f"Health metrics error: {e}")
        return jsonify({'error': 'Failed to get health metrics'}), 500


@bp.route('/heartbeat', methods=['POST'])
def update_heartbeat():
    """Manually update node heartbeat."""
    try:
        from app.celery_app import heartbeat_task
        
        # Trigger heartbeat task
        task = heartbeat_task.delay()
        
        return jsonify({
            'status': 'heartbeat_triggered',
            'task_id': task.id,
            'timestamp': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Heartbeat update error: {e}")
        return jsonify({'error': 'Failed to update heartbeat'}), 500
