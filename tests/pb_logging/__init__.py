"""Optional power board logging for the test runner (see logger.py)."""
from .logger import attach, disable_for_run, enable_for_run, flush, load_settings

__all__ = ["attach", "disable_for_run", "enable_for_run", "flush", "is_platform_enabled"]


def is_platform_enabled(platform: str) -> bool:
    return platform in load_settings().get("platforms", [])
