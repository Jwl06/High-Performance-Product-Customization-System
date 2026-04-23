import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('product_customizer')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
# - namespace='CELERY' means all celery-related configuration keys
#   should have a `CELERY_` prefix.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()

# Concurrency limits. Adjust in production using the CELERY_WORKER_CONCURRENCY environment variable.
app.conf.worker_concurrency = int(os.environ.get('CELERY_WORKER_CONCURRENCY', 4))
app.conf.worker_prefetch_multiplier = 1
app.conf.task_acks_late = True
app.conf.worker_max_tasks_per_child = 50
app.conf.task_soft_time_limit = 240
app.conf.task_time_limit = 300
