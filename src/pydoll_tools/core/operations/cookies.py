"""Cookie operations."""

from __future__ import annotations

from typing import Any, Optional

from ..errors import ok, safe_op
from ..session import SessionManager


@safe_op
async def get_cookies(mgr: SessionManager, session_id: Optional[str] = None) -> dict[str, Any]:
    session = await mgr.get(session_id)
    return ok(cookies=await session.active_tab.get_cookies())


@safe_op
async def set_cookies(
    mgr: SessionManager, cookies: list[dict[str, Any]], session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    await session.active_tab.set_cookies(cookies)
    return ok(count=len(cookies))


@safe_op
async def delete_cookies(mgr: SessionManager, session_id: Optional[str] = None) -> dict[str, Any]:
    session = await mgr.get(session_id)
    await session.active_tab.delete_all_cookies()
    return ok()
