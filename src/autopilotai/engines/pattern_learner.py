from __future__ import annotations
import logging
from datetime import datetime
from autopilotai.llm.base import BaseLLM
from autopilotai.db.repositories.pattern_repo import PatternRepository
from autopilotai.schemas import SelectorPattern

logger = logging.getLogger(__name__)


SELECTOR_DETECTION_PROMPT = """You are a web automation expert. Given HTML, find CSS selectors for specific elements.

HTML snippet:
{html}

Find CSS selectors for: {element_purpose}

Respond with JSON:
{{
    "selector": "best CSS selector",
    "fallbacks": ["fallback1", "fallback2"],
    "confidence": 0.9
}}

Rules:
- Prefer id selectors (#id) when available
- Use [attribute='value'] for unique attributes
- Avoid position-based selectors like :nth-child when possible
"""


class PatternLearner:
    def __init__(self, llm: BaseLLM, pattern_repo: PatternRepository):
        self.llm = llm
        self.pattern_repo = pattern_repo

    async def get_selector(
        self,
        domain: str,
        page_type: str,
        element_purpose: str,
        page=None,
    ) -> SelectorPattern | None:
        # Try cached pattern first
        pattern = await self.pattern_repo.get_pattern(domain, page_type, element_purpose)
        if pattern and pattern.reliability_score >= 0.6:
            return pattern

        # If page provided, try AI detection
        if page:
            return await self._detect_from_page(page, domain, page_type, element_purpose)
        return pattern

    async def _detect_from_page(
        self,
        page,
        domain: str,
        page_type: str,
        element_purpose: str,
    ) -> SelectorPattern | None:
        from autopilotai.browser.dom_utils import get_page_html
        html = await get_page_html(page)
        # Truncate HTML for LLM
        html_snippet = html[:3000] if len(html) > 3000 else html

        prompt = SELECTOR_DETECTION_PROMPT.format(
            html=html_snippet,
            element_purpose=element_purpose,
        )

        try:
            from pydantic import BaseModel

            class SelectorResult(BaseModel):
                selector: str
                fallbacks: list[str]
                confidence: float

            result = await self.llm.generate_structured(prompt, SelectorResult)

            # Validate selector works on page
            if await self._validate_selector(page, result.selector):
                pattern = SelectorPattern(
                    domain=domain,
                    page_type=page_type,
                    element_purpose=element_purpose,
                    selector=result.selector,
                    fallback_selectors=result.fallbacks,
                    last_verified=datetime.utcnow(),
                )
                await self.pattern_repo.save_pattern(pattern)
                logger.info(f"Learned new selector for {domain}/{element_purpose}: {result.selector}")
                return pattern
        except Exception as e:
            logger.error(f"Pattern learning failed: {e}")
        return None

    async def _validate_selector(self, page, selector: str) -> bool:
        try:
            element = await page.query_selector(selector)
            return element is not None
        except Exception:
            return False

    async def record_success(self, domain: str, page_type: str, element_purpose: str) -> None:
        await self.pattern_repo.increment_success(domain, page_type, element_purpose)

    async def record_failure(self, domain: str, page_type: str, element_purpose: str) -> None:
        await self.pattern_repo.increment_fail(domain, page_type, element_purpose)
