"""localStorage / sessionStorage access via page scripts."""

from __future__ import annotations

import json
from typing import Any, Optional

from .._helpers import _script_value
from ..errors import ok, safe_op
from ..session import SessionManager


async def _run(mgr: SessionManager, session_id: Optional[str], script: str) -> Any:
    session = await mgr.get(session_id)
    async with session.lock:
        resp = await session.active_tab.execute_script(script)
    return _script_value(resp)


def _storage_get(store: str, key: Optional[str]) -> str:
    if key is None:
        return f"return JSON.stringify(Object.assign({{}}, window.{store}))"
    return f"return window.{store}.getItem({json.dumps(key)})"


@safe_op
async def local_storage_get(
    mgr: SessionManager, key: Optional[str] = None, session_id: Optional[str] = None
) -> dict[str, Any]:
    value = await _run(mgr, session_id, _storage_get("localStorage", key))
    if key is None and isinstance(value, str):
        value = json.loads(value)
    return ok(value=value)


@safe_op
async def local_storage_set(
    mgr: SessionManager, key: str, value: str, session_id: Optional[str] = None
) -> dict[str, Any]:
    await _run(
        mgr, session_id, f"window.localStorage.setItem({json.dumps(key)}, {json.dumps(value)})"
    )
    return ok()


@safe_op
async def local_storage_clear(
    mgr: SessionManager, session_id: Optional[str] = None
) -> dict[str, Any]:
    await _run(mgr, session_id, "window.localStorage.clear()")
    return ok()


@safe_op
async def session_storage_get(
    mgr: SessionManager, key: Optional[str] = None, session_id: Optional[str] = None
) -> dict[str, Any]:
    value = await _run(mgr, session_id, _storage_get("sessionStorage", key))
    if key is None and isinstance(value, str):
        value = json.loads(value)
    return ok(value=value)


@safe_op
async def session_storage_set(
    mgr: SessionManager, key: str, value: str, session_id: Optional[str] = None
) -> dict[str, Any]:
    await _run(
        mgr, session_id, f"window.sessionStorage.setItem({json.dumps(key)}, {json.dumps(value)})"
    )
    return ok()


@safe_op
async def session_storage_clear(
    mgr: SessionManager, session_id: Optional[str] = None
) -> dict[str, Any]:
    await _run(mgr, session_id, "window.sessionStorage.clear()")
    return ok()
