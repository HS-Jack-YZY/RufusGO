"""Amazon login detection and manual login flow.

Uses the persistent browser context to detect whether the user is
already logged in. If not, opens the login page and polls until the
user completes login manually in the browser window.
"""

import asyncio
import logging
import time

from playwright.async_api import Page

from rufusgo.utils.config_loader import AppConfig

logger = logging.getLogger(__name__)


class LoginError(Exception):
    """Raised when login verification fails."""


class LoginManager:
    """Manages Amazon login state detection and manual login flow."""

    def __init__(self, config: AppConfig) -> None:
        self._config = config

    async def is_logged_in(self, page: Page) -> bool:
        """Check if the current session is logged in to Amazon.

        Navigates to amazon.com and inspects the account navigation
        element to determine login status.
        """
        try:
            await page.goto(
                self._config.amazon.base_url,
                timeout=self._config.delays.page_load_timeout_ms,
            )
            await page.wait_for_load_state("domcontentloaded")

            nav_element = page.locator(self._config.amazon.login_check_selector)
            nav_text = await nav_element.inner_text(timeout=5000)

            is_signed_in = (
                self._config.amazon.login_prompt_text.lower() not in nav_text.lower()
            )
            logger.info(
                "Login check: %s (nav text: %r)",
                "logged in" if is_signed_in else "not logged in",
                nav_text.strip(),
            )
            return is_signed_in
        except Exception as e:
            logger.warning("Login check failed: %s. Assuming not logged in.", e)
            return False

    async def check_login_on_current_page(self, page: Page) -> bool:
        """Check login status without navigating away from the current page.

        Inspects the current URL and nav element to determine if the user
        has completed login. Returns True only when the page is on
        amazon.com (not on a /ap/ sign-in page) and the nav bar shows
        a logged-in state.
        """
        try:
            current_url = page.url
            # Still on sign-in / auth pages — not done yet
            if "/ap/" in current_url:
                return False

            # Must be on an amazon.com page
            if "amazon.com" not in current_url:
                return False

            nav_element = page.locator(self._config.amazon.login_check_selector)
            nav_text = await nav_element.inner_text(timeout=3000)
            return self._config.amazon.login_prompt_text.lower() not in nav_text.lower()
        except Exception:
            # Page might be in transition (navigating, loading)
            return False

    async def _wait_for_login(self, page: Page) -> bool:
        """Poll the page until login is detected or timeout expires.

        Does NOT navigate or call page.goto() — only inspects the
        current page state so the user's login flow is never interrupted.
        """
        timeout_s = self._config.delays.login_timeout_s
        poll_interval_s = self._config.delays.login_poll_interval_s
        deadline = time.monotonic() + timeout_s

        remaining = int(timeout_s)
        while time.monotonic() < deadline:
            if await self.check_login_on_current_page(page):
                return True

            # Print countdown every 30 seconds
            new_remaining = int(deadline - time.monotonic())
            if remaining - new_remaining >= 30:
                remaining = new_remaining
                logger.info("Waiting for login... %ds remaining", remaining)

            await asyncio.sleep(poll_interval_s)

        return False

    async def prompt_manual_login(self, page: Page) -> None:
        """Open the Amazon sign-in page and wait for the user to log in.

        Polls the page state every few seconds to automatically detect
        when login is complete. No terminal interaction required.

        Raises:
            LoginError: If login is not completed within the timeout.
        """
        sign_in_url = f"{self._config.amazon.base_url}/ap/signin"
        logger.info("Navigating to sign-in page: %s", sign_in_url)
        await page.goto(sign_in_url, timeout=self._config.delays.page_load_timeout_ms)

        timeout_min = int(self._config.delays.login_timeout_s // 60)
        print("\n" + "=" * 60)
        print("[RufusGO] Please log in to Amazon in the browser window.")
        print(f"[RufusGO] You have {timeout_min} minutes to complete login.")
        print("[RufusGO] Login will be detected automatically.")
        print("=" * 60)

        if not await self._wait_for_login(page):
            raise LoginError(
                f"Login not detected within {timeout_min} minutes. "
                "Please restart and try again."
            )

        logger.info("Login confirmed. Session saved to browser profile.")
        print("[RufusGO] Login detected! Session saved for future runs.")
