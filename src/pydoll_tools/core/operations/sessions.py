"""Session lifecycle operations."""

from __future__ import annotations

from typing import Any, Optional

from ..errors import ok, safe_op
from ..session import SessionManager


@safe_op
async def create_session(
    mgr: SessionManager, session_id: Optional[str] = None, proxy: Optional[str] = None
) -> dict[str, Any]:
    if proxy:
        session = await mgr.create_context(proxy=proxy)
    else:
        session = await mgr.create(session_id)
    return ok(session_id=session.id, context_id=session.context_id)


@safe_op
async def list_sessions(mgr: SessionManager) -> dict[str, Any]:
    return ok(sessions=mgr.list_ids())


@safe_op
async def close_session(mgr: SessionManager, session_id: str) -> dict[str, Any]:
    return ok(closed=await mgr.close(session_id))
