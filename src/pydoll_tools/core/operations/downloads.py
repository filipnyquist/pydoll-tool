"""File download operations."""

from __future__ import annotations

import os
from typing import Any, Optional

from .._helpers import _resolve
from ..errors import ok, safe_op
from ..session import SessionManager


@safe_op
async def set_download_path(
    mgr: SessionManager, path: str, session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    os.makedirs(path, exist_ok=True)
    await session.browser.set_download_path(path)
    session.download_dir = path
    return ok(path=path)


@safe_op
async def download_via_click(
    mgr: SessionManager,
    selector: str,
    by: str = "auto",
    keep_dir: Optional[str] = None,
    return_base64: bool = False,
    download_timeout: float = 60.0,
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    """Click an element that triggers a download and wait for it to finish.

    ``expect_download`` must bracket the click, so this is a single combined tool
    rather than the usual enable/query pair.
    """
    session = await mgr.get(session_id)
    keep = keep_dir or session.download_dir
    resolve_timeout = mgr.config.default_timeout if timeout is None else timeout
    async with session.lock:
        async with session.active_tab.expect_download(
            keep_file_at=keep, timeout=download_timeout
        ) as download:
            element = await _resolve(session, selector, by, resolve_timeout)
            await element.click()
            await download.wait_finished(timeout=download_timeout)
            result = ok(file_path=str(download.file_path))
            if return_base64:
                result["base64"] = await download.read_base64()
            return result
