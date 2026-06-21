"""Screenshot and PDF capture operations."""

from __future__ import annotations

from typing import Any, Optional

from .._helpers import _resolve
from ..errors import ok, safe_op
from ..session import SessionManager


@safe_op
async def screenshot(
    mgr: SessionManager,
    selector: Optional[str] = None,
    by: str = "auto",
    full_page: bool = False,
    path: Optional[str] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    # pydoll picks format from the path extension, defaulting to JPEG for base64-only.
    fmt = path.rsplit(".", 1)[-1].lower() if path and "." in path else "jpeg"
    fmt = "jpeg" if fmt == "jpg" else fmt
    async with session.lock:
        if selector:
            element = await _resolve(session, selector, by, mgr.config.default_timeout)
            data = await element.take_screenshot(path=path, as_base64=True)
        else:
            data = await session.active_tab.take_screenshot(
                path=path, beyond_viewport=full_page, as_base64=True
            )
    return ok(format=fmt, base64=data, saved_to=path)


@safe_op
async def print_pdf(
    mgr: SessionManager,
    path: Optional[str] = None,
    landscape: bool = False,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        data = await session.active_tab.print_to_pdf(
            path=path, landscape=landscape, as_base64=True
        )
    return ok(format="pdf", base64=data, saved_to=path)
