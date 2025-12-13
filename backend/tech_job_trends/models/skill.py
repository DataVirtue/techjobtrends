from django.db import models

class Skill(models.Model):
    skill_type = models.CharField(max_length=100)
    name = models.CharField(max_length=200)
    normalized_name = models.CharField(max_length=100)

