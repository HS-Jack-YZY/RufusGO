"""Browser context manager using Playwright persistent context.

Persistent context stores cookies, localStorage, and IndexedDB
in a user_data_dir, enabling session reuse across runs without
explicit cookie import/export.
"""

import logging
from pathlib import Path
from types import TracebackType
from typing import Self

from playwright.async_api import BrowserContext, Page, async_playwright

from rufusgo.browser.stealth import build_launch_args
from rufusgo.utils.config_loader import AppConfig

logger = logging.getLogger(__name__)


class BrowserManager:
    """Manages a persistent Playwright browser context."""

    def __init__(self, config: AppConfig, project_root: Path) -> None:
        self._config = config
        self._project_root = project_root
        self._playwright = None
        self._context: BrowserContext | None = None

    async def launch(self) -> BrowserContext:
        """Launch a persistent browser context with anti-detection settings."""
        self._playwright = await async_playwright().start()

        launch_args = build_launch_args(self._config.browser)
        # Resolve user_data_dir relative to project root
        launch_args["user_data_dir"] = str(
            self._project_root / launch_args["user_data_dir"]
        )

        logger.info(
            "Launching browser (headless=%s, channel=%s)",
            self._config.browser.headless,
            self._config.browser.channel,
        )

        self._context = await self._playwright.chromium.launch_persistent_context(
            **launch_args
        )
        return self._context

    async def new_page(self) -> Page:
        """Create a new page in the current context."""
        if self._context is None:
            raise RuntimeError("Browser context not launched. Call launch() first.")
        return await self._context.new_page()

    async def close(self) -> None:
        """Close the browser context and Playwright instance."""
        if self._context:
            await self._context.close()
            self._context = None
        if self._playwright:
            await self._playwright.stop()
            self._playwright = None
        logger.info("Browser closed.")

    async def __aenter__(self) -> Self:
        await self.launch()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.close()
