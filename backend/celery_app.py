import os
from celery import Celery

# Use Redis as the broker and the backend for task results
broker_url = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
result_backend = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0")

celery_app = Celery(
    "financial_tasks",
    broker=broker_url,
    backend=result_backend,
    include=["tasks"]
)

# Optional configuration, see the application user guide.
celery_app.conf.update(
    result_expires=3600,
    timezone='Asia/Kolkata',
)

# Celery Beat schedule for Watch Mode
celery_app.conf.beat_schedule = {
    'monitor-watchlist-every-15-mins': {
        'task': 'tasks.monitor_watchlist',
        'schedule': 900.0, # 15 minutes
    },
    'nightly-database-update': {
        'task': 'tasks.nightly_database_update',
        'schedule': 86400.0, # Daily
    }
}

if __name__ == '__main__':
    celery_app.start()
