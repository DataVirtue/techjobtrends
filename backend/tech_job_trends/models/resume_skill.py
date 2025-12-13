from django.db import models

class ResumeSkill(models.Model):
    resume = models.ForeignKey(
        'Resume',
        on_delete=models.CASCADE,
        related_name="resume_skills"
    )
    skill = models.ForeignKey(
        'Skill',
        on_delete=models.CASCADE
    )

    source = models.CharField(
        max_length=20,
        choices=[
            ("llm", "LLM"),
            ("rule", "Rule"),
            ("manual", "Manual"),
        ],
        default="llm"
    )

    confidence = models.FloatField(default=1.0)

    class Meta:
        unique_together = ("resume", "skill")
