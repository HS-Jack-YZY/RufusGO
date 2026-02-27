"""Load and validate settings from YAML configuration file."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


class ConfigError(Exception):
    """Raised when configuration is invalid or missing required keys."""


@dataclass(frozen=True)
class BrowserConfig:
    headless: bool
    channel: str
    user_data_dir: str
    viewport_width: int
    viewport_height: int
    locale: str
    timezone_id: str


@dataclass(frozen=True)
class AmazonConfig:
    base_url: str
    login_check_selector: str
    login_prompt_text: str
    rufus_button_selector: str
    chat_input_selector: str
    send_button_selector: str
    response_container_selector: str
    response_text_selector: str
    loader_selector: str
    product_card_selector: str
    product_card_title_selector: str
    product_card_image_selector: str
    more_details_text: str
    overflow_menu_selector: str
    new_chat_selector: str


@dataclass(frozen=True)
class DelaysConfig:
    typing_min_ms: int
    typing_max_ms: int
    after_type_min_s: float
    after_type_max_s: float
    streaming_poll_interval_ms: int
    streaming_timeout_s: int
    streaming_stable_threshold: int
    between_questions_min_s: float
    between_questions_max_s: float
    page_load_timeout_ms: int
    login_timeout_s: float
    login_poll_interval_s: float


@dataclass(frozen=True)
class RetryConfig:
    max_attempts: int
    backoff_base_s: float


@dataclass(frozen=True)
class InputConfig:
    file_path: str
    question_column: str


@dataclass(frozen=True)
class OutputConfig:
    dir: str
    screenshots_subdir: str
    excel_filename_prefix: str
    screenshot_width_px: int
    screenshot_height_px: int
    row_height_pt: int
    screenshot_retry_attempts: int = 2


@dataclass(frozen=True)
class AppConfig:
    browser: BrowserConfig
    amazon: AmazonConfig
    delays: DelaysConfig
    retry: RetryConfig
    input: InputConfig
    output: OutputConfig


def _get(data: dict[str, Any], *keys: str) -> Any:
    """Traverse nested dict by key path, raising ConfigError if missing."""
    current = data
    path = ".".join(keys)
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            raise ConfigError(f"Missing required config key: {path}")
        current = current[key]
    return current


def load_config(config_path: str | Path) -> AppConfig:
    """Load and validate configuration from a YAML file."""
    path = Path(config_path)
    if not path.exists():
        raise ConfigError(f"Config file not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    if not isinstance(raw, dict):
        raise ConfigError("Config file must contain a YAML mapping")

    browser = BrowserConfig(
        headless=_get(raw, "browser", "headless"),
        channel=_get(raw, "browser", "channel"),
        user_data_dir=_get(raw, "browser", "user_data_dir"),
        viewport_width=_get(raw, "browser", "viewport", "width"),
        viewport_height=_get(raw, "browser", "viewport", "height"),
        locale=_get(raw, "browser", "locale"),
        timezone_id=_get(raw, "browser", "timezone_id"),
    )

    amazon = AmazonConfig(
        base_url=_get(raw, "amazon", "base_url"),
        login_check_selector=_get(raw, "amazon", "login_check_selector"),
        login_prompt_text=_get(raw, "amazon", "login_prompt_text"),
        rufus_button_selector=_get(raw, "amazon", "rufus_button_selector"),
        chat_input_selector=_get(raw, "amazon", "chat_input_selector"),
        send_button_selector=_get(raw, "amazon", "send_button_selector"),
        response_container_selector=_get(raw, "amazon", "response_container_selector"),
        response_text_selector=_get(raw, "amazon", "response_text_selector"),
        loader_selector=_get(raw, "amazon", "loader_selector"),
        product_card_selector=_get(raw, "amazon", "product_card_selector"),
        product_card_title_selector=_get(raw, "amazon", "product_card_title_selector"),
        product_card_image_selector=_get(raw, "amazon", "product_card_image_selector"),
        more_details_text=_get(raw, "amazon", "more_details_text"),
        overflow_menu_selector=_get(raw, "amazon", "overflow_menu_selector"),
        new_chat_selector=_get(raw, "amazon", "new_chat_selector"),
    )

    delays = DelaysConfig(
        typing_min_ms=_get(raw, "delays", "typing_min_ms"),
        typing_max_ms=_get(raw, "delays", "typing_max_ms"),
        after_type_min_s=_get(raw, "delays", "after_type_min_s"),
        after_type_max_s=_get(raw, "delays", "after_type_max_s"),
        streaming_poll_interval_ms=_get(raw, "delays", "streaming_poll_interval_ms"),
        streaming_timeout_s=_get(raw, "delays", "streaming_timeout_s"),
        streaming_stable_threshold=_get(raw, "delays", "streaming_stable_threshold"),
        between_questions_min_s=_get(raw, "delays", "between_questions_min_s"),
        between_questions_max_s=_get(raw, "delays", "between_questions_max_s"),
        page_load_timeout_ms=_get(raw, "delays", "page_load_timeout_ms"),
        login_timeout_s=_get(raw, "delays", "login_timeout_s"),
        login_poll_interval_s=_get(raw, "delays", "login_poll_interval_s"),
    )

    retry = RetryConfig(
        max_attempts=_get(raw, "retry", "max_attempts"),
        backoff_base_s=_get(raw, "retry", "backoff_base_s"),
    )

    input_cfg = InputConfig(
        file_path=_get(raw, "input", "file_path"),
        question_column=_get(raw, "input", "question_column"),
    )

    output_raw = raw.get("output", {})
    output_cfg = OutputConfig(
        dir=_get(raw, "output", "dir"),
        screenshots_subdir=_get(raw, "output", "screenshots_subdir"),
        excel_filename_prefix=_get(raw, "output", "excel_filename_prefix"),
        screenshot_width_px=_get(raw, "output", "screenshot_width_px"),
        screenshot_height_px=_get(raw, "output", "screenshot_height_px"),
        row_height_pt=_get(raw, "output", "row_height_pt"),
        screenshot_retry_attempts=output_raw.get("screenshot_retry_attempts", 2),
    )

    return AppConfig(
        browser=browser,
        amazon=amazon,
        delays=delays,
        retry=retry,
        input=input_cfg,
        output=output_cfg,
    )
