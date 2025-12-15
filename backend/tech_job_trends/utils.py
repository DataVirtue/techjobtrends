from django.db import transaction
from tech_job_trends.models import Skill,ResumeSkill,SkillAlias, JobSkill


def normalize_skill(text: str) -> str:
    return (
        text.lower()
        .strip()
        .replace("&", "and")
        .replace(".", "")
    )


@transaction.atomic
def process_extracted_skills(
    *,
    target_object,
    target_type,   # "resume" or "job"
    skills_data,
    source="llm"
):
    """
    target_object: Resume instance OR Job instance
    target_type: "resume" | "job"
    """

    for item in skills_data:
        name = item["name"]
        skill_type = item["skill_type"]
        aliases = item.get("aliases", [])
        confidence = item.get("confidence", 1.0)

        normalized_name = normalize_skill(name)

        # ----------------------------
        # 1. Skill (global)
        # ----------------------------
        skill, _ = Skill.objects.get_or_create(
            normalized_name=normalized_name,
            defaults={
                "name": name,
                "skill_type": skill_type,
            }
        )

        # ----------------------------
        # 2. Attach to target
        # ----------------------------
        if target_type == "resume":
            ResumeSkill.objects.get_or_create(
                resume=target_object,
                skill=skill,
                defaults={
                    "source": source,
                    "confidence": confidence,
                }
            )

        elif target_type == "job":
            JobSkill.objects.get_or_create(
                job=target_object,
                skill=skill,
                defaults={
                    "importance": item.get("importance", "required"),
                }
            )

        else:
            raise ValueError(f"Unknown target_type: {target_type}")

        # ----------------------------
        # 3. Aliases (global)
        # ----------------------------
        for alias in aliases:
            SkillAlias.objects.get_or_create(
                normalized_alias=normalize_skill(alias),
                defaults={
                    "skill": skill,
                    "alias": alias
                }
            )

