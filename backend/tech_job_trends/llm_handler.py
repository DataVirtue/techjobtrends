import json
import re
from time import sleep
from groq import Groq
import pdfplumber
import os
from tech_job_trends_project.settings  import GROQ_API_KEY
from tech_job_trends.models import Job,JobSkill
from .utils import process_extracted_skills


class LlmHandler:
    MODEL = "llama-3.1-8b-instant"

    def __init__(self, client=None):
        """
        client: optional Groq client (useful for testing/mocking)
        """
        self.client = client or Groq(api_key=GROQ_API_KEY)

    # -------------------------
    # Public API
    # -------------------------

    def extract_skills(self, text: str) -> list[dict]:
        """
        Main entry point.
        Returns a list of skill dicts:
        [
          {
            "name": str,
            "skill_type": str,
            "aliases": list[str]
          }
        ]
        """
        prompt = self._build_skill_prompt(text)
        response = self._call_llm(prompt)
        return self._parse_response(response)

    # -------------------------
    # LLM interaction
    # -------------------------

    def _call_llm(self, prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
        )
        return response.choices[0].message.content

    # -------------------------
    # Prompt
    # -------------------------

    def _build_skill_prompt(self, text: str) -> str:
        return f"""
You are an information extraction system.

Extract skills from the text below.

Return ONLY valid JSON.
Do NOT include explanations or extra text.

JSON schema:
[
  {{
    "name": "string",
    "skill_type": "Programming Language | Framework | Database | Tool | Concept | Practice | Testing | Other",
    "aliases": ["string"]
  }}
]

Rules:
- Use canonical names (e.g. "Postgres" → "PostgreSQL")
- Put abbreviations in "aliases"
- Do not invent skills not present in the text
- Use title case for "name"
- Use empty array [] if no aliases

Text:
<<<
{text}
>>>
""".strip()

    # -------------------------
    # Parsing & validation
    # -------------------------

    def _parse_response(self, content: str) -> list[dict]:
        data = self._safe_json_load(content)
        self._validate_schema(data)
        return data

    def _safe_json_load(self, content: str):
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            # fallback if model wraps JSON
            match = re.search(r"\[.*\]", content, re.S)
            if not match:
                raise ValueError("No JSON array found in LLM output")
            return json.loads(match.group())

    def _validate_schema(self, data):
        if not isinstance(data, list):
            raise ValueError("Expected a list of skills")

        for item in data:
            if not isinstance(item, dict):
                raise ValueError("Each skill must be an object")

            if "name" not in item or not isinstance(item["name"], str):
                raise ValueError("Skill missing 'name'")

            if "skill_type" not in item or not isinstance(item["skill_type"], str):
                raise ValueError("Skill missing 'skill_type'")

            if "aliases" not in item or not isinstance(item["aliases"], list):
                raise ValueError("Skill missing 'aliases'")


    def process_scraped_jobs(self):
        jobs = Job.objects.filter(is_skill_extraction_complete=False)[:10]
        total_pending= len(jobs)
        processed=0
        for job in jobs:
            skils_data = self.extract_skills(job.job_description)
            process_extracted_skills(target_object=job,target_type='job',skills_data=skils_data)
            processed+=1
            print(f"Processed {processed}/{total_pending}")
            job.is_skill_extraction_complete=True
            job.save()
            sleep(2)
            
