"""
Django management command to trigger LinkedIn job scraping
"""
from django.core.management.base import BaseCommand
from ...llm_handler import LlmHandler


class Command(BaseCommand):
    help = 'Trigger Job Skill Extraction'


    def handle(self, *args, **options):
    
            try:
                llm_handler = LlmHandler()
                llm_handler.process_scraped_jobs()

            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'Error during processing jobs: {e}')
                )

