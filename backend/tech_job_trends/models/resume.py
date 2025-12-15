
from django.db import models

class Resume(models.Model):
    user = models.ForeignKey('User', on_delete=models.CASCADE)
    content = models.TextField()
    file = models.FileField(upload_to='resumes/')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
