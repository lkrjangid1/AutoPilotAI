from __future__ import annotations
import asyncio
import logging
from pathlib import Path
from typing import Optional
from playwright.async_api import async_playwright, Browser, BrowserContext, Page

logger = logging.getLogger(__name__)

BROWSER_ARGS = [
    "--disable-blink-features=AutomationControlled",
    "--no-sandbox",
    "--disable-infobars",
    "--disable-dev-shm-usage",
    "--disable-extensions",
]

STEALTH_SCRIPT = """
Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3] });
Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en'] });
window.chrome = { runtime: {} };
"""


class BrowserEngine:
    def __init__(self, headless: bool = False):
        self.headless = headless
        self._playwright = None
        self._browser: Optional[Browser] = None
        self._contexts: dict[str, BrowserContext] = {}
        self._pages: dict[str, Page] = {}

    async def start(self) -> None:
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=self.headless,
            args=BROWSER_ARGS,
        )
        logger.info(f"Browser started (headless={self.headless})")

    async def new_context(
        self,
        context_id: str,
        storage_state: dict | None = None,
        user_agent: str | None = None,
    ) -> BrowserContext:
        if not self._browser:
            raise RuntimeError("Browser not started. Call start() first.")

        viewport = {"width": 1280 + (hash(context_id) % 200), "height": 800 + (hash(context_id) % 100)}
        ua = user_agent or (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )

        kwargs = {
            "viewport": viewport,
            "user_agent": ua,
            "locale": "en-US",
            "timezone_id": "America/New_York",
            "permissions": ["geolocation"],
        }
        if storage_state:
            kwargs["storage_state"] = storage_state

        context = await self._browser.new_context(**kwargs)

        # Inject stealth script
        await context.add_init_script(STEALTH_SCRIPT)

        self._contexts[context_id] = context
        logger.debug(f"Context created: {context_id}")
        return context

    async def get_page(self, context_id: str) -> Page:
        if context_id in self._pages:
            return self._pages[context_id]
        context = self._contexts.get(context_id)
        if not context:
            context = await self.new_context(context_id)
        page = await context.new_page()
        self._pages[context_id] = page
        return page

    async def get_page_with_session(self, context_id: str, session_state: dict) -> Page:
        """Create a page using a pre-loaded session state (cookies/localStorage)."""
        if context_id in self._pages:
            return self._pages[context_id]
        context = await self.new_context(context_id, storage_state=session_state)
        page = await context.new_page()
        self._pages[context_id] = page
        return page

    async def close_context(self, context_id: str) -> None:
        if context_id in self._pages:
            try:
                await self._pages[context_id].close()
            except Exception:
                pass
            del self._pages[context_id]
        if context_id in self._contexts:
            try:
                await self._contexts[context_id].close()
            except Exception:
                pass
            del self._contexts[context_id]

    async def close(self) -> None:
        for ctx_id in list(self._contexts.keys()):
            await self.close_context(ctx_id)
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        logger.info("Browser stopped")

    @property
    def active_contexts(self) -> int:
        return len(self._contexts)
