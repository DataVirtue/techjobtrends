import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tech_job_trends_project.settings')

app = Celery('tech_job_trends_project')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()
