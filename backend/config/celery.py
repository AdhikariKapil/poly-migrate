import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("poly_migrate")

# Load all CELERY_* settings from Django settings.py
app.config_from_object("django.conf:settings", namespace="CELERY")

# Auto-discover task.pyapp.autodiscover_tasks() in all INSTALLED_APPS
app.autodiscover_tasks()
