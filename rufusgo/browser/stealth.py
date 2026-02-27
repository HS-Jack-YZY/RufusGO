"""Anti-detection helpers for browser automation.

Uses real Chrome channel and realistic browser parameters to reduce
the chance of being detected as a bot by Amazon.
"""

from rufusgo.utils.config_loader import BrowserConfig

# Real Chrome User-Agent string (Chrome 122 on macOS)
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/122.0.0.0 Safari/537.36"
)


def build_launch_args(config: BrowserConfig) -> dict:
    """Build Playwright launch arguments optimized for anti-detection.

    Returns a dict suitable for passing to
    playwright.chromium.launch_persistent_context().
    """
    return {
        "user_data_dir": config.user_data_dir,
        "headless": config.headless,
        "channel": config.channel,
        "viewport": {
            "width": config.viewport_width,
            "height": config.viewport_height,
        },
        "locale": config.locale,
        "timezone_id": config.timezone_id,
        "user_agent": DEFAULT_USER_AGENT,
        "args": [
            "--disable-blink-features=AutomationControlled",
            "--no-first-run",
            "--no-default-browser-check",
        ],
        "ignore_https_errors": False,
        "java_script_enabled": True,
        "has_touch": False,
    }
