"""Human-like delay and typing helpers for browser automation."""

from __future__ import annotations

import asyncio
import random
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.async_api import Page


async def random_delay(min_s: float, max_s: float) -> None:
    """Sleep for a random duration between min_s and max_s seconds."""
    await asyncio.sleep(random.uniform(min_s, max_s))


async def human_type(
    page: Page,
    selector: str,
    text: str,
    min_ms: int = 80,
    max_ms: int = 200,
) -> None:
    """Type text character by character with random inter-keystroke delays.

    Simulates human typing speed to reduce bot-detection risk.
    """
    await page.click(selector)
    for char in text:
        await page.keyboard.type(char)
        await asyncio.sleep(random.randint(min_ms, max_ms) / 1000)
