"""Excel output writer with embedded screenshots and hyperlinks."""

import logging
from pathlib import Path
from typing import List

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from PIL import Image as PILImage

from rufusgo.output.models import ProductCard, RufusResult
from rufusgo.utils.config_loader import OutputConfig

logger = logging.getLogger(__name__)

HEADERS = [
    "Question #",
    "Question",
    "RUFUS Response",
    "Product Rank",
    "Product Title",
    "Product URL",
    "Product Screenshot",
    "Chat Screenshot",
    "Timestamp",
    "Error",
]

HEADER_FILL = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
HEADER_FONT = Font(name="Arial", size=11, bold=True, color="FFFFFF")
BODY_FONT = Font(name="Arial", size=10)
LINK_FONT = Font(name="Arial", size=10, color="0563C1", underline="single")
WRAP_ALIGNMENT = Alignment(vertical="top", wrap_text=True)


class ExcelWriter:
    """Writes RUFUS batch results to an Excel file with embedded images."""

    def __init__(self, output_config: OutputConfig) -> None:
        self._config = output_config

    def write(self, results: List[RufusResult], output_path: Path) -> None:
        """Write all results to an Excel file.

        Each product card becomes its own row. Questions with no products
        get a single row with empty product columns.
        """
        wb = Workbook()
        ws = wb.active
        ws.title = "RUFUS Results"

        self._write_headers(ws)

        row = 2
        for result in results:
            if not result.products:
                row = self._write_row(ws, row, result, product=None)
            else:
                for product in result.products:
                    row = self._write_row(ws, row, result, product=product)

        self._apply_column_widths(ws)
        wb.save(str(output_path))
        logger.info("Excel saved: %s (%d rows)", output_path.name, row - 2)

    def _write_headers(self, ws) -> None:
        """Write and style the header row."""
        for col_idx, header in enumerate(HEADERS, start=1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.freeze_panes = "A2"

    def _write_row(
        self,
        ws,
        row: int,
        result: RufusResult,
        product: ProductCard | None,
    ) -> int:
        """Write a single data row and return the next row number."""
        ws.cell(row, 1, result.question_index).font = BODY_FONT
        ws.cell(row, 2, result.question_text).font = BODY_FONT
        ws.cell(row, 2).alignment = WRAP_ALIGNMENT

        ws.cell(row, 3, result.rufus_text_response).font = BODY_FONT
        ws.cell(row, 3).alignment = WRAP_ALIGNMENT

        if product:
            ws.cell(row, 4, product.rank).font = BODY_FONT

            ws.cell(row, 5, product.title).font = BODY_FONT
            ws.cell(row, 5).alignment = WRAP_ALIGNMENT

            if product.url:
                url_cell = ws.cell(row, 6, product.url)
                url_cell.hyperlink = product.url
                url_cell.font = LINK_FONT

            if product.screenshot_path:
                self._embed_image(ws, row, 7, product.screenshot_path)

        if result.chat_screenshot_path:
            self._embed_image(ws, row, 8, result.chat_screenshot_path)

        ws.cell(row, 9, result.timestamp.isoformat()).font = BODY_FONT
        ws.cell(row, 10, result.error or "").font = BODY_FONT

        # Set row height to accommodate embedded images
        ws.row_dimensions[row].height = self._config.row_height_pt

        return row + 1

    def _embed_image(self, ws, row: int, col: int, img_path: str) -> None:
        """Resize and embed an image into a cell."""
        path = Path(img_path)
        if not path.exists():
            logger.warning("Image not found, skipping embed: %s", img_path)
            return

        try:
            # Resize with Pillow to control file size
            with PILImage.open(path) as pil_img:
                target_w = self._config.screenshot_width_px
                target_h = self._config.screenshot_height_px
                pil_img.thumbnail((target_w, target_h))
                resized_path = path.with_stem(f"{path.stem}_thumb")
                pil_img.save(str(resized_path), "PNG")

            xl_img = XLImage(str(resized_path))
            cell_ref = f"{get_column_letter(col)}{row}"
            ws.add_image(xl_img, cell_ref)
        except Exception as e:
            logger.error("Failed to embed image %s: %s", img_path, e)

    def _apply_column_widths(self, ws) -> None:
        """Set reasonable column widths for readability."""
        widths = {
            1: 12,   # Question #
            2: 40,   # Question
            3: 60,   # RUFUS Response
            4: 12,   # Product Rank
            5: 35,   # Product Title
            6: 45,   # Product URL
            7: 30,   # Product Screenshot
            8: 30,   # Chat Screenshot
            9: 22,   # Timestamp
            10: 30,  # Error
        }
        for col, width in widths.items():
            ws.column_dimensions[get_column_letter(col)].width = width
