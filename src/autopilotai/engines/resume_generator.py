import logging
import uuid
from pathlib import Path
from autopilotai.llm.base import BaseLLM
from autopilotai.schemas import UserProfile, Job, ResumeData, ResumeVariant

logger = logging.getLogger(__name__)


class ResumeGenerator:
    def __init__(self, llm: BaseLLM, resumes_dir: Path):
        self.llm = llm
        self.resumes_dir = resumes_dir
        self.resumes_dir.mkdir(parents=True, exist_ok=True)
        self._cache: dict[str, str] = {}  # job_id -> file_path

    async def generate(self, profile: UserProfile, job: Job) -> str:
        cache_key = f"{job.id}:{profile.email}"
        if cache_key in self._cache and Path(self._cache[cache_key]).exists():
            return self._cache[cache_key]

        # Customize resume content via LLM
        resume_data = await self._customize_resume(profile, job)

        # Generate PDF
        output_path = self.resumes_dir / f"resume_{job.id[:8]}_{profile.name.replace(' ', '_')}.pdf"
        self._generate_pdf(resume_data, output_path)

        self._cache[cache_key] = str(output_path)
        logger.info(f"Generated resume: {output_path}")
        return str(output_path)

    async def _customize_resume(self, profile: UserProfile, job: Job) -> ResumeData:
        prompt = f"""
Given this job posting, suggest how to customize the resume:

Job: {job.title} at {job.company}
Description: {(job.description or '')[:600]}

Current Skills: {', '.join(s.name for s in profile.skills[:15])}
Current Summary: {profile.summary or 'None'}

Respond with JSON:
{{
    "custom_summary": "2-3 sentence summary tailored to this job",
    "highlighted_skills": ["skill1", "skill2", "..."],
    "keywords_injected": ["keyword1", "keyword2"]
}}
"""
        try:
            from pydantic import BaseModel

            class ResumeCustomization(BaseModel):
                custom_summary: str
                highlighted_skills: list[str]
                keywords_injected: list[str]

            result = await self.llm.generate_structured(prompt, ResumeCustomization)
            return ResumeData(
                profile=profile,
                highlighted_skills=result.highlighted_skills,
                custom_summary=result.custom_summary,
                keywords_injected=result.keywords_injected,
                job_id=job.id,
                company=job.company,
            )
        except Exception as e:
            logger.warning(f"Resume customization failed: {e}")
            return ResumeData(profile=profile, job_id=job.id, company=job.company)

    def _generate_pdf(self, resume_data: ResumeData, output_path: Path) -> None:
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
            from reportlab.lib.colors import HexColor

            profile = resume_data.profile
            doc = SimpleDocTemplate(str(output_path), pagesize=letter,
                                    topMargin=0.5*inch, bottomMargin=0.5*inch,
                                    leftMargin=0.75*inch, rightMargin=0.75*inch)

            styles = getSampleStyleSheet()
            title_style = ParagraphStyle("Title", parent=styles["Title"], fontSize=18, spaceAfter=4)
            heading_style = ParagraphStyle("Heading", parent=styles["Heading2"], fontSize=12, spaceAfter=4)
            body_style = styles["Normal"]

            story = []
            # Header
            story.append(Paragraph(profile.name, title_style))
            contact_line = f"{profile.email} | {profile.phone}"
            if profile.location:
                contact_line += f" | {profile.location}"
            story.append(Paragraph(contact_line, body_style))
            story.append(Spacer(1, 0.1*inch))

            # Summary
            summary = resume_data.custom_summary or profile.summary
            if summary:
                story.append(Paragraph("SUMMARY", heading_style))
                story.append(Paragraph(summary, body_style))
                story.append(Spacer(1, 0.1*inch))

            # Skills
            skills = resume_data.highlighted_skills or profile.skill_names[:15]
            if skills:
                story.append(Paragraph("SKILLS", heading_style))
                story.append(Paragraph(", ".join(skills), body_style))
                story.append(Spacer(1, 0.1*inch))

            # Experience
            if profile.experiences:
                story.append(Paragraph("EXPERIENCE", heading_style))
                for exp in profile.experiences:
                    period = f"{exp.start_date} - {exp.end_date or 'Present'}"
                    story.append(Paragraph(f"<b>{exp.title}</b> at {exp.company} ({period})", body_style))
                    for bullet in exp.bullets[:4]:
                        story.append(Paragraph(f"• {bullet}", body_style))
                    story.append(Spacer(1, 0.05*inch))

            # Education
            if profile.education:
                story.append(Paragraph("EDUCATION", heading_style))
                for edu in profile.education:
                    year = f"({edu.graduation_year})" if edu.graduation_year else ""
                    story.append(Paragraph(f"{edu.degree} in {edu.field_of_study} — {edu.institution} {year}", body_style))

            doc.build(story)
        except Exception as e:
            logger.error(f"PDF generation failed: {e}")
            # Fallback: create empty placeholder
            output_path.write_text(f"Resume for {resume_data.profile.name}")
