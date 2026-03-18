import asyncio
import logging
import random
from pathlib import Path
from .base import AutopilotTool

logger = logging.getLogger(__name__)


class HumanDelayTool(AutopilotTool):
    name: str = "human_delay"
    description: str = "Add a human-like random delay"
    humanizer: object = None

    async def _async_run(self, min_seconds: float = 1.0, max_seconds: float = 3.0) -> str:
        duration = random.uniform(min_seconds, max_seconds)
        await asyncio.sleep(duration)
        return f"Delayed {duration:.1f}s"


class ScrollTool(AutopilotTool):
    name: str = "scroll_page"
    description: str = "Scroll the page randomly to simulate human browsing"
    browser_engine: object = None
    humanizer: object = None
    context_id: str = "default"

    async def _async_run(self, context_id: str = "default") -> str:
        page = await self.browser_engine.get_page(context_id)
        await self.humanizer.random_scroll(page)
        return "Page scrolled"


class ScreenshotTool(AutopilotTool):
    name: str = "take_screenshot"
    description: str = "Take a screenshot of the current page for debugging"
    browser_engine: object = None
    screenshots_dir: str = "./data/logs/screenshots"
    context_id: str = "default"

    async def _async_run(self, filename: str = "", context_id: str = "default") -> str:
        page = await self.browser_engine.get_page(context_id)
        from autopilotai.browser.dom_utils import take_screenshot
        from datetime import datetime
        if not filename:
            filename = f"screenshot_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.png"
        path = Path(self.screenshots_dir) / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        await take_screenshot(page, path)
        return f"Screenshot saved: {path}"


class RetryTool(AutopilotTool):
    name: str = "retry_application"
    description: str = "Retry a failed application"
    retry_engine: object = None

    async def _async_run(self, job_id: str) -> str:
        return f"Retry queued for job: {job_id}"
