import os
from pathlib import Path
import environ

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DEBUG=(bool, False)
)
# Read .env file if present
environ.Env.read_env(os.path.join(BASE_DIR.parent, '.env'))

DEBUG = env('DEBUG')
SECRET_KEY = env('SECRET_KEY', default='unsafe-secret-for-dev')
ALLOWED_HOSTS = env('DJANGO_ALLOWED_HOSTS', default='').split()

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'tech_job_trends.apps.TechJobTrendsConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'tech_job_trends_project.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'tech_job_trends_project.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': env('POSTGRES_DB', default='techjobs'),
        'USER': env('POSTGRES_USER', default='techjobs'),
        'PASSWORD': env('POSTGRES_PASSWORD', default='techjobs'),
        'HOST': env('POSTGRES_HOST', default='db'),
        'PORT': env('POSTGRES_PORT', default='5432'),
    }
}

AUTH_PASSWORD_VALIDATORS = []

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = '/vol/static/'

MEDIA_URL = '/media/'
MEDIA_ROOT = '/vol/media/'


# Celery settings
CELERY_BROKER_URL = env('REDIS_URL', default='redis://redis:6379/0')
CELERY_RESULT_BACKEND = env('REDIS_URL', default='redis://redis:6379/0')
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE

# LinkedIn Scraper Settings
# Proxy list format: "http://user:pass@host:port" or "http://host:port" (comma-separated)
LINKEDIN_PROXIES = env('LINKEDIN_PROXIES', default='').split(',') if env('LINKEDIN_PROXIES', default='') else []
LINKEDIN_SCRAPE_DELAY = env.int('LINKEDIN_SCRAPE_DELAY', default=5)  # Delay between requests in seconds
LINKEDIN_MAX_RETRIES = env.int('LINKEDIN_MAX_RETRIES', default=3)
LINKEDIN_USE_UNDETECTED_CHROME = env.bool('LINKEDIN_USE_UNDETECTED_CHROME', default=True)
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
