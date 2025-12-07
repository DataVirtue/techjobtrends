import logging
from celery import shared_task
from django.db import transaction
from django.conf import settings
from .models import Job
from .scraper import LinkedInScraper
from .selenium_scraper import LinkedInSeleniumScraper

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def scrape_linkedin_jobs(self, keywords: str = "software engineer", location: str = "", limit: int = 25, use_selenium: bool = None):
    """
    Celery task to scrape LinkedIn jobs and save them to the database
    
    Args:
        keywords: Job search keywords (default: "software engineer")
        location: Location filter (default: "")
        limit: Maximum number of jobs to scrape (default: 25)
        use_selenium: Whether to use Selenium scraper (default: from settings)
    
    Returns:
        dict: Summary of scraping results
    """
    if use_selenium is None:
        use_selenium = settings.LINKEDIN_USE_UNDETECTED_CHROME
    
    logger.info(f"Starting LinkedIn job scraping: keywords={keywords}, location={location}, limit={limit}, use_selenium={use_selenium}")
    
    try:
        if use_selenium:
            scraper = LinkedInSeleniumScraper(use_proxy=bool(settings.LINKEDIN_PROXIES))
        else:
            scraper = LinkedInScraper()
        
        # Scrape jobs
        jobs_data = scraper.scrape_job_listings(keywords=keywords, location=location, limit=limit)
        
        # Save jobs to database
        saved_count = 0
        skipped_count = 0
        error_count = 0
        
        for job_data in jobs_data:
            try:
                # Check if job already exists (by URL)
                if job_data.get('url'):
                    existing_job = Job.objects.filter(url=job_data['url']).first()
                    if existing_job:
                        skipped_count += 1
                        continue
                
                # Create new job
                with transaction.atomic():
                    Job.objects.create(
                        job_title=job_data.get('job_title', 'N/A'),
                        job_description=job_data.get('job_description', ''),
                        company_name=job_data.get('company_name', 'N/A'),
                        url=job_data.get('url', ''),
                    )
                    saved_count += 1
                    
            except Exception as e:
                logger.error(f"Error saving job {job_data.get('job_title', 'Unknown')}: {e}")
                error_count += 1
                continue
        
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
        }
        
        logger.info(f"Scraping completed: {result}")
        return result
        
    except Exception as e:
        logger.error(f"Error in scrape_linkedin_jobs task: {e}", exc_info=True)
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
