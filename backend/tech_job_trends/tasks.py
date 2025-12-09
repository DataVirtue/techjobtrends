import logging
import json
import redis
from celery import shared_task
from django.db import transaction
from django.conf import settings
from celery import states
from .models import Job
from .scraper import LinkedInScraper
from .selenium_scraper import LinkedInSeleniumScraper

logger = logging.getLogger(__name__)


def run_scrape(
    keywords: str = "software engineer",
    location: str = "",
    limit: int = 25,
    use_selenium: bool = None,
    progress_callback=None,
    stream_task_id: str = None,
) -> dict:
    """
    Run the LinkedIn scraping flow synchronously and return a summary plus job data.
    This is used by both the Celery task and the synchronous UI/API endpoint.
    progress_callback: optional callable(current:int, total:int) for progress reporting.
    """
    if use_selenium is None:
        use_selenium = settings.LINKEDIN_USE_UNDETECTED_CHROME
    
    logger.info(f"Starting LinkedIn job scraping: keywords={keywords}, location={location}, limit={limit}, use_selenium={use_selenium}")
    print(f"Print Starting LinkedIn job scraping: keywords={keywords}, location={location}, limit={limit}, use_selenium={use_selenium}")
    try:
        if use_selenium:
            scraper = LinkedInSeleniumScraper(use_proxy=bool(settings.LINKEDIN_PROXIES))
            # pass through optional stream/task id so scraper can push per-job updates to redis
            scraper_stream_id = stream_task_id
        else:
            scraper = LinkedInScraper()
            scraper_stream_id = None

        # Scrape jobs. Only pass stream_task_id when using the Selenium scraper
        if isinstance(scraper, LinkedInSeleniumScraper):
            jobs_data = scraper.scrape_job_listings(keywords=keywords, location=location, limit=limit, stream_task_id=scraper_stream_id)
        else:
            jobs_data = scraper.scrape_job_listings(keywords=keywords, location=location, limit=limit, progress_callback=progress_callback)
        
        # Save jobs to database
        saved_count = 0
        skipped_count = 0
        error_count = 0
        
        saved_jobs_meta = []

        for idx, job_data in enumerate(jobs_data, start=1):
            try:
                # Check if job already exists (by URL)
                if job_data.get('url'):
                    existing_job = Job.objects.filter(url=job_data['url']).first()
                    if existing_job:
                        skipped_count += 1
                        if progress_callback:
                            progress_callback(
                                idx,
                                limit,
                                {
                                    'saved': saved_count,
                                    'skipped': skipped_count,
                                    'errors': error_count,
                                    'jobs': list(saved_jobs_meta),
                                },
                            )
                        continue
                
                # Create new job
                with transaction.atomic():
                    job_obj = Job.objects.create(
                        job_title=job_data.get('job_title', 'N/A'),
                        job_description=job_data.get('job_description', ''),
                        company_name=job_data.get('company_name', 'N/A'),
                        url=job_data.get('url', ''),
                    )
                    saved_count += 1
                    saved_jobs_meta.append(
                        {
                            'id': job_obj.id,
                            'job_title': job_obj.job_title,
                            'company_name': job_obj.company_name,
                            'url': job_obj.url,
                            'job_description': job_obj.job_description[:500]
                            + ('...' if len(job_obj.job_description) > 500 else ''),
                            'created_at': job_obj.created_at.isoformat(),
                        }
                    )
                    
            except Exception as e:
                logger.error(f"Error saving job {job_data.get('job_title', 'Unknown')}: {e}")
                error_count += 1
                continue
            finally:
                if progress_callback:
                    progress_callback(
                        idx,
                        limit,
                        {
                            'saved': saved_count,
                            'skipped': skipped_count,
                            'errors': error_count,
                            'jobs': list(saved_jobs_meta),
                        },
                    )
        
        # Close scraper
        if hasattr(scraper, 'close'):
            scraper.close()
        
        result = {
            'status': 'success',
            'scraped': len(jobs_data),
            'saved': saved_count,
            'skipped': skipped_count,
            'errors': error_count,
            'keywords': keywords,
            'location': location,
            'jobs': jobs_data,
            'progress_jobs': saved_jobs_meta,
        }
        
        logger.info(f"Scraping completed: {result}")
        return result
        
    except Exception as e:
        logger.error(f"Error in run_scrape: {e}", exc_info=True)
        raise


@shared_task(bind=True, max_retries=3)
def scrape_linkedin_jobs(self, keywords: str = "software engineer", location: str = "", limit: int = 25, use_selenium: bool = None):
    """
    Celery task wrapper around run_scrape.
    """
    try:
        # Setup redis client from Celery broker url (or REDIS_URL setting)
        redis_url = getattr(settings, 'CELERY_BROKER_URL', None) or getattr(settings, 'REDIS_URL', 'redis://redis:6379/0')
        try:
            redis_client = redis.Redis.from_url(redis_url)
        except Exception:
            redis_client = None

        task_id = str(self.request.id or '')
        list_key = f"scrape:{task_id}:jobs"
        set_key = f"scrape:{task_id}:jobids"

        def progress_cb(current, total, meta=None):
            # Update Celery task state
            self.update_state(
                state='PROGRESS',
                meta={
                    'current': current,
                    'total': total,
                    'keywords': keywords,
                    'location': location,
                    **(meta or {}),
                },
            )


        return run_scrape(
            keywords,
            location,
            limit,
            use_selenium,
            progress_callback=progress_cb,
            stream_task_id=task_id,
        )
    except Exception as e:
        # Retry the task
        raise self.retry(exc=e, countdown=60 * (self.request.retries + 1))


@shared_task
def scrape_linkedin_jobs_batch(keywords_list: list, location: str = "", limit_per_keyword: int = 25):
    """
    Scrape LinkedIn jobs for multiple keywords
    
    Args:
        keywords_list: List of keyword strings to search
        location: Location filter
        limit_per_keyword: Number of jobs to scrape per keyword
    
    Returns:
        dict: Summary of all scraping results
    """
    total_saved = 0
    total_skipped = 0
    total_errors = 0
    
    results = []
    
    for keywords in keywords_list:
        try:
            result = scrape_linkedin_jobs.delay(keywords, location, limit_per_keyword)
            # Wait for result (or you can make this async)
            task_result = result.get(timeout=600)  # 10 minute timeout
            
            total_saved += task_result.get('saved', 0)
            total_skipped += task_result.get('skipped', 0)
            total_errors += task_result.get('errors', 0)
            results.append(task_result)
            
        except Exception as e:
            logger.error(f"Error scraping for keywords '{keywords}': {e}")
            total_errors += 1
    
    return {
        'status': 'completed',
        'total_saved': total_saved,
        'total_skipped': total_skipped,
        'total_errors': total_errors,
        'results': results,
    }
