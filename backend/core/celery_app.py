"""
Celery configuration for asynchronous task processing
"""

from celery import Celery
from celery.schedules import crontab
from kombu import Exchange, Queue
import os

from core.config_secure import settings


# Create Celery instance
celery_app = Celery(
    'hodos_marketing',
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND
)

# Configure Celery
celery_app.conf.update(
    # Task settings
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    
    # Task execution settings
    task_soft_time_limit=300,  # 5 minutes soft limit
    task_time_limit=600,       # 10 minutes hard limit
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    
    # Worker settings
    worker_prefetch_multiplier=4,
    worker_max_tasks_per_child=1000,
    worker_disable_rate_limits=False,
    
    # Result backend settings
    result_expires=3600,  # Results expire after 1 hour
    result_persistent=True,
    result_compression='gzip',
    
    # Security
    worker_hijack_root_logger=False,
    worker_log_format='[%(asctime)s: %(levelname)s/%(processName)s] %(message)s',
    
    # Task routing
    task_routes={
        'campaigns.sync.*': {'queue': 'campaigns'},
        'campaigns.optimize.*': {'queue': 'campaigns'},
        'ai.generate.*': {'queue': 'ai'},
        'ai.analyze.*': {'queue': 'ai'},
        'billing.*': {'queue': 'billing'},
        'notifications.*': {'queue': 'notifications'},
        'reports.*': {'queue': 'reports'},
        'integrations.*': {'queue': 'integrations'},
        'email.*': {'queue': 'email'}
    },
    
    # Queue configuration
    task_queues=(
        Queue('default', Exchange('default'), routing_key='default'),
        Queue('campaigns', Exchange('campaigns'), routing_key='campaigns.*'),
        Queue('ai', Exchange('ai'), routing_key='ai.*'),
        Queue('billing', Exchange('billing'), routing_key='billing.*'),
        Queue('notifications', Exchange('notifications'), routing_key='notifications.*'),
        Queue('reports', Exchange('reports'), routing_key='reports.*'),
        Queue('integrations', Exchange('integrations'), routing_key='integrations.*'),
        Queue('email', Exchange('email'), routing_key='email.*'),
        Queue('priority', Exchange('priority'), routing_key='priority.*', priority=10)
    ),
    
    # Beat schedule for periodic tasks
    beat_schedule={
        # Sync campaigns every 30 minutes
        'sync-all-campaigns': {
            'task': 'campaigns.sync.sync_all_campaigns',
            'schedule': crontab(minute='*/30'),
            'options': {'queue': 'campaigns'}
        },
        
        # Check campaign performance every hour
        'check-campaign-performance': {
            'task': 'campaigns.optimize.check_performance',
            'schedule': crontab(minute=0),
            'options': {'queue': 'campaigns'}
        },
        
        # Run AI optimization every 6 hours
        'ai-campaign-optimization': {
            'task': 'ai.analyze.optimize_all_campaigns',
            'schedule': crontab(hour='*/6', minute=0),
            'options': {'queue': 'ai'}
        },
        
        # Generate daily reports at 2 AM
        'generate-daily-reports': {
            'task': 'reports.generate_daily_reports',
            'schedule': crontab(hour=2, minute=0),
            'options': {'queue': 'reports'}
        },
        
        # Check billing and usage daily at 3 AM
        'check-billing-usage': {
            'task': 'billing.check_usage_limits',
            'schedule': crontab(hour=3, minute=0),
            'options': {'queue': 'billing'}
        },
        
        # Clean up old data weekly
        'cleanup-old-data': {
            'task': 'maintenance.cleanup_old_data',
            'schedule': crontab(day_of_week=0, hour=4, minute=0),
            'options': {'queue': 'default'}
        },
        
        # Monitor system health every 5 minutes
        'monitor-system-health': {
            'task': 'monitoring.check_system_health',
            'schedule': crontab(minute='*/5'),
            'options': {'queue': 'priority', 'priority': 10}
        },
        
        # Send daily digest emails at 8 AM
        'send-daily-digest': {
            'task': 'email.send.daily_digest',
            'schedule': crontab(hour=8, minute=0),
            'options': {'queue': 'email'}
        },
        
        # Send weekly reports every Monday at 9 AM
        'send-weekly-reports': {
            'task': 'email.send.weekly_report',
            'schedule': crontab(day_of_week=1, hour=9, minute=0),
            'options': {'queue': 'email'}
        },
        
        # Clean up email bounces daily at 1 AM
        'cleanup-email-bounces': {
            'task': 'email.cleanup.bounces',
            'schedule': crontab(hour=1, minute=0),
            'options': {'queue': 'email'}
        }
    },
    
    # Error handling
    task_annotations={
        '*': {
            'rate_limit': '100/m',
            'max_retries': 3,
            'default_retry_delay': 60
        }
    }
)

# Auto-discover tasks
celery_app.autodiscover_tasks(['workers.tasks'])

# Celery signals for monitoring
from celery.signals import task_prerun, task_postrun, task_failure

@task_prerun.connect
def task_prerun_handler(sender=None, task_id=None, task=None, args=None, kwargs=None, **kw):
    """Log task start"""
    print(f"Task {task.name}[{task_id}] starting...")

@task_postrun.connect
def task_postrun_handler(sender=None, task_id=None, task=None, args=None, kwargs=None, result=None, **kw):
    """Log task completion"""
    print(f"Task {task.name}[{task_id}] completed with result: {result}")

@task_failure.connect
def task_failure_handler(sender=None, task_id=None, exception=None, args=None, kwargs=None, traceback=None, **kw):
    """Handle task failures"""
    print(f"Task {sender.name}[{task_id}] failed with exception: {exception}")
    # In production, send alerts to monitoring service