from django.db import models


class JobTrend(models.Model):
    title = models.CharField(max_length=255)
    count = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.title} ({self.count})"


class Job(models.Model):
    job_title = models.CharField(max_length=500)
    job_description = models.TextField()
    company_name = models.CharField(max_length=255)
    url = models.URLField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['company_name']),
        ]

    def __str__(self):
        return f"{self.job_title} at {self.company_name}"