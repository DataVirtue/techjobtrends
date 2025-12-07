from .celery import app as celery_app

# Expose celery app for `celery -A tech_job_trends_project ...`
__all__ = ('celery_app',)
