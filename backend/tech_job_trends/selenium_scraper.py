"""
LinkedIn Job Scraper using Selenium with undetected-chromedriver
This is more reliable for LinkedIn as it can handle JavaScript rendering
"""
import time
import random
import logging
from typing import List, Dict, Optional
import json
import redis
from django.conf import settings

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException
from django.conf import settings

logger = logging.getLogger(__name__)


class LinkedInSeleniumScraper:
    """LinkedIn scraper using Selenium with undetected Chrome"""
    
    def __init__(self, use_proxy: bool = False, proxy: str = None):
        self.use_proxy = use_proxy
        self.proxy = proxy
        self.driver = None
        self.base_url = "https://www.linkedin.com"
        
    def _setup_driver(self):
        """Setup undetected Chrome driver with proxy if needed"""
        options = uc.ChromeOptions()
        
        # Add proxy if provided
        if self.use_proxy and self.proxy:
            options.add_argument(f'--proxy-server={self.proxy}')
        
        # Additional options to avoid detection
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--headless=new')  # Use new headless mode for Docker
        options.add_argument('--disable-extensions')
        options.add_argument('--disable-software-rasterizer')
        
        # User agent will be set automatically by undetected-chromedriver
        
        try:
            self.driver = uc.Chrome(options=options, version_main=None, use_subprocess=True)
            self.driver.implicitly_wait(10)
            return True
        except Exception as e:
            logger.error(f"Failed to setup Chrome driver: {e}")
            return False
    
    def scrape_job_listings(self, keywords: str = "software engineer", location: str = "", limit: int = 25, stream_task_id: Optional[str] = None) -> List[Dict]:
        """
        Scrape LinkedIn job listings using Selenium
        
        Args:
            keywords: Job search keywords
            location: Location filter
            limit: Maximum number of jobs to scrape
            
        Returns:
            List of job dictionaries
        """
        if not self._setup_driver():
            return []
        print('using selenium scraper to scrape job listings')
        jobs = []
        # Setup redis client if a stream_task_id is provided
        redis_client = None
        list_key = None
        set_key = None
        if stream_task_id:
            try:
                redis_url = getattr(settings, 'CELERY_BROKER_URL', None) or getattr(settings, 'REDIS_URL', 'redis://redis:6379/0')
                redis_client = redis.Redis.from_url(redis_url)
                list_key = f"scrape:{stream_task_id}:jobs"
                set_key = f"scrape:{stream_task_id}:jobids"
            except Exception:
                redis_client = None
        
        try:
            # Construct LinkedIn jobs search URL
            search_url = f"{self.base_url}/jobs/search"
            params = []
            if keywords:
                params.append(f"keywords={keywords.replace(' ', '%20')}")
            if location:
                params.append(f"location={location.replace(' ', '%20')}")
            
            if params:
                search_url += "?" + "&".join(params)
            
            logger.info(f"Navigating to: {search_url}")
            self.driver.get(search_url)
            
            # Wait for page to load
            time.sleep(random.uniform(3, 5))
            
            # Scroll to load more jobs
            scroll_pause_time = 2
            last_height = self.driver.execute_script("return document.body.scrollHeight")
            
            scrolls = 0
            max_scrolls = 5  # Limit scrolling to avoid infinite loops
            
            while len(jobs) < limit and scrolls < max_scrolls:
                # Scroll down
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(scroll_pause_time)
                
                # Try to find "Show more" button and click it
                try:
                    show_more_button = self.driver.find_element(By.CSS_SELECTOR, "button[aria-label='Show more results']")
                    if show_more_button.is_displayed():
                        self.driver.execute_script("arguments[0].click();", show_more_button)
                        time.sleep(2)
                except NoSuchElementException:
                    pass
                
                # Extract jobs from current view
                # We'll re-query the list each iteration and access by index to avoid stale element references
                job_cards = self.driver.find_elements(By.CSS_SELECTOR, "div.job-search-card, li.jobs-search-results__list-item")

                for i in range(len(job_cards)):
                    if len(jobs) >= limit:
                        break

                    try:
                        # Re-find cards each iteration to get a fresh WebElement reference
                        current_cards = self.driver.find_elements(By.CSS_SELECTOR, "div.job-search-card, li.jobs-search-results__list-item")
                        if i >= len(current_cards):
                            break
                        card = current_cards[i]

                        job_data = self._extract_job_data_selenium(card)
                        # Immediately try to fetch full description so we can stream the complete job
                        if job_data and job_data.get('url'):
                            try:
                                job_data['job_description'] = self._scrape_job_description_selenium(job_data['url'])
                            except Exception:
                                # ignore description errors
                                job_data['job_description'] = job_data.get('job_description', '') or ''

                        if job_data and job_data not in jobs:  # Avoid duplicates in the returned list
                            jobs.append(job_data)

    
                    except StaleElementReferenceException:
                        # The card became stale between queries; skip this index and continue
                        logger.debug(f"Stale element at index {i}, skipping")
                        continue
                    except Exception as e:
                        logger.error(f"Error extracting job data: {e}")
                        continue
                
                # Check if we've reached the bottom
                new_height = self.driver.execute_script("return document.body.scrollHeight")
                if new_height == last_height:
                    break
                last_height = new_height
                scrolls += 1
            
            # If we still need more jobs, try clicking on individual job cards to get descriptions
            for i, job in enumerate(jobs):
                if not job.get('job_description') and job.get('url'):
                    try:
                        job['job_description'] = self._scrape_job_description_selenium(job['url'])
                        time.sleep(random.uniform(1, 3))  # Be respectful
                    except Exception as e:
                        logger.error(f"Error getting description for job {i}: {e}")
            
        except Exception as e:
            logger.error(f"Error during scraping: {e}")
        finally:
            self.close()
        
        return jobs[:limit]
    
    def _extract_job_data_selenium(self, card) -> Optional[Dict]:
        """Extract job data from a Selenium WebElement"""
        # Selenium can raise StaleElementReferenceException when the DOM changes; retry a few times
        attempts = 3
        for attempt in range(attempts):
            try:
                # Extract job title
                try:
                    title_elem = card.find_element(By.CSS_SELECTOR, "h3.base-search-card__title, a.base-card__full-link")
                    job_title = title_elem.text.strip()
                except NoSuchElementException:
                    try:
                        title_elem = card.find_element(By.CSS_SELECTOR, "h3, a")
                        job_title = title_elem.text.strip()
                    except NoSuchElementException:
                        job_title = "N/A"

                # Extract company name
                try:
                    company_elem = card.find_element(By.CSS_SELECTOR, "h4.base-search-card__subtitle, a.hidden-nested-link")
                    company_name = company_elem.text.strip()
                except NoSuchElementException:
                    try:
                        company_elem = card.find_element(By.CSS_SELECTOR, "h4, span.job-search-card__subtitle")
                        company_name = company_elem.text.strip()
                    except NoSuchElementException:
                        company_name = "N/A"

                # Extract job URL
                job_url = ""
                try:
                    link_elem = card.find_element(By.CSS_SELECTOR, "a.base-card__full-link, a")
                    href = link_elem.get_attribute('href')
                    if href:
                        job_url = href
                except NoSuchElementException:
                    pass

                return {
                    'job_title': job_title,
                    'company_name': company_name,
                    'url': job_url,
                    'job_description': "",  # Will be filled later
                }
            except StaleElementReferenceException:
                # Element became stale; wait a bit and retry
                logger.debug(f"StaleElementReferenceException on card, retrying ({attempt+1}/{attempts})")
                time.sleep(random.uniform(0.5, 1.0))
                continue
            except Exception as e:
                logger.error(f"Error in _extract_job_data_selenium: {e}")
                return None

        logger.warning("_extract_job_data_selenium: giving up after retries due to stale element")
        return None
    
    def _scrape_job_description_selenium(self, job_url: str) -> str:
        """Scrape job description from detail page"""
        try:
            self.driver.get(job_url)
            time.sleep(random.uniform(2, 4))
            
            # Wait for description to load
            try:
                desc_elem = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "div.show-more-less-html__markup, div.description__text, section.description"))
                )
                return desc_elem.text.strip()
            except TimeoutException:
                # Try alternative selectors
                try:
                    desc_elem = self.driver.find_element(By.CSS_SELECTOR, "div.description__text, section.description")
                    return desc_elem.text.strip()
                except NoSuchElementException:
                    return ""
        except Exception as e:
            logger.error(f"Error scraping description from {job_url}: {e}")
            return ""
    
    def close(self):
        """Close the browser"""
        if self.driver:
            try:
                self.driver.quit()
            except Exception as e:
                logger.error(f"Error closing driver: {e}")

