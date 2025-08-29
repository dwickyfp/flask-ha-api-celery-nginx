#!/usr/bin/env python3
"""
Gunicorn configuration file for the HA API application.
"""

import os
import multiprocessing

# Server socket
bind = f"0.0.0.0:{os.environ.get('API_PORT', 8000)}"
backlog = 2048

# Worker processes
workers = int(os.environ.get('API_WORKERS', multiprocessing.cpu_count() * 2 + 1))
worker_class = "sync"
worker_connections = 1000
timeout = 30
keepalive = 5
max_requests = 1000
max_requests_jitter = 50

# Logging
accesslog = "-"
errorlog = "-"
loglevel = "info"
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)s'

# Process naming
proc_name = f"ha_api_worker_{os.environ.get('NODE_ID', 'unknown')}"

# Server mechanics
preload_app = True
daemon = False
pidfile = f"/tmp/gunicorn_{os.environ.get('API_PORT', 8000)}.pid"
user = None
group = None
tmp_upload_dir = None

# SSL (for production)
# keyfile = "/path/to/keyfile"
# certfile = "/path/to/certfile"

def when_ready(server):
    """Called just after the server is started."""
    server.log.info("Server is ready. Spawning workers")

def worker_int(worker):
    """Called just after a worker has been killed."""
    worker.log.info("Worker received INT or QUIT signal")

def pre_fork(server, worker):
    """Called just before a worker is forked."""
    server.log.info("Worker spawned (pid: %s)", worker.pid)

def post_fork(server, worker):
    """Called just after a worker has been forked."""
    server.log.info("Worker spawned (pid: %s)", worker.pid)

def worker_abort(worker):
    """Called when a worker receives the SIGABRT signal."""
    worker.log.info("Worker received SIGABRT signal")
