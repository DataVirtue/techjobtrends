"""
LinkedIn Job Scraper with Proxy Rotation and IP Masking
"""
import sys
import time
import random
import logging
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
from django.conf import settings

logger = logging.getLogger(__name__)


class ProxyRotator:
    """Manages proxy rotation for requests"""
    
    def __init__(self, proxies: List[str] = None):
        self.proxies = proxies or []
        self.current_proxy_index = 0
        self.failed_proxies = set()
    
    def get_proxy(self) -> Optional[Dict[str, str]]:
        """Get the next proxy in rotation"""
        if not self.proxies:
            return None
        
        # Filter out failed proxies
        available_proxies = [p for p in self.proxies if p not in self.failed_proxies]
        
        if not available_proxies:
            # Reset failed proxies if all are marked as failed
            logger.warning("All proxies failed, resetting failed list")
            self.failed_proxies.clear()
            available_proxies = self.proxies
        
        if available_proxies:
            proxy = available_proxies[self.current_proxy_index % len(available_proxies)]
            self.current_proxy_index += 1
            return {'http': proxy, 'https': proxy}
        
        return None
    
    def mark_failed(self, proxy: str):
        """Mark a proxy as failed"""
        if proxy:
            self.failed_proxies.add(proxy)
            logger.warning(f"Marked proxy as failed: {proxy[:20]}...")


