from celery import Celery

from core.config import settings

# Create Celery app
app = Celery("hodos_marketing")

# Configure Celery
app.conf.update(
    broker_url=settings.CELERY_BROKER_URL if hasattr(settings, "CELERY_BROKER_URL") else "redis://localhost:6379",
    result_backend=settings.REDIS_URL,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

# Auto-discover tasks
app.autodiscover_tasks(["workers.tasks"])
