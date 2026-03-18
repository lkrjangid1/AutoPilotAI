import logging
from .base import AutopilotTool
from autopilotai.schemas import AnswerRequest

logger = logging.getLogger(__name__)


class GenerateAnswerTool(AutopilotTool):
    name: str = "generate_answer"
    description: str = "Generate a professional answer for a job application question"
    answer_engine: object = None

    async def _async_run(
        self,
        question: str,
        job_description: str = "",
        profile_summary: str = "",
        job_title: str = "",
        company: str = "",
    ) -> str:
        engine = self.answer_engine
        request = AnswerRequest(
            question=question,
            job_description=job_description,
            profile_summary=profile_summary,
            job_title=job_title,
            company=company,
        )
        result = await engine.generate_answer(request)
        return result.answer


class ScoreJobTool(AutopilotTool):
    name: str = "score_job"
    description: str = "Score a job listing against the user profile (0-100)"
    job_scorer: object = None

    async def _async_run(
        self,
        job_id: str,
        job_title: str,
        company: str,
        description: str = "",
        location: str = "",
        is_remote: bool = False,
    ) -> str:
        import json
        from autopilotai.schemas import Job

        job = Job(
            id=job_id,
            title=job_title,
            company=company,
            description=description,
            location=location,
            is_remote=is_remote,
            url=f"https://placeholder/{job_id}",
            platform="unknown",
        )

        profile = await self._get_profile()
        if not profile:
            return json.dumps({"score": 50, "reasoning": "No profile loaded"})

        score = await self.job_scorer.score(job, profile)
        return json.dumps({"score": score.score, "reasoning": score.reasoning, "breakdown": score.breakdown})

    async def _get_profile(self):
        try:
            from autopilotai.services import ServiceRegistry
            return ServiceRegistry.instance().profile_repo.get_profile()
        except Exception:
            return None


class GenerateResumeTool(AutopilotTool):
    name: str = "generate_resume"
    description: str = "Generate a tailored resume PDF for a specific job"
    resume_generator: object = None

    async def _async_run(
        self,
        job_id: str,
        job_title: str,
        company: str,
        description: str = "",
    ) -> str:
        from autopilotai.schemas import Job
        from autopilotai.services import ServiceRegistry

        job = Job(
            id=job_id,
            title=job_title,
            company=company,
            description=description,
            url=f"https://placeholder/{job_id}",
            platform="unknown",
        )

        try:
            registry = ServiceRegistry.instance()
            profile = await registry.profile_repo.get_profile()
            if not profile:
                return "ERROR: No profile loaded"
            path = await self.resume_generator.generate(profile, job)
            return f"Resume generated: {path}"
        except Exception as e:
            return f"ERROR: {e}"


class ImproveAnswerTool(AutopilotTool):
    name: str = "improve_answer"
    description: str = "Improve a previous answer using feedback"
    llm: object = None

    async def _async_run(
        self,
        question: str,
        previous_answer: str,
        feedback: str = "",
        job_context: str = "",
    ) -> str:
        prompt = f"""
Improve this job application answer:

Question: {question}
Previous Answer: {previous_answer}
Feedback: {feedback or 'Make it more professional and compelling'}
Job Context: {job_context}

Write an improved answer:
"""
        return await self.llm.generate(prompt, temperature=0.7)