class LinkedInScraper:
    """LinkedIn job scraper with proxy rotation and anti-detection measures"""
    
    def __init__(self):
        # Filter out empty strings from proxy list
        proxies = [p.strip() for p in settings.LINKEDIN_PROXIES if p.strip()]
        self.proxy_rotator = ProxyRotator(proxies)
        self.ua = UserAgent()
        self.session = requests.Session()
        self.base_url = "https://www.linkedin.com"
        self.jobs_url = "https://www.linkedin.com/jobs/search"
        
    def get_headers(self) -> Dict[str, str]:
        """Generate realistic browser headers"""
        return {
            'User-Agent': self.ua.random,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0',
        }
    
    def make_request(self, url: str, params: Dict = None, retries: int = None) -> Optional[requests.Response]:
        """Make a request with proxy rotation and retry logic"""
        retries = retries or settings.LINKEDIN_MAX_RETRIES
        
        for attempt in range(retries):
            try:
                proxy = self.proxy_rotator.get_proxy()
                headers = self.get_headers()
                
                # Add random delay to avoid rate limiting
                time.sleep(random.uniform(settings.LINKEDIN_SCRAPE_DELAY, settings.LINKEDIN_SCRAPE_DELAY * 2))
                
                response = self.session.get(
                    url,
                    params=params,
                    headers=headers,
                    proxies=proxy,
                    timeout=30,
                    allow_redirects=True
                )
                
                # Check if request was successful
                if response.status_code == 200:
                    return response
                elif response.status_code == 403:
                    logger.warning(f"Access forbidden (403) for {url}. May need to use Selenium or different approach.")
                    if proxy:
                        self.proxy_rotator.mark_failed(proxy.get('http', ''))
                elif response.status_code == 429:
                    logger.warning(f"Rate limited (429). Waiting longer...")
                    time.sleep(random.uniform(10, 20))
                    if proxy:
                        self.proxy_rotator.mark_failed(proxy.get('http', ''))
                else:
                    logger.warning(f"Unexpected status code {response.status_code} for {url}")
                    
            except requests.exceptions.ProxyError as e:
                logger.error(f"Proxy error on attempt {attempt + 1}: {e}")
                if proxy:
                    self.proxy_rotator.mark_failed(proxy.get('http', ''))
            except requests.exceptions.RequestException as e:
                logger.error(f"Request error on attempt {attempt + 1}: {e}")
                if attempt < retries - 1:
                    time.sleep(random.uniform(2, 5))
        
        return None
    
    def scrape_job_listings(self, keywords: str = "software engineer", location: str = "", limit: int = 25,progress_callback=None ) -> List[Dict]:
        """
        Scrape LinkedIn job listings
        
        Args:
            keywords: Job search keywords
            location: Location filter
            limit: Maximum number of jobs to scrape
            
        Returns:
            List of job dictionaries
        """
        jobs = []
        
        params = {
            'keywords': keywords,
            'location': location,
            'start': 0,
        }
        logger.info('NOT using selenium scraper to scrape job listings')
        logger.info("Scraped job...")
        sys.stdout.flush()
        sys.stderr.flush()
        # LinkedIn uses pagination with 'start' parameter
        page = 0
        max_pages = (limit // 25) + 1
        
        while len(jobs) < limit and page < max_pages:
            params['start'] = page * 25
            
            logger.info(f"Scraping page {page + 1} for keywords!!!: {keywords}")
            
            response = self.make_request(self.jobs_url, params=params)
            
            if not response:
                logger.error(f"Failed to fetch page {page + 1}")
                break
            
            # Parse the HTML
            soup = BeautifulSoup(response.text, 'lxml')
            
            # LinkedIn job listings are in specific containers
            # Note: LinkedIn's HTML structure may change, this is a general approach
            job_cards = soup.find_all('div', class_='base-search-card')
            
            if not job_cards:
                # Try alternative selectors
                job_cards = soup.find_all('li', class_='jobs-search-results__list-item')
            
            if not job_cards:
                logger.warning("No job cards found. LinkedIn may have changed their structure or requires authentication.")
                break
            
            for card in job_cards[:limit - len(jobs)]:
                try:
                    job_data = self._extract_job_data(card)
                    if job_data:
                        jobs.append(job_data)
                        if progress_callback:
                            logger.info(f"Updating progress: {len(jobs)}/{limit}")
                            progress_callback(
                                len(jobs),   # current count
                                limit,       # total expected
                                job_data     # optional job meta
                            )
                    logger.info(f"Scraped job: {job_data.get('job_title')} at {job_data.get('company_name')}")

                except Exception as e:
                    logger.error(f"Error extracting job data: {e}")
                    continue
            
            page += 1
            
            # Be respectful with delays
            time.sleep(random.uniform(settings.LINKEDIN_SCRAPE_DELAY, settings.LINKEDIN_SCRAPE_DELAY * 2))
        
        return jobs[:limit]
    
    def _extract_job_data(self, card) -> Optional[Dict]:
        """Extract job data from a job card element"""
        try:
            # Extract job title
            title_elem = card.find('h3', class_='base-search-card__title') or card.find('a', class_='base-card__full-link')
            if not title_elem:
                title_elem = card.find('h3') or card.find('a')
            
            job_title = title_elem.get_text(strip=True) if title_elem else "N/A"
            
            # Extract company name
            company_elem = card.find('h4', class_='base-search-card__subtitle') or card.find('a', class_='hidden-nested-link')
            if not company_elem:
                company_elem = card.find('h4') or card.find('span', class_='job-search-card__subtitle')
            
            company_name = company_elem.get_text(strip=True) if company_elem else "N/A"
            
            # Extract job URL
            link_elem = card.find('a', class_='base-card__full-link') or card.find('a', href=True)
            if not link_elem:
                link_elem = card.find('a')
            
            job_url = ""
            if link_elem and link_elem.get('href'):
                href = link_elem['href']
                if href.startswith('/'):
                    job_url = urljoin(self.base_url, href)
                else:
                    job_url = href
            
            # Extract job description (may need to visit the job page)
            job_description = ""
            if job_url:
                job_description = self._scrape_job_description(job_url)
            
            return {
                'job_title': job_title,
                'company_name': company_name,
                'url': job_url,
                'job_description': job_description,
            }
        except Exception as e:
            logger.error(f"Error in _extract_job_data: {e}")
            return None
    
    def _scrape_job_description(self, job_url: str) -> str:
        """Scrape the full job description from a job detail page"""
        try:
            response = self.make_request(job_url)
            if not response:
                return ""
            
            soup = BeautifulSoup(response.text, 'lxml')
            
            # Find job description section
            desc_elem = soup.find('div', class_='show-more-less-html__markup') or \
                        soup.find('div', class_='description__text') or \
                        soup.find('section', class_='description')
            
            if desc_elem:
                return desc_elem.get_text(strip=True)
            
            return ""
        except Exception as e:
            logger.error(f"Error scraping job description from {job_url}: {e}")
            return ""
    
    def close(self):
        """Close the session"""
        self.session.close()

