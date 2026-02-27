"""Async retry decorator with exponential backoff."""

import asyncio
import functools
import logging
from typing import Callable, Tuple, Type

logger = logging.getLogger(__name__)


def async_retry(
    max_attempts: int = 3,
    backoff_base: float = 2.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
) -> Callable:
    """Decorator that retries an async function with exponential backoff.

    Args:
        max_attempts: Maximum number of attempts before raising.
        backoff_base: Base for exponential backoff (wait = base^attempt seconds).
        exceptions: Tuple of exception types to catch and retry on.
    """

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            for attempt in range(1, max_attempts + 1):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    if attempt == max_attempts:
                        logger.error(
                            "All %d attempts failed for %s: %s",
                            max_attempts,
                            func.__name__,
                            e,
                        )
                        raise
                    wait = backoff_base**attempt
                    logger.warning(
                        "Attempt %d/%d failed for %s: %s. Retrying in %.1fs...",
                        attempt,
                        max_attempts,
                        func.__name__,
                        e,
                        wait,
                    )
                    await asyncio.sleep(wait)

        return wrapper

    return decorator
