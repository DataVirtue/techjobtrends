from django.db import models


class JobTrend(models.Model):
    title = models.CharField(max_length=255)
    count = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.title} ({self.count})"
