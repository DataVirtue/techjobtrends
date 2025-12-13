from django.db import models

class JobSkill(models.Model):
    job = models.ForeignKey(
        'Job',
        on_delete=models.CASCADE,
        related_name="job_skills"
    )
    skill = models.ForeignKey('Skill', on_delete=models.CASCADE)

    importance = models.CharField(
        max_length=20,
        choices=[
            ("must", "Must Have"),
            ("good", "Good to Have"),
        ],
        default="must"
    )

    class Meta:
        unique_together = ("job", "skill")
