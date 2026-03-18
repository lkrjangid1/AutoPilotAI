from __future__ import annotations
import asyncio
import random
import logging
from autopilotai.config.constants import StealthMode, DELAY_RANGES, TYPING_SPEED

logger = logging.getLogger(__name__)


class Humanizer:
    def __init__(self, stealth_mode: StealthMode = StealthMode.BALANCED):
        self.stealth_mode = stealth_mode

    async def delay(self, min_s: float | None = None, max_s: float | None = None) -> None:
        if min_s is None or max_s is None:
            min_s, max_s = DELAY_RANGES[self.stealth_mode]
        duration = random.uniform(min_s, max_s)
        await asyncio.sleep(duration)

    async def short_delay(self) -> None:
        min_s, max_s = DELAY_RANGES[self.stealth_mode]
        await asyncio.sleep(random.uniform(min_s * 0.3, min_s))

    async def long_delay(self) -> None:
        min_s, max_s = DELAY_RANGES[self.stealth_mode]
        await asyncio.sleep(random.uniform(max_s, max_s * 1.5))

    async def human_type(self, page, selector: str, text: str) -> None:
        min_ms, max_ms = TYPING_SPEED[self.stealth_mode]
        await self.short_delay()
        await page.click(selector)
        await self.short_delay()

        # Occasionally simulate typo correction
        if len(text) > 10 and random.random() < 0.1:
            await self._type_with_typo(page, selector, text, min_ms, max_ms)
        else:
            await page.type(selector, text, delay=random.randint(min_ms, max_ms))

        # Micro-pause after finishing
        await asyncio.sleep(random.uniform(0.1, 0.4))

    async def _type_with_typo(self, page, selector: str, text: str, min_ms: int, max_ms: int) -> None:
        typo_pos = random.randint(3, min(len(text) - 2, 10))
        await page.type(selector, text[:typo_pos], delay=random.randint(min_ms, max_ms))
        # Type a wrong char
        wrong_char = chr(ord(text[typo_pos]) + random.choice([-1, 1]))
        await page.type(selector, wrong_char, delay=random.randint(min_ms, max_ms))
        await asyncio.sleep(random.uniform(0.3, 0.8))
        await page.press(selector, "Backspace")
        # Continue correctly
        await page.type(selector, text[typo_pos:], delay=random.randint(min_ms, max_ms))

    async def human_click(self, page, selector: str) -> None:
        await self.short_delay()
        element = await page.query_selector(selector)
        if element:
            bbox = await element.bounding_box()
            if bbox:
                # Move mouse naturally to element
                target_x = bbox["x"] + bbox["width"] / 2 + random.uniform(-5, 5)
                target_y = bbox["y"] + bbox["height"] / 2 + random.uniform(-3, 3)
                await self._move_mouse_naturally(page, target_x, target_y)
                await asyncio.sleep(random.uniform(0.1, 0.3))
        await page.click(selector)
        await self.short_delay()

    async def _move_mouse_naturally(self, page, target_x: float, target_y: float) -> None:
        steps = random.randint(5, 15)
        try:
            await page.mouse.move(target_x, target_y, steps=steps)
        except Exception:
            pass

    async def random_scroll(self, page) -> None:
        scroll_amount = random.randint(200, 800)
        direction = random.choice([1, -1])
        try:
            await page.mouse.wheel(0, scroll_amount * direction)
            await asyncio.sleep(random.uniform(0.2, 0.8))
            # Occasionally scroll back a bit
            if random.random() < 0.3:
                await page.mouse.wheel(0, -random.randint(50, 150))
        except Exception:
            pass

    async def pre_submit_pause(self) -> None:
        min_s, max_s = DELAY_RANGES[self.stealth_mode]
        await asyncio.sleep(random.uniform(max_s, max_s * 2))
