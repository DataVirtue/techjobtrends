"""
Django management command to trigger LinkedIn job scraping
"""
from django.core.management.base import BaseCommand
from tech_job_trends.tasks import scrape_linkedin_jobs


class Command(BaseCommand):
    help = 'Trigger LinkedIn job scraping task'

    def add_arguments(self, parser):
        parser.add_argument(
            '--keywords',
            type=str,
            default='software engineer',
            help='Job search keywords (default: "software engineer")',
        )
        parser.add_argument(
            '--location',
            type=str,
            default='',
            help='Location filter (default: empty)',
        )
        parser.add_argument(
            '--limit',
            type=int,
            default=25,
            help='Maximum number of jobs to scrape (default: 25)',
        )
        parser.add_argument(
            '--use-selenium',
            action='store_true',
            help='Use Selenium scraper instead of requests-based scraper',
        )
        parser.add_argument(
            '--async',
            action='store_true',
            help='Run task asynchronously (default: synchronous)',
        )

    def handle(self, *args, **options):
        keywords = options['keywords']
        location = options['location']
        limit = options['limit']
        use_selenium = options['use_selenium']
        async_mode = options['async']

        self.stdout.write(
            self.style.SUCCESS(
                f'Starting LinkedIn scraping: keywords="{keywords}", location="{location}", limit={limit}'
            )
        )

        if async_mode:
            # Run asynchronously
            task = scrape_linkedin_jobs.delay(keywords, location, limit, use_selenium)
            self.stdout.write(
                self.style.SUCCESS(f'Task queued with ID: {task.id}')
            )
            self.stdout.write('Use celery result backend or task ID to check status.')
        else:
            # Run synchronously
            try:
                result = scrape_linkedin_jobs(keywords, location, limit, use_selenium)
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Scraping completed: {result["saved"]} saved, '
                        f'{result["skipped"]} skipped, {result["errors"]} errors'
                    )
                )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'Error during scraping: {e}')
                )

