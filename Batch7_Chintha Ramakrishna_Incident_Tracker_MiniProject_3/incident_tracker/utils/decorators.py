# utils/decorators.py — reusable function decorators
"""
Decorators used across the project:
  @log_call  — logs function name, args, and return value
  @retry     — retries a function on exception, up to N times
"""

import functools
import time
import logging

logger = logging.getLogger(__name__)


def log_call(func):
    """
    Decorator that logs every call to the wrapped function,
    including arguments and the value it returns (or any exception raised).
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        arg_repr  = ", ".join(repr(a) for a in args)
        kwarg_repr = ", ".join(f"{k}={v!r}" for k, v in kwargs.items())
        all_args  = ", ".join(filter(None, [arg_repr, kwarg_repr]))
        logger.info("→ CALL  %s(%s)", func.__qualname__, all_args)
        try:
            result = func(*args, **kwargs)
            logger.info("← RETURN %s → %r", func.__qualname__, result)
            return result
        except Exception as exc:
            logger.error("✗ ERROR  %s raised %s: %s",
                         func.__qualname__, type(exc).__name__, exc)
            raise
    return wrapper


def retry(times: int = 3, delay: float = 1.0, exceptions=(Exception,)):
    """
    Decorator factory that retries the wrapped function up to *times* attempts
    whenever one of *exceptions* is raised.

    Usage:
        @retry(times=3, delay=2.0)
        def call_api(...): ...
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exc = None
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as exc:
                    last_exc = exc
                    logger.warning(
                        "Attempt %d/%d failed for %s: %s",
                        attempt, times, func.__qualname__, exc
                    )
                    if attempt < times:
                        time.sleep(delay)
            logger.error("All %d attempts exhausted for %s", times, func.__qualname__)
            raise last_exc
        return wrapper
    return decorator
