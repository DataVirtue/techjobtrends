# LinkedIn Scraper Setup Guide

## Quick Start

### 1. Rebuild Docker Containers

The new dependencies need to be installed. Rebuild your containers:

```bash
docker-compose build
docker-compose up -d
```

### 2. Run Migrations

```bash
docker-compose exec web python manage.py migrate
```

### 3. Configure Environment Variables (Optional)

Create or update your `.env` file in the project root:

```env
# Proxy configuration (comma-separated, optional)
LINKEDIN_PROXIES=http://user:pass@proxy1.com:8080,http://proxy2.com:8080

# Scraping settings
LINKEDIN_SCRAPE_DELAY=5
LINKEDIN_MAX_RETRIES=3
LINKEDIN_USE_UNDETECTED_CHROME=True
```

### 4. Test the Scraper

```bash
# Using management command
docker-compose exec web python manage.py scrape_linkedin --keywords "python developer" --limit 10

# Or via API
curl -X POST http://localhost:8000/scrape/ \
  -H "Content-Type: application/json" \
  -d '{"keywords": "python developer", "limit": 10}'
```

## What Was Created

1. **Job Model** (`backend/tech_job_trends/models.py`)
   - Fields: job_title, job_description, company_name, url, created_at, updated_at

2. **Scrapers**:
   - `backend/tech_job_trends/scraper.py` - Requests-based scraper with proxy rotation
   - `backend/tech_job_trends/selenium_scraper.py` - Selenium-based scraper (more reliable)

3. **Celery Tasks** (`backend/tech_job_trends/tasks.py`):
   - `scrape_linkedin_jobs` - Main scraping task
   - `scrape_linkedin_jobs_batch` - Batch scraping for multiple keywords

4. **API Endpoints**:
   - `POST /scrape/` - Trigger scraping
   - `GET /jobs/` - List scraped jobs

5. **Management Command**:
   - `python manage.py scrape_linkedin` - Command-line interface

## Features

✅ Proxy rotation and IP masking
✅ User agent rotation
✅ Rate limiting and delays
✅ Retry logic
✅ Duplicate detection (by URL)
✅ Background task processing with Celery
✅ Both Selenium and Requests-based scrapers

## Important Notes

⚠️ **LinkedIn Terms of Service**: Scraping LinkedIn may violate their ToS. Use responsibly.

⚠️ **Proxies**: For production use, you'll need reliable proxies. Free proxies often don't work well.

⚠️ **Rate Limiting**: LinkedIn has strict rate limits. Adjust `LINKEDIN_SCRAPE_DELAY` as needed.

## Next Steps

1. Rebuild containers: `docker-compose build`
2. Run migrations: `docker-compose exec web python manage.py migrate`
3. Test scraping: Use the management command or API endpoint
4. Monitor tasks: Check `docker-compose logs worker` for Celery task logs

For detailed documentation, see `backend/LINKEDIN_SCRAPER_README.md`

