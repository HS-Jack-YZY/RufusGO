"""CLI entry point for RufusGO batch RUFUS interaction tool."""

import asyncio
import logging
from datetime import datetime
from pathlib import Path
from typing import List

import click
import pandas as pd

from rufusgo.amazon.login import LoginManager
from rufusgo.amazon.rufus import RufusInteractor
from rufusgo.browser.context import BrowserManager
from rufusgo.capture.screenshot import ScreenshotCapture
from rufusgo.extraction.product_extractor import ProductExtractor
from rufusgo.output.excel_writer import ExcelWriter
from rufusgo.output.models import ProductCard, RufusResult
from rufusgo.utils.config_loader import AppConfig, load_config
from rufusgo.utils.delays import random_delay
from rufusgo.utils.logger import setup_logger

logger = logging.getLogger(__name__)


def read_questions(file_path: str, column: str) -> List[str]:
    """Read questions from a CSV or Excel file.

    Args:
        file_path: Path to the input file (.csv or .xlsx).
        column: Column name containing the questions.

    Returns:
        List of question strings.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {path}")

    if path.suffix == ".csv":
        df = pd.read_csv(path)
    elif path.suffix in (".xlsx", ".xls"):
        df = pd.read_excel(path)
    else:
        raise ValueError(f"Unsupported input file format: {path.suffix}")

    if column not in df.columns:
        raise ValueError(
            f"Column '{column}' not found in {path.name}. "
            f"Available columns: {list(df.columns)}"
        )

    questions = df[column].dropna().astype(str).tolist()
    logger.info("Loaded %d questions from %s", len(questions), path.name)
    return questions


def build_run_dirs(config: AppConfig, project_root: Path) -> tuple[Path, Path]:
    """Create a timestamped run directory and return (excel_path, screenshots_dir).

    Each run gets its own isolated directory so successive runs never
    overwrite each other:
        data/output/run_20260226_173440/
        ├── rufus_results.xlsx
        └── screenshots/
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = project_root / config.output.dir / f"run_{timestamp}"
    run_dir.mkdir(parents=True, exist_ok=True)

    excel_path = run_dir / f"{config.output.excel_filename_prefix}.xlsx"
    screenshots_dir = run_dir / config.output.screenshots_subdir
    screenshots_dir.mkdir(parents=True, exist_ok=True)

    return excel_path, screenshots_dir


async def run_batch(
    config: AppConfig,
    project_root: Path,
    input_file: str | None,
    start_from: int,
) -> None:
    """Execute the batch RUFUS interaction workflow."""
    questions = read_questions(
        input_file or str(project_root / config.input.file_path),
        config.input.question_column,
    )

    if not questions:
        print("[RufusGO] No questions found in input file.")
        return

    output_path, screenshots_dir = build_run_dirs(config, project_root)

    results: List[RufusResult] = []
    excel_writer = ExcelWriter(config.output)

    async with BrowserManager(config, project_root) as browser:
        page = await browser.new_page()

        # Login check
        login_mgr = LoginManager(config)
        if not await login_mgr.is_logged_in(page):
            await login_mgr.prompt_manual_login(page)

        rufus = RufusInteractor(config)
        extractor = ProductExtractor(config)
        screenshotter = ScreenshotCapture(config, screenshots_dir)

        total = len(questions)
        for i, question in enumerate(questions[start_from:], start=start_from):
            q_num = i + 1
            print(f"\n[{q_num}/{total}] Asking: {question[:80]}")

            result = RufusResult(
                question_index=q_num,
                question_text=question,
                rufus_text_response="",
            )

            try:
                # Check session is still valid (non-navigating check)
                if i > start_from and not await login_mgr.check_login_on_current_page(page):
                    print("[RufusGO] Session expired. Please re-login.")
                    await login_mgr.prompt_manual_login(page)

                # Ask RUFUS
                response_text = await rufus.ask(page, question)
                result.rufus_text_response = response_text

                # Screenshot the chat pane FIRST (before any navigation)
                chat_shot = await screenshotter.capture_chat_pane(page, q_num)
                result.chat_screenshot_path = str(chat_shot) if chat_shot else None

                # Screenshot product cards BEFORE extraction
                # (extraction navigates away for URL capture)
                card_locator = extractor.get_card_locators(page)
                card_elements = await card_locator.all()
                card_screenshots = {}
                for j, card_el in enumerate(card_elements, start=1):
                    shot_path = await screenshotter.capture_product_card(
                        card_el, q_num, j
                    )
                    card_screenshots[j] = str(shot_path) if shot_path else None

                # Extract products (this navigates for URL capture)
                raw_products = await extractor.extract_products(page)

                # Merge screenshots with extracted product data
                products_with_screenshots = []
                for product in raw_products:
                    products_with_screenshots.append(
                        ProductCard(
                            rank=product.rank,
                            title=product.title,
                            url=product.url,
                            image_url=product.image_url,
                            screenshot_path=card_screenshots.get(product.rank),
                        )
                    )

                result.products = products_with_screenshots

                print(
                    f"  -> Response: {response_text[:100]}..."
                    if len(response_text) > 100
                    else f"  -> Response: {response_text}"
                )
                print(f"  -> Products found: {len(products_with_screenshots)}")

            except Exception as e:
                logger.error("Question %d failed: %s", q_num, e, exc_info=True)
                result.error = str(e)
                print(f"  -> ERROR: {e}")

            results.append(result)

            # Incremental save after each question
            excel_writer.write(results, output_path)

            # Delay between questions (skip after the last one)
            if i < total - 1:
                await random_delay(
                    config.delays.between_questions_min_s,
                    config.delays.between_questions_max_s,
                )

    print(f"\n{'=' * 60}")
    print(f"[RufusGO] Done! {len(results)} questions processed.")
    print(f"[RufusGO] Results saved to: {output_path}")
    print(f"[RufusGO] Screenshots in: {screenshots_dir}")
    print(f"{'=' * 60}")


@click.command()
@click.option(
    "--config",
    "config_path",
    default="config/settings.yaml",
    help="Path to settings.yaml config file.",
)
@click.option(
    "--input",
    "input_file",
    default=None,
    help="Override input file path from config.",
)
@click.option(
    "--headless",
    is_flag=True,
    default=False,
    help="Run browser in headless mode.",
)
@click.option(
    "--start-from",
    "start_from",
    default=0,
    type=int,
    help="Resume from question index N (0-based).",
)
def main(config_path: str, input_file: str | None, headless: bool, start_from: int):
    """RufusGO - Batch Amazon RUFUS AI interaction tool."""
    setup_logger()

    project_root = Path(__file__).resolve().parent.parent
    config = load_config(project_root / config_path)

    # Override headless if flag is set
    if headless:
        # Config is frozen, so we need to create a new one
        from dataclasses import replace

        new_browser = replace(config.browser, headless=True)
        config = replace(config, browser=new_browser)

    print("[RufusGO] Starting batch RUFUS interaction...")
    print(f"[RufusGO] Config: {config_path}")
    print(f"[RufusGO] Headless: {config.browser.headless}")

    asyncio.run(run_batch(config, project_root, input_file, start_from))


if __name__ == "__main__":
    main()
