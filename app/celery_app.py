"""
Celery configuration and task definitions.
"""

import os
import socket
import psutil
from datetime import datetime
from celery import Celery
from flask import current_app

from app import db, redis_client
from app.models import TaskHistory, NodeHeartbeat
from config import Config

# Initialize Celery
celery = Celery('ha_api')
celery.conf.update(
    broker_url=Config.CELERY_BROKER_URL,
    result_backend=Config.CELERY_RESULT_BACKEND,
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)


def make_celery(app):
    """Create Celery instance with Flask app context."""
    celery.conf.update(app.config)
    
    class ContextTask(celery.Task):
        """Make celery tasks work with Flask app context."""
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)
    
    celery.Task = ContextTask
    return celery


@celery.task(bind=True)
def sample_task(self, data):
    """Sample background task."""
    try:
        task_id = self.request.id
        
        # Log task start
        task_history = TaskHistory(
            task_id=task_id,
            task_name='sample_task',
            status='STARTED',
            started_at=datetime.utcnow()
        )
        db.session.add(task_history)
        db.session.commit()
        
        # Simulate work
        import time
        for i in range(10):
            self.update_state(
                state='PROGRESS',
                meta={'current': i, 'total': 10, 'status': f'Processing step {i+1}'}
            )
            time.sleep(1)
        
        # Task completed
        result = {'status': 'completed', 'data': data, 'processed_at': datetime.utcnow().isoformat()}
        
        # Update task history
        task_history = TaskHistory.query.filter_by(task_id=task_id).first()
        if task_history:
            task_history.status = 'SUCCESS'
            task_history.result = str(result)
            task_history.completed_at = datetime.utcnow()
            db.session.commit()
        
        return result
        
    except Exception as e:
        # Update task history with error
        task_history = TaskHistory.query.filter_by(task_id=task_id).first()
        if task_history:
            task_history.status = 'FAILURE'
            task_history.error = str(e)
            task_history.completed_at = datetime.utcnow()
            db.session.commit()
        
        raise


@celery.task(bind=True)
def data_processing_task(self, data):
    """Data processing background task."""
    try:
        task_id = self.request.id
        
        # Log task start
        task_history = TaskHistory(
            task_id=task_id,
            task_name='data_processing_task',
            status='STARTED',
            started_at=datetime.utcnow()
        )
        db.session.add(task_history)
        db.session.commit()
        
        # Process data (simulate heavy computation)
        import time
        import json
        
        processed_data = []
        total_items = len(data) if isinstance(data, list) else 1
        
        for i, item in enumerate(data if isinstance(data, list) else [data]):
            self.update_state(
                state='PROGRESS',
                meta={
                    'current': i + 1,
                    'total': total_items,
                    'status': f'Processing item {i + 1} of {total_items}'
                }
            )
            
            # Simulate processing time
            time.sleep(2)
            
            # Process item
            processed_item = {
                'original': item,
                'processed': True,
                'processed_at': datetime.utcnow().isoformat(),
                'hash': hash(str(item))
            }
            processed_data.append(processed_item)
        
        result = {
            'status': 'completed',
            'processed_items': len(processed_data),
            'data': processed_data,
            'completed_at': datetime.utcnow().isoformat()
        }
        
        # Update task history
        task_history = TaskHistory.query.filter_by(task_id=task_id).first()
        if task_history:
            task_history.status = 'SUCCESS'
            task_history.result = json.dumps(result)
            task_history.completed_at = datetime.utcnow()
            db.session.commit()
        
        return result
        
    except Exception as e:
        # Update task history with error
        task_history = TaskHistory.query.filter_by(task_id=task_id).first()
        if task_history:
            task_history.status = 'FAILURE'
            task_history.error = str(e)
            task_history.completed_at = datetime.utcnow()
            db.session.commit()
        
        raise


@celery.task(bind=True)
def send_notification_task(self, message, recipient):
    """Send notification background task."""
    try:
        task_id = self.request.id
        
        # Log task start
        task_history = TaskHistory(
            task_id=task_id,
            task_name='send_notification_task',
            status='STARTED',
            started_at=datetime.utcnow()
        )
        db.session.add(task_history)
        db.session.commit()
        
        # Simulate sending notification
        import time
        time.sleep(3)
        
        result = {
            'status': 'sent',
            'message': message,
            'recipient': recipient,
            'sent_at': datetime.utcnow().isoformat()
        }
        
        # Update task history
        task_history = TaskHistory.query.filter_by(task_id=task_id).first()
        if task_history:
            task_history.status = 'SUCCESS'
            task_history.result = str(result)
            task_history.completed_at = datetime.utcnow()
            db.session.commit()
        
        return result
        
    except Exception as e:
        # Update task history with error
        task_history = TaskHistory.query.filter_by(task_id=task_id).first()
        if task_history:
            task_history.status = 'FAILURE'
            task_history.error = str(e)
            task_history.completed_at = datetime.utcnow()
            db.session.commit()
        
        raise


@celery.task
def heartbeat_task():
    """Periodic heartbeat task to track node health."""
    try:
        node_id = os.environ.get('NODE_ID', socket.gethostname())
        hostname = socket.gethostname()
        
        # Get system metrics
        cpu_usage = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # Get IP address
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip_address = s.getsockname()[0]
            s.close()
        except Exception:
            ip_address = '127.0.0.1'
        
        # Update or create heartbeat record
        heartbeat = NodeHeartbeat.query.filter_by(node_id=node_id).first()
        
        if heartbeat:
            heartbeat.hostname = hostname
            heartbeat.ip_address = ip_address
            heartbeat.cpu_usage = cpu_usage
            heartbeat.memory_usage = memory.percent
            heartbeat.disk_usage = disk.percent
            heartbeat.last_heartbeat = datetime.utcnow()
            heartbeat.status = 'active'
        else:
            heartbeat = NodeHeartbeat(
                node_id=node_id,
                hostname=hostname,
                ip_address=ip_address,
                port=int(os.environ.get('API_PORT', 8000)),
                cpu_usage=cpu_usage,
                memory_usage=memory.percent,
                disk_usage=disk.percent,
                status='active'
            )
            db.session.add(heartbeat)
        
        db.session.commit()
        
        # Also store in Redis for quick access
        try:
            heartbeat_data = {
                'node_id': node_id,
                'hostname': hostname,
                'ip_address': ip_address,
                'cpu_usage': cpu_usage,
                'memory_usage': memory.percent,
                'disk_usage': disk.percent,
                'last_heartbeat': datetime.utcnow().isoformat(),
                'status': 'active'
            }
            redis_client.setex(f'heartbeat:{node_id}', 300, str(heartbeat_data))
        except Exception as e:
            current_app.logger.warning(f"Failed to store heartbeat in Redis: {e}")
        
        return {'status': 'success', 'node_id': node_id}
        
    except Exception as e:
        current_app.logger.error(f"Heartbeat task error: {e}")
        raise


# Configure periodic tasks
celery.conf.beat_schedule = {
    'heartbeat-every-30-seconds': {
        'task': 'app.celery_app.heartbeat_task',
        'schedule': 30.0,
    },
}
celery.conf.timezone = 'UTC'
