from __future__ import annotations
import json
import logging
from .base import AutopilotTool

logger = logging.getLogger(__name__)


class SavePatternTool(AutopilotTool):
    name: str = "save_pattern"
    description: str = "Save a UI selector pattern for a job platform"
    pattern_repo: object = None

    async def _async_run(
        self,
        domain: str,
        page_type: str,
        element_purpose: str,
        selector: str,
        fallbacks: list[str] | None = None,
    ) -> str:
        from autopilotai.schemas import SelectorPattern
        pattern = SelectorPattern(
            domain=domain,
            page_type=page_type,
            element_purpose=element_purpose,
            selector=selector,
            fallback_selectors=fallbacks or [],
        )
        await self.pattern_repo.save_pattern(pattern)
        return f"Pattern saved: {domain}/{page_type}/{element_purpose} -> {selector}"


class GetPatternTool(AutopilotTool):
    name: str = "get_pattern"
    description: str = "Retrieve a UI selector pattern for a job platform"
    pattern_repo: object = None

    async def _async_run(self, domain: str, page_type: str, element_purpose: str) -> str:
        pattern = await self.pattern_repo.get_pattern(domain, page_type, element_purpose)
        if pattern:
            return json.dumps({
                "selector": pattern.selector,
                "fallbacks": pattern.fallback_selectors,
                "reliability": pattern.reliability_score,
            })
        return json.dumps({"selector": None})


class SaveAnswerTool(AutopilotTool):
    name: str = "save_answer"
    description: str = "Save a question-answer pair to the cache"
    answer_repo: object = None

    async def _async_run(self, question: str, answer: str) -> str:
        import hashlib
        from autopilotai.schemas import CachedAnswer
        q_hash = hashlib.sha256(question.lower().strip().encode()).hexdigest()[:16]
        cached = CachedAnswer(
            question_hash=q_hash,
            normalized_question=question.lower().strip(),
            answer=answer,
        )
        await self.answer_repo.save_answer(cached)
        return f"Answer cached for: {question[:50]}"


class GetAnswerTool(AutopilotTool):
    name: str = "get_answer"
    description: str = "Retrieve a cached answer for a question"
    answer_repo: object = None

    async def _async_run(self, question: str) -> str:
        import hashlib
        q_hash = hashlib.sha256(question.lower().strip().encode()).hexdigest()[:16]
        cached = await self.answer_repo.find_by_hash(q_hash)
        if cached:
            return json.dumps({"answer": cached.answer, "score": cached.success_score})
        return json.dumps({"answer": None})


class SaveJobHistoryTool(AutopilotTool):
    name: str = "save_job_history"
    description: str = "Save job application history"
    job_repo: object = None
    app_repo: object = None

    async def _async_run(
        self,
        job_id: str,
        status: str = "completed",
        notes: str = "",
    ) -> str:
        from autopilotai.schemas import ApplicationState
        from autopilotai.config.constants import ApplicationStatus
        state = ApplicationState(
            job_id=job_id,
            platform="unknown",
            status=ApplicationStatus(status),
            notes=notes,
        )
        app_id = await self.app_repo.create_application(state)
        return f"Saved application history (id: {app_id})"


class CheckDuplicateTool(AutopilotTool):
    name: str = "check_duplicate"
    description: str = "Check if a job has already been applied to"
    job_repo: object = None

    async def _async_run(self, url: str = "", title: str = "", company: str = "") -> str:
        if url:
            is_dup = await self.job_repo.check_duplicate(url)
        elif title and company:
            is_dup = await self.job_repo.check_duplicate_by_hash(title, company)
        else:
            return json.dumps({"is_duplicate": False})
        return json.dumps({"is_duplicate": is_dup})
