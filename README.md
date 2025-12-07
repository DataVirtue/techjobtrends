# tech_job_trends (Django + Celery + Postgres) scaffold

This repository contains a minimal Django project scaffold wired to use PostgreSQL and Celery (with Redis) via Docker Compose.

Quick start (Windows Powershell):

1. Copy `.env.example` to `.env` and fill values.
2. From repository root run:

```powershell
docker compose up --build
```

Services:
- web: Django + Gunicorn
- worker: Celery worker
- db: PostgreSQL
- redis: Redis for Celery broker

Notes:
- This is a minimal starter. Update SECRET_KEY, allowed hosts and other production settings before deploying.
