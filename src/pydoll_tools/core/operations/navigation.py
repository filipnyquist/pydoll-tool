"""Navigation operations."""

from __future__ import annotations

from typing import Any, Optional

from ..errors import ok, safe_op
from ..session import SessionManager


@safe_op
async def navigate(
    mgr: SessionManager, url: str, timeout: int = 300, session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        await session.active_tab.go_to(url, timeout=timeout)
        return ok(url=await session.active_tab.current_url, title=await session.active_tab.title)


@safe_op
async def current_url(mgr: SessionManager, session_id: Optional[str] = None) -> dict[str, Any]:
    session = await mgr.get(session_id)
    return ok(url=await session.active_tab.current_url)


@safe_op
async def page_title(mgr: SessionManager, session_id: Optional[str] = None) -> dict[str, Any]:
    session = await mgr.get(session_id)
    return ok(title=await session.active_tab.title)


@safe_op
async def go_back(mgr: SessionManager, session_id: Optional[str] = None) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        await session.active_tab.execute_script("window.history.back()")
    return ok()


@safe_op
async def go_forward(mgr: SessionManager, session_id: Optional[str] = None) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        await session.active_tab.execute_script("window.history.forward()")
    return ok()


@safe_op
async def reload(mgr: SessionManager, session_id: Optional[str] = None) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        await session.active_tab.refresh()
    return ok()
