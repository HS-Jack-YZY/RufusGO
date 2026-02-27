"""RUFUS AI chat interaction module.

Handles opening the RUFUS chat panel, typing questions, submitting them,
and waiting for the streaming response to complete. Uses text-stability
polling combined with loader visibility to detect when streaming is done.
"""

import asyncio
import logging
import time

from playwright.async_api import Page, TimeoutError as PlaywrightTimeout

from rufusgo.utils.config_loader import AppConfig
from rufusgo.utils.delays import human_type, random_delay

logger = logging.getLogger(__name__)

_RETRYABLE = (PlaywrightTimeout, TimeoutError)


class RufusError(Exception):
    """Raised when RUFUS interaction fails."""


class RufusInteractor:
    """Interacts with the Amazon RUFUS AI chat panel.

    Keeps the panel open across multiple questions so that all questions
    are asked within the same conversation.  The panel is only (re-)opened
    on the first question or after a failure/retry.
    """

    def __init__(self, config: AppConfig) -> None:
        self._config = config
        self._selectors = config.amazon
        self._delays = config.delays
        self._panel_open = False

    async def ask(self, page: Page, question: str) -> str:
        """Ask RUFUS a question and return the text response.

        On the first call the full flow runs: navigate → open panel →
        type → submit → wait.  Subsequent calls reuse the already-open
        panel.  If any attempt fails the panel state is reset and the
        next attempt starts from scratch.
        """
        max_attempts = self._config.retry.max_attempts
        backoff_base = self._config.retry.backoff_base_s

        for attempt in range(1, max_attempts + 1):
            try:
                if not self._panel_open:
                    await self._navigate_to_home(page)
                    await self._open_rufus_panel(page)
                    self._panel_open = True

                await self._type_question(page, question)
                await self._submit_question(page)
                return await self._wait_for_response(page)

            except (*_RETRYABLE, RufusError) as e:
                self._panel_open = False
                if attempt == max_attempts:
                    logger.error(
                        "All %d attempts failed for ask: %s",
                        max_attempts,
                        e,
                    )
                    raise
                wait = backoff_base ** attempt
                logger.warning(
                    "Attempt %d/%d failed for ask: %s. Retrying in %.1fs...",
                    attempt,
                    max_attempts,
                    e,
                    wait,
                )
                await asyncio.sleep(wait)

        raise RufusError("Unexpected: all retry attempts exhausted")

    async def _navigate_to_home(self, page: Page) -> None:
        """Navigate to Amazon homepage."""
        logger.debug("Navigating to Amazon homepage...")
        await page.goto(
            self._selectors.base_url,
            timeout=self._delays.page_load_timeout_ms,
        )
        await page.wait_for_load_state("domcontentloaded")
        await random_delay(1.0, 3.0)

    async def _open_rufus_panel(self, page: Page) -> None:
        """Click the RUFUS button to open the chat panel."""
        logger.debug("Opening RUFUS chat panel...")
        rufus_btn = page.locator(self._selectors.rufus_button_selector)
        await rufus_btn.wait_for(state="visible", timeout=10000)
        await rufus_btn.click()

        # Wait for the chat textarea to appear (panel is open)
        await page.locator(self._selectors.chat_input_selector).wait_for(
            state="visible", timeout=10000
        )
        await random_delay(0.5, 1.0)
        logger.debug("RUFUS chat panel opened.")

    async def _type_question(self, page: Page, question: str) -> None:
        """Type the question into the RUFUS chat textarea with human-like speed."""
        logger.debug("Typing question: %s", question[:80])
        await human_type(
            page,
            self._selectors.chat_input_selector,
            question,
            min_ms=self._delays.typing_min_ms,
            max_ms=self._delays.typing_max_ms,
        )
        await random_delay(
            self._delays.after_type_min_s,
            self._delays.after_type_max_s,
        )

    async def _submit_question(self, page: Page) -> None:
        """Submit the typed question.

        The submit button (#rufus-submit-button) starts hidden (aok-hidden)
        and appears after text is entered in the textarea. We wait for it
        to become visible, then click it.
        """
        send_btn = page.locator(self._selectors.send_button_selector)
        try:
            await send_btn.wait_for(state="visible", timeout=3000)
            await send_btn.click()
            logger.debug("Question submitted via send button.")
        except PlaywrightTimeout:
            # Fallback: press Enter in the textarea
            await page.keyboard.press("Enter")
            logger.debug("Question submitted via Enter key (send button not visible).")

    async def _is_loader_hidden(self, page: Page) -> bool:
        """Check if the RUFUS loader animation is hidden (response done)."""
        try:
            loader = page.locator(self._selectors.loader_selector)
            class_attr = await loader.get_attribute("class", timeout=1000)
            return class_attr is not None and "aok-hidden" in class_attr
        except Exception:
            return True

    async def _wait_for_response(self, page: Page) -> str:
        """Wait for the RUFUS streaming response to complete.

        Uses two signals:
        1. Loader visibility: #rufus-conversation-loader-container has
           'aok-hidden' class when not loading.
        2. Text stability: response text unchanged for N consecutive polls.

        Both conditions must be true before returning.
        """
        timeout_s = self._delays.streaming_timeout_s
        poll_interval = self._delays.streaming_poll_interval_ms / 1000
        stable_threshold = self._delays.streaming_stable_threshold

        previous_text = ""
        stable_count = 0
        start = time.monotonic()

        logger.debug("Waiting for RUFUS response (timeout=%ds)...", timeout_s)

        # Wait a moment for the loader to appear first
        await asyncio.sleep(1.0)

        while True:
            elapsed = time.monotonic() - start
            if elapsed > timeout_s:
                if previous_text:
                    logger.warning(
                        "Response timeout after %.1fs. Returning partial text.",
                        elapsed,
                    )
                    return previous_text
                raise TimeoutError(
                    f"RUFUS response did not arrive within {timeout_s}s"
                )

            # Extract text from the active turn's markdown paragraphs
            try:
                active_turn = page.locator(self._selectors.response_container_selector)
                text_elements = await active_turn.locator(
                    self._selectors.response_text_selector
                ).all()

                parts = []
                for el in text_elements:
                    text = await el.inner_text(timeout=2000)
                    if text.strip():
                        parts.append(text.strip())
                current_text = "\n".join(parts)
            except Exception:
                current_text = ""

            loader_done = await self._is_loader_hidden(page)

            if current_text and current_text == previous_text and loader_done:
                stable_count += 1
                if stable_count >= stable_threshold:
                    logger.debug(
                        "Response stabilized after %.1fs (%d chars).",
                        elapsed,
                        len(current_text),
                    )
                    return current_text
            else:
                stable_count = 0
                previous_text = current_text

            await asyncio.sleep(poll_interval)
