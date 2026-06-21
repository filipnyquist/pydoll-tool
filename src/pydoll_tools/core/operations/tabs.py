"""Tab management operations."""

from __future__ import annotations

from typing import Any, Optional

from ..errors import ok, safe_op
from ..session import SessionManager


@safe_op
async def new_tab(
    mgr: SessionManager, url: str = "", session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        kwargs = {"browser_context_id": session.context_id} if session.context_id else {}
        tab = await session.browser.new_tab(url, **kwargs)
        tid = session.tab_id(tab)
        session.tabs[tid] = tab
        session.active_tab = tab
    return ok(tab_id=tid)


@safe_op
async def list_tabs(mgr: SessionManager, session_id: Optional[str] = None) -> dict[str, Any]:
    session = await mgr.get(session_id)
    active = session.tab_id(session.active_tab)
    return ok(active=active, tabs=list(session.tabs))


@safe_op
async def switch_tab(
    mgr: SessionManager, tab_id: str, session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    tab = session.tabs.get(tab_id)
    if tab is None:
        return ok(switched=False, error=f"unknown tab {tab_id}")
    session.active_tab = tab
    session.active_frame = None
    await tab.bring_to_front()
    return ok(switched=True, active=tab_id)


@safe_op
async def close_tab(
    mgr: SessionManager, tab_id: str, session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    tab = session.tabs.pop(tab_id, None)
    if tab is None:
        return ok(closed=False)
    await tab.close()
    if session.active_tab is tab and session.tabs:
        session.active_tab = next(iter(session.tabs.values()))
    return ok(closed=True)
