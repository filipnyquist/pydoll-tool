"""Configuration for browser sessions."""

from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass
class BrowserConfig:
    """Settings applied when a new browser session is started.

    Values fall back to environment variables so the MCP server can be configured
    without code changes:

    - ``PYDOLL_HEADLESS`` (default ``"1"``)
    - ``PYDOLL_DOWNLOAD_DIR``
    - ``PYDOLL_BINARY`` (path to a Chrome/Chromium binary)
    - ``PYDOLL_DEFAULT_TIMEOUT`` (seconds, default ``10``)
    """

    headless: bool = field(default_factory=lambda: os.getenv("PYDOLL_HEADLESS", "1") != "0")
    download_dir: str | None = field(default_factory=lambda: os.getenv("PYDOLL_DOWNLOAD_DIR"))
    binary_location: str | None = field(default_factory=lambda: os.getenv("PYDOLL_BINARY"))
    default_timeout: int = field(
        default_factory=lambda: int(os.getenv("PYDOLL_DEFAULT_TIMEOUT", "10"))
    )
    # Anti-detection: add stealth launch flags and inject the evasion bundle on start.
    stealth: bool = field(default_factory=lambda: os.getenv("PYDOLL_STEALTH", "1") != "0")
    # Human-like timing for clicks/typing/mouse by default.
    humanize: bool = field(default_factory=lambda: os.getenv("PYDOLL_HUMANIZE", "1") != "0")
    extra_args: list[str] = field(default_factory=list)
