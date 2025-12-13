from django.db import transaction
from .llm_handler import LlmHandler
from tech_job_trends.models import Skill,ResumeSkill,SkillAlias
import pdfplumber


def normalize_skill(text: str) -> str:
    return (
        text.lower()
        .strip()
        .replace("&", "and")
        .replace(".", "")
    )


@transaction.atomic
def process_extracted_skills(resume, skills_data):

    for item in skills_data:
        name = item["name"]
        skill_type = item["skill_type"]
        aliases = item.get("aliases", [])

        normalized_name = normalize_skill(name)

        skill, _ = Skill.objects.get_or_create(
            normalized_name=normalized_name,
            defaults={
                "name": name,
                "skill_type": skill_type,
            }
        )

        # Attach to resume
        ResumeSkill.objects.get_or_create(
            resume=resume,
            skill=skill,
            defaults={
                "source": "llm",
                "confidence": 1.0
            }
        )

        # Save aliases
        for alias in aliases:
            SkillAlias.objects.get_or_create(
                normalized_alias=normalize_skill(alias),
                defaults={
                    "skill": skill,
                    "alias": alias
                }
            )
