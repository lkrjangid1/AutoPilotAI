import pytest
import time
from autopilotai.browser.humanizer import Humanizer
from autopilotai.config.constants import StealthMode, DELAY_RANGES


@pytest.mark.asyncio
async def test_delay_within_range_balanced():
    humanizer = Humanizer(StealthMode.BALANCED)
    min_s, max_s = DELAY_RANGES[StealthMode.BALANCED]
    start = time.time()
    await humanizer.delay(min_s, max_s)
    elapsed = time.time() - start
    assert elapsed >= min_s * 0.9  # Allow 10% tolerance
    assert elapsed <= max_s + 0.5


@pytest.mark.asyncio
async def test_delay_within_range_fast():
    humanizer = Humanizer(StealthMode.FAST)
    min_s, max_s = DELAY_RANGES[StealthMode.FAST]
    start = time.time()
    await humanizer.delay(min_s, max_s)
    elapsed = time.time() - start
    assert elapsed <= max_s + 0.5


def test_humanizer_stealth_modes_have_different_ranges():
    fast_range = DELAY_RANGES[StealthMode.FAST]
    safe_range = DELAY_RANGES[StealthMode.SAFE]
    assert fast_range[1] < safe_range[0]  # Fast max < Safe min
