"""Extract product card data from RUFUS chat responses.

Product cards in RUFUS use React Native Web components with no <a href>
links in the DOM. Product URLs are obtained by clicking "More details"
on each card and capturing the navigation target URL.
"""

import logging
from typing import List

from playwright.async_api import Locator, Page

from rufusgo.output.models import ProductCard
from rufusgo.utils.config_loader import AppConfig
from rufusgo.utils.delays import random_delay

logger = logging.getLogger(__name__)


class ProductExtractor:
    """Extracts product information from RUFUS recommended product cards."""

    def __init__(self, config: AppConfig) -> None:
        self._config = config
        self._selectors = config.amazon

    async def extract_products(self, page: Page) -> List[ProductCard]:
        """Extract all product cards visible in the RUFUS chat panel.

        Returns a list of ProductCard objects with title, URL, and image URL.
        """
        try:
            # Find product card containers within the active turn
            active_turn = page.locator(self._selectors.response_container_selector)
            cards = await active_turn.locator(
                self._selectors.product_card_selector
            ).all()

            if not cards:
                logger.info("No product cards found in RUFUS response.")
                return []

            products = []
            for i, card in enumerate(cards, start=1):
                product = await self._extract_single_card(page, card, rank=i)
                if product:
                    products.append(product)

            logger.info("Extracted %d product cards.", len(products))
            return products
        except Exception as e:
            logger.error("Failed to extract products: %s", e)
            return []

    async def _extract_single_card(
        self, page: Page, card: Locator, rank: int
    ) -> ProductCard | None:
        """Extract data from a single product card element."""
        try:
            title = await self._extract_title(card)
            image_url = await self._extract_image_url(card)
            url = await self._extract_url_by_navigation(page, card)

            return ProductCard(
                rank=rank,
                title=title,
                url=url,
                image_url=image_url,
            )
        except Exception as e:
            logger.warning("Failed to extract card #%d: %s", rank, e)
            return None

    async def _extract_title(self, card: Locator) -> str:
        """Extract the product title from the img alt attribute.

        The product image's alt attribute contains the full untruncated
        product title, unlike the visible text which is clamped to 2 lines.
        """
        try:
            img = card.locator(self._selectors.product_card_title_selector).first
            alt_text = await img.get_attribute("alt", timeout=3000)
            return (alt_text or "").strip()
        except Exception:
            return ""

    async def _extract_image_url(self, card: Locator) -> str:
        """Extract the product image URL from the img src attribute."""
        try:
            img = card.locator(self._selectors.product_card_image_selector).first
            return await img.get_attribute("src", timeout=3000) or ""
        except Exception:
            return ""

    async def _extract_url_by_navigation(
        self, page: Page, card: Locator
    ) -> str:
        """Extract product URL by clicking 'More details' and capturing navigation.

        RUFUS product cards use React Native Web div[role="button"] with
        JavaScript click handlers — no <a href> in the DOM. We click the
        'More details' link, wait for navigation, capture the URL, then
        go back to the RUFUS chat page.
        """
        try:
            more_details = card.get_by_text(
                self._selectors.more_details_text, exact=True
            )
            if not await more_details.is_visible():
                logger.debug("'More details' not visible for card, skipping URL.")
                return ""

            # Click and wait for navigation
            async with page.expect_navigation(timeout=10000):
                await more_details.click()

            product_url = page.url
            logger.debug("Captured product URL: %s", product_url[:80])

            # Navigate back to the RUFUS chat
            await page.go_back(timeout=10000)
            await page.wait_for_load_state("domcontentloaded")
            await random_delay(1.0, 2.0)

            # Re-open the RUFUS panel (it may close after navigation)
            rufus_btn = page.locator(self._selectors.rufus_button_selector)
            if await rufus_btn.is_visible():
                await rufus_btn.click()
                await random_delay(0.5, 1.0)

            return product_url
        except Exception as e:
            logger.warning("Failed to extract URL by navigation: %s", e)
            return ""

    def get_card_locators(self, page: Page) -> Locator:
        """Return a locator for all product card containers in the active turn.

        Useful for screenshot capture which needs the raw locators.
        """
        active_turn = page.locator(self._selectors.response_container_selector)
        return active_turn.locator(self._selectors.product_card_selector)
