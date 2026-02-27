"""Parse RUFUS text responses from the DOM.

RUFUS renders text in .rufus-markdown-paragraph elements within
the active conversation turn (.rufus-papyrus-active-turn).
"""

import logging

from playwright.async_api import Page

from rufusgo.utils.config_loader import AppConfig

logger = logging.getLogger(__name__)


class ResponseParser:
    """Extracts the text response from the RUFUS chat panel."""

    def __init__(self, config: AppConfig) -> None:
        self._container_selector = config.amazon.response_container_selector
        self._text_selector = config.amazon.response_text_selector

    async def extract_response_text(self, page: Page) -> str:
        """Extract the latest RUFUS text response from the DOM.

        Collects text from all .rufus-markdown-paragraph elements in
        the active turn and joins them with newlines.
        """
        try:
            active_turn = page.locator(self._container_selector)
            text_elements = await active_turn.locator(self._text_selector).all()

            if not text_elements:
                logger.warning("No RUFUS text elements found.")
                return ""

            parts = []
            for el in text_elements:
                text = await el.inner_text(timeout=5000)
                stripped = text.strip()
                if stripped:
                    parts.append(stripped)

            result = "\n".join(parts)
            logger.debug("Extracted response text: %d chars.", len(result))
            return result
        except Exception as e:
            logger.error("Failed to extract RUFUS response: %s", e)
            return ""
