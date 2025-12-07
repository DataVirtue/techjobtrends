# LinkedIn Job Scraper

This scraper allows you to scrape LinkedIn job postings and save them to the database using Celery background tasks with proxy rotation and IP masking capabilities.

## Features

- **Dual Scraper Support**: 
  - Requests-based scraper (faster, lighter)
  - Selenium-based scraper (more reliable, handles JavaScript)
- **Proxy Rotation**: Automatic proxy rotation to avoid IP bans
- **IP Masking**: User agent rotation and anti-detection measures
- **Background Processing**: Celery tasks for async scraping
- **Rate Limiting**: Configurable delays between requests

## Configuration

### Environment Variables

Add these to your `.env` file:

```env
# Proxy configuration (comma-separated list)
LINKEDIN_PROXIES=http://user:pass@proxy1.com:8080,http://proxy2.com:8080

# Scraping settings
LINKEDIN_SCRAPE_DELAY=5  # Delay between requests in seconds
LINKEDIN_MAX_RETRIES=3   # Maximum retry attempts
LINKEDIN_USE_UNDETECTED_CHROME=True  # Use Selenium scraper (True) or requests (False)
```

### Proxy Format

Proxies should be in the format:
- `http://host:port`
- `http://user:pass@host:port`
- `socks5://host:port`

Multiple proxies should be comma-separated.

## Usage

### 1. Run Database Migrations

```bash
docker-compose exec web python manage.py migrate
```

### 2. Using Management Command

```bash
# Basic usage
docker-compose exec web python manage.py scrape_linkedin

# With custom parameters
docker-compose exec web python manage.py scrape_linkedin \
  --keywords "python developer" \
  --location "San Francisco" \
  --limit 50 \
  --use-selenium

# Run asynchronously (returns immediately)
docker-compose exec web python manage.py scrape_linkedin \
  --keywords "data scientist" \
  --async
```

### 3. Using API Endpoint

**Trigger Scraping:**
```bash
curl -X POST http://localhost:8000/scrape/ \
  -H "Content-Type: application/json" \
  -d '{
    "keywords": "software engineer",
    "location": "New York",
    "limit": 25,
    "use_selenium": true
  }'
```

**List Scraped Jobs:**
```bash
# Get all jobs
curl http://localhost:8000/jobs/

# With pagination
curl http://localhost:8000/jobs/?limit=10&offset=0

# Filter by company
curl http://localhost:8000/jobs/?company=Google
```

### 4. Using Celery Task Directly

```python
from tech_job_trends.tasks import scrape_linkedin_jobs

# Run synchronously
result = scrape_linkedin_jobs("python developer", "Remote", 25, True)
print(result)

# Run asynchronously
task = scrape_linkedin_jobs.delay("python developer", "Remote", 25, True)
print(f"Task ID: {task.id}")
```

## Database Model

The `Job` model has the following fields:
- `job_title`: Job title
- `job_description`: Full job description
- `company_name`: Company name
- `url`: LinkedIn job URL
- `created_at`: Timestamp when job was scraped
- `updated_at`: Timestamp when job was last updated

## Important Notes

1. **LinkedIn Terms of Service**: Be aware that scraping LinkedIn may violate their Terms of Service. Use responsibly and consider using LinkedIn's official API.

2. **Rate Limiting**: LinkedIn has rate limiting. The scraper includes delays, but you may need to adjust `LINKEDIN_SCRAPE_DELAY` based on your needs.

3. **Proxy Requirements**: For production use, you'll need reliable proxies. Free proxies may not work well with LinkedIn.

4. **Selenium vs Requests**: 
   - Use Selenium (`use_selenium=True`) for better reliability and JavaScript handling
   - Use Requests (`use_selenium=False`) for faster, lighter scraping (may not work if LinkedIn requires JavaScript)

5. **Docker Setup**: The Dockerfile includes Chrome/Chromium for Selenium. Make sure to rebuild containers after changes:
   ```bash
   docker-compose build
   docker-compose up -d
   ```

## Troubleshooting

### Chrome/Chromium Issues
If Selenium fails, ensure Chrome is properly installed in the container:
```bash
docker-compose exec web google-chrome --version
```

### Proxy Issues
Test your proxies:
```bash
docker-compose exec web python -c "import requests; print(requests.get('http://httpbin.org/ip', proxies={'http': 'YOUR_PROXY'}).text)"
```

### Rate Limiting
If you get 429 errors, increase `LINKEDIN_SCRAPE_DELAY` in settings.

## Monitoring

Check Celery task status:
```bash
# View worker logs
docker-compose logs worker

# View task results (if using result backend)
docker-compose exec web python manage.py shell
>>> from celery.result import AsyncResult
>>> result = AsyncResult('task-id-here')
>>> result.state
>>> result.result
```

