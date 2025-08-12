"""
Celery tasks package
"""

# Import all tasks to ensure they're registered
from .campaigns import *
from .ai_tasks import *
from .billing import *
from .notifications import *
from .reports import *
from .monitoring import *

__all__ = [
    # Campaign tasks
    'sync_all_campaigns',
    'check_campaign_performance',
    'optimize_campaign',
    'create_campaign_task',
    'pause_underperforming_campaigns',
    
    # AI tasks
    'generate_ad_copy',
    'generate_images',
    'optimize_all_campaigns_ai',
    'analyze_competitors',
    'generate_landing_page_copy',
    'continuous_monitoring',
    'analyze_campaign_with_crew',
    
    # Billing tasks
    'check_usage_limits',
    'process_webhooks',
    'update_subscription_usage',
    
    # Notification tasks
    'send_email',
    'send_campaign_alert',
    'send_performance_report',
    
    # Report tasks
    'generate_daily_reports',
    'generate_weekly_reports',
    'generate_custom_report',
    
    # Monitoring tasks
    'check_system_health',
    'monitor_api_health',
    'check_integration_status'
]