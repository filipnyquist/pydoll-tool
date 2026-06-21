"""Isolated browser contexts (incognito-like, optional per-context proxy)."""

from __future__ import annotations

from typing import Any, Optional

from ..errors import ok, safe_op
from ..session import SessionManager


@safe_op
async def create_context(
    mgr: SessionManager, proxy: Optional[str] = None, bypass: Optional[str] = None
) -> dict[str, Any]:
    """Open an isolated context with its own cookies/storage and an optional proxy."""
    session = await mgr.create_context(proxy=proxy, bypass=bypass)
    return ok(session_id=session.id, context_id=session.context_id)


@safe_op
async def list_contexts(mgr: SessionManager, session_id: Optional[str] = None) -> dict[str, Any]:
    session = await mgr.get(session_id)
    contexts = await session.browser.get_browser_contexts()
    return ok(contexts=contexts)


@safe_op
async def close_context(mgr: SessionManager, session_id: str) -> dict[str, Any]:
    """Close an isolated-context session by its session id (e.g. 'ctx-abcd1234')."""
    return ok(closed=await mgr.close(session_id))
