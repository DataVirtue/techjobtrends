from django.db import models

class SkillAlias(models.Model):
    skill = models.ForeignKey(
        'Skill',
        on_delete=models.CASCADE,
        related_name="aliases"
    )
    alias = models.CharField(max_length=100)
    normalized_alias = models.CharField(
        max_length=100,
        unique=True,
        db_index=True
    )

    def __str__(self):
        return f"{self.alias} → {self.skill.name}"