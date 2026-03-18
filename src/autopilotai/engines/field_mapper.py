import logging
from pydantic import BaseModel
from autopilotai.config.constants import FIELD_RULES, FieldType
from autopilotai.llm.base import BaseLLM
from autopilotai.schemas import FormField, UserProfile, Job

logger = logging.getLogger(__name__)

MAPPING_SYSTEM_PROMPT = """You are a form field mapping assistant. Given a form field label and context,
determine what value to fill in based on the user's profile. Respond ONLY with JSON."""


class FieldMappingResult(BaseModel):
    field_type: str
    value: str
    confidence: float


class FieldMapper:
    def __init__(self, llm: BaseLLM):
        self.llm = llm
        self._cache: dict[str, tuple[str, float]] = {}

    async def map_field(
        self,
        field: FormField,
        profile: UserProfile,
        job: Job,
    ) -> tuple[str, float]:
        cache_key = f"{field.label.lower()}:{job.platform}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        # Step 1: Rule-based mapping
        result = self._rule_based_map(field, profile)
        if result[1] >= 0.9:
            self._cache[cache_key] = result
            return result

        # Step 2: AI mapping for unknown fields
        result = await self._ai_map(field, profile, job)
        self._cache[cache_key] = result
        return result

    def _rule_based_map(self, field: FormField, profile: UserProfile) -> tuple[str, float]:
        normalized = field.label.lower().strip()

        # Check rules dict
        for pattern, field_type in FIELD_RULES.items():
            if pattern in normalized:
                value = self._get_profile_value(field_type, profile)
                if value:
                    return value, 0.95
                break

        # Direct type checks
        if field.html_type == "file":
            return profile.resume_path or "", 0.9

        return "", 0.0

    def _get_profile_value(self, field_type: FieldType, profile: UserProfile) -> str:
        mapping = {
            FieldType.NAME: profile.name,
            FieldType.FIRST_NAME: profile.name.split()[0] if profile.name else "",
            FieldType.LAST_NAME: " ".join(profile.name.split()[1:]) if len(profile.name.split()) > 1 else "",
            FieldType.EMAIL: profile.email,
            FieldType.PHONE: profile.phone,
            FieldType.LOCATION: profile.location or "",
            FieldType.LINKEDIN: profile.linkedin_url or "",
            FieldType.GITHUB: profile.github_url or "",
            FieldType.URL: profile.portfolio_url or "",
            FieldType.YEARS_EXPERIENCE: str(round(profile.total_experience_years, 1)),
            FieldType.FILE: profile.resume_path or "",
        }
        return mapping.get(field_type, "")

    async def _ai_map(
        self,
        field: FormField,
        profile: UserProfile,
        job: Job,
    ) -> tuple[str, float]:
        prompt = f"""
[CONTEXT]
User Profile:
{profile.to_summary_text()}

Job: {job.title} at {job.company}
Job Description (excerpt): {(job.description or '')[:500]}

[FIELD]
Label: "{field.label}"
Type: {field.html_type}
Placeholder: "{field.placeholder}"
Required: {field.required}
Options: {field.options if field.options else 'N/A'}

[INSTRUCTION]
Determine the appropriate value for this form field.
- For salary fields, provide a reasonable expectation based on the role and experience
- For open-ended questions, provide a concise professional answer
- For cover letters, write a compelling 2-3 sentence response
- If unsure, provide best guess with lower confidence

[OUTPUT JSON]
{{"field_type": "...", "value": "...", "confidence": 0.85}}
"""
        try:
            result = await self.llm.generate_structured(
                prompt, FieldMappingResult, MAPPING_SYSTEM_PROMPT
            )
            return result.value, result.confidence
        except Exception as e:
            logger.error(f"AI field mapping failed for '{field.label}': {e}")
            return "", 0.0
