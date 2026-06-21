"""iframe and shadow-DOM navigation.

A switched-to frame is stored as the iframe ``WebElement`` on ``session.active_frame``;
element ops then resolve inside it via :func:`_searcher` in ``_helpers``.
"""

from __future__ import annotations

from typing import Any, Optional

from .._helpers import _resolve
from ..errors import ok, safe_op
from ..session import SessionManager


@safe_op
async def switch_to_frame(
    mgr: SessionManager,
    selector: str,
    by: str = "auto",
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    """Resolve an <iframe> on the main page and route subsequent element ops into it."""
    session = await mgr.get(session_id)
    timeout = mgr.config.default_timeout if timeout is None else timeout
    async with session.lock:
        session.active_frame = None  # resolve against the main document
        element = await _resolve(session, selector, by, timeout)
        session.active_frame = element
    return ok(switched=True, tag=element.tag_name)


@safe_op
async def switch_to_main_frame(
    mgr: SessionManager, session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    session.active_frame = None
    return ok(switched=True)


@safe_op
async def list_shadow_roots(
    mgr: SessionManager, deep: bool = False, session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        roots = await session.active_tab.find_shadow_roots(deep=deep)
    return ok(count=len(roots))
