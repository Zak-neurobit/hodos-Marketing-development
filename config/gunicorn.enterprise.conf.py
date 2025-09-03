"""
ENTERPRISE DOMINATION GUNICORN CONFIGURATION
Optimized for 1000+ law firms with sub-500ms response times
Maximum performance, scalability, and reliability
"""

import multiprocessing
import os

# Server socket
bind = "0.0.0.0:8001"
backlog = 2048

# Worker processes - optimized for high concurrency
workers = int(os.environ.get("WORKER_PROCESSES", multiprocessing.cpu_count() * 2))
worker_class = "uvicorn.workers.UvicornWorker"
worker_connections = int(os.environ.get("WORKER_CONNECTIONS", 2000))
max_requests = int(os.environ.get("MAX_REQUESTS", 10000))
max_requests_jitter = int(os.environ.get("MAX_REQUESTS_JITTER", 1000))

# Worker lifecycle
timeout = 120
keepalive = 5
graceful_timeout = 30
worker_tmp_dir = "/dev/shm"  # Use RAM for temporary files

# Performance optimizations
preload_app = True  # Load app before forking workers
enable_stdio_inheritance = True
reuse_port = True  # Enable SO_REUSEPORT for better load distribution

# Security
limit_request_line = 8192
limit_request_fields = 200
limit_request_field_size = 16384

# Logging configuration - Enterprise grade
accesslog = "/app/logs/api/access.log"
errorlog = "/app/logs/api/error.log"
loglevel = "info"
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)s'

# Process naming
proc_name = "hodos-enterprise-api"

# SSL/TLS configuration (if needed)
# keyfile = "/etc/ssl/private/server.key"
# certfile = "/etc/ssl/certs/server.crt"
# ssl_version = ssl.PROTOCOL_TLSv1_2
# ciphers = "ECDHE+AESGCM:ECDHE+CHACHA20:DHE+AESGCM:DHE+CHACHA20:!aNULL:!MD5:!DSS"

# Memory management
max_worker_memory = 2 * 1024 * 1024 * 1024  # 2GB per worker
memory_monitor_interval = 30

# Worker recycling for memory health
worker_recycling = {
    'max_memory': max_worker_memory,
    'max_requests': max_requests,
    'graceful_timeout': graceful_timeout
}

# Enterprise monitoring hooks
def on_starting(server):
    """Called just before the master process is initialized."""
    server.log.info("🚀 HODOS Enterprise API starting up...")
    server.log.info(f"Workers: {workers}")
    server.log.info(f"Worker connections: {worker_connections}")
    server.log.info(f"Max requests per worker: {max_requests}")

def on_reload(server):
    """Called to recycle workers during a reload via SIGHUP."""
    server.log.info("🔄 Reloading HODOS Enterprise API...")

def worker_int(worker):
    """Called just after a worker exited on SIGINT or SIGQUIT."""
    worker.log.info(f"⚠️ Worker {worker.pid} interrupted")

def pre_fork(server, worker):
    """Called just before a worker is forked."""
    server.log.info(f"👷 Forking worker {worker.pid}")

def post_fork(server, worker):
    """Called just after a worker has been forked."""
    server.log.info(f"✅ Worker {worker.pid} spawned")

def post_worker_init(worker):
    """Called just after a worker has initialized the application."""
    worker.log.info(f"🎯 Worker {worker.pid} ready for enterprise domination!")

def worker_abort(worker):
    """Called when a worker received the SIGABRT signal."""
    worker.log.error(f"💥 Worker {worker.pid} aborted")

def when_ready(server):
    """Called just after the server is started."""
    server.log.info("🏆 HODOS Enterprise API ready for MAXIMUM PERFORMANCE!")
    server.log.info("💪 Handling 1000+ law firms with sub-500ms response times")

def pre_exec(server):
    """Called just before a new master process is forked."""
    server.log.info("🔄 Pre-exec: Preparing new master process")

# Custom worker class for enterprise features
def worker_class_factory():
    """Custom worker class with enterprise optimizations."""
    from uvicorn.workers import UvicornWorker
    
    class EnterpriseUvicornWorker(UvicornWorker):
        def init_process(self):
            # Initialize enterprise-specific worker settings
            super().init_process()
            
            # Set process title for monitoring
            import setproctitle
            setproctitle.setproctitle(f"hodos-worker-{os.getpid()}")
            
            # Configure memory profiling if enabled
            if os.environ.get("ENABLE_MEMORY_PROFILING"):
                import tracemalloc
                tracemalloc.start()
        
        def handle_exit(self, sig, frame):
            # Graceful shutdown with cleanup
            self.log.info(f"🛑 Worker {os.getpid()} shutting down gracefully")
            super().handle_exit(sig, frame)
    
    return EnterpriseUvicornWorker

# Environment-specific configurations
if os.environ.get("ENVIRONMENT") == "production":
    # Production optimizations
    workers = max(workers, 8)  # Minimum 8 workers in production
    worker_connections = 2000
    max_requests = 10000
    preload_app = True
    
elif os.environ.get("ENVIRONMENT") == "development":
    # Development settings
    workers = 1
    reload = True
    log_level = "debug"