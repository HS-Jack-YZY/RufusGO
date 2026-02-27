"""Screenshot capture for RUFUS chat pane and individual product cards.

Uses a style-override technique to capture the full content of scrollable
containers: temporarily expands overflow-clipped ancestors so Playwright
can screenshot the entire element, then restores original styles.
"""

import asyncio
import logging
from pathlib import Path

from playwright.async_api import Locator, Page

from rufusgo.utils.config_loader import AppConfig

logger = logging.getLogger(__name__)

# JavaScript to expand scrollable ancestors of an element so the full
# content is visible for screenshot.  Skips position:fixed/sticky
# ancestors to preserve their stacking context.  Caps at 20 ancestors
# to avoid excessive reflow on deep DOM trees.  Returns the count of
# expanded ancestors.
_JS_EXPAND_ANCESTORS = """
(element) => {
    const saved = [];
    let node = element;
    while (node && node !== document.documentElement && saved.length < 20) {
        const style = getComputedStyle(node);
        const pos = style.position;
        if (pos === 'fixed' || pos === 'sticky') {
            node = node.parentElement;
            continue;
        }
        const isScrollable = (
            style.overflow !== 'visible' ||
            style.overflowY !== 'visible' ||
            style.overflowX !== 'visible'
        );
        if (isScrollable) {
            saved.push({
                el: node,
                overflow: node.style.overflow,
                overflowY: node.style.overflowY,
                overflowX: node.style.overflowX,
                maxHeight: node.style.maxHeight,
                height: node.style.height,
            });
            node.style.overflow = 'visible';
            node.style.overflowY = 'visible';
            node.style.overflowX = 'visible';
            node.style.maxHeight = 'none';
            node.style.height = 'auto';
        }
        node = node.parentElement;
    }
    element.__rufus_saved_styles = saved;
    return saved.length;
}
"""

_JS_RESTORE_ANCESTORS = """
(element) => {
    const saved = element.__rufus_saved_styles || [];
    for (const entry of saved) {
        entry.el.style.overflow = entry.overflow;
        entry.el.style.overflowY = entry.overflowY;
        entry.el.style.overflowX = entry.overflowX;
        entry.el.style.maxHeight = entry.maxHeight;
        entry.el.style.height = entry.height;
    }
    delete element.__rufus_saved_styles;
}
"""


class ScreenshotCapture:
    """Captures screenshots of RUFUS chat responses and product cards."""

    def __init__(self, config: AppConfig, output_dir: Path) -> None:
        self._config = config
        self._output_dir = output_dir
        self._retry_attempts = max(1, config.output.screenshot_retry_attempts)
        self._output_dir.mkdir(parents=True, exist_ok=True)

    async def capture_chat_pane(self, page: Page, question_index: int) -> Path | None:
        """Capture a full-content screenshot of the RUFUS chat response area.

        Expands scrollable ancestors before capture so the entire response
        is included, even for long RUFUS answers.

        Args:
            page: The Playwright page.
            question_index: 1-based index for naming the file.

        Returns:
            Path to the saved screenshot, or None on failure.
        """
        path = self._output_dir / f"q{question_index:03d}_chat.png"

        for attempt in range(1, self._retry_attempts + 1):
            expanded = False
            target = None
            try:
                # Re-query locator each attempt to avoid stale references
                selector = self._config.amazon.response_container_selector
                containers = await page.locator(selector).all()
                if not containers:
                    logger.warning(
                        "No response container found for screenshot (q%d).",
                        question_index,
                    )
                    return None

                target = containers[-1]

                # Wait for the element to be visible and stable
                await target.wait_for(state="visible", timeout=5000)
                await target.scroll_into_view_if_needed()

                # Expand scrollable ancestors to reveal full content
                expanded_count = await target.evaluate(_JS_EXPAND_ANCESTORS)
                expanded = expanded_count > 0
                if expanded:
                    logger.debug(
                        "Expanded %d scrollable ancestors for full capture.",
                        expanded_count,
                    )
                    # Brief pause for layout reflow
                    await asyncio.sleep(0.3)

                await target.screenshot(path=str(path))
                logger.info("Chat screenshot saved: %s", path.name)
                return path

            except Exception as e:
                logger.warning(
                    "Chat screenshot attempt %d/%d failed (q%d): %s",
                    attempt,
                    self._retry_attempts,
                    question_index,
                    e,
                )
                if attempt < self._retry_attempts:
                    await asyncio.sleep(1.0)
            finally:
                if expanded and target is not None:
                    try:
                        await target.evaluate(_JS_RESTORE_ANCESTORS)
                    except Exception as restore_err:
                        logger.warning(
                            "Failed to restore ancestor styles: %s",
                            restore_err,
                        )

        logger.warning(
            "Chat screenshot skipped for question %d after %d attempts.",
            question_index,
            self._retry_attempts,
        )
        return None

    async def capture_product_card(
        self,
        card_locator: Locator,
        question_index: int,
        card_index: int,
    ) -> Path | None:
        """Capture a screenshot of a single product card.

        Args:
            card_locator: Playwright locator for the product card element.
            question_index: 1-based question index for naming.
            card_index: 1-based card index for naming.

        Returns:
            Path to the saved screenshot, or None on failure.
        """
        path = (
            self._output_dir
            / f"q{question_index:03d}_card_{card_index:03d}.png"
        )

        for attempt in range(1, self._retry_attempts + 1):
            try:
                await card_locator.wait_for(state="visible", timeout=5000)
                await card_locator.scroll_into_view_if_needed()

                await card_locator.screenshot(path=str(path))
                logger.info("Product card screenshot saved: %s", path.name)
                return path

            except Exception as e:
                logger.warning(
                    "Product card screenshot attempt %d/%d failed "
                    "(q%d, card%d): %s",
                    attempt,
                    self._retry_attempts,
                    question_index,
                    card_index,
                    e,
                )
                if attempt < self._retry_attempts:
                    await asyncio.sleep(1.0)

        logger.warning(
            "Product card screenshot skipped (question %d, card %d) "
            "after %d attempts.",
            question_index,
            card_index,
            self._retry_attempts,
        )
        return None
