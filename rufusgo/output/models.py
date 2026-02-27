"""Data models for RUFUS interaction results."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional


@dataclass(frozen=True)
class ProductCard:
    """Represents a single product recommended by RUFUS."""

    rank: int
    title: str
    url: str
    image_url: str
    screenshot_path: Optional[str] = None


@dataclass
class RufusResult:
    """Represents the complete result of asking RUFUS one question."""

    question_index: int
    question_text: str
    rufus_text_response: str
    products: List[ProductCard] = field(default_factory=list)
    chat_screenshot_path: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    error: Optional[str] = None
