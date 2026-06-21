"""Content extraction operations."""

from __future__ import annotations

from typing import Any, Optional

from .._helpers import _resolve, _resolve_all, _script_value, _searcher
from ..errors import ok, safe_op
from ..session import SessionManager


@safe_op
async def get_text(
    mgr: SessionManager,
    selector: Optional[str] = None,
    by: str = "auto",
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        if selector:
            element = await _resolve(session, selector, by, mgr.config.default_timeout)
            return ok(text=await element.text)
        resp = await session.active_tab.execute_script("return document.body.innerText")
        return ok(text=_script_value(resp))


@safe_op
async def get_html(
    mgr: SessionManager,
    selector: Optional[str] = None,
    by: str = "auto",
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        if selector:
            element = await _resolve(session, selector, by, mgr.config.default_timeout)
            return ok(html=await element.inner_html)
        return ok(html=await session.active_tab.page_source)


@safe_op
async def query_all(
    mgr: SessionManager,
    selector: str,
    by: str = "auto",
    attribute: Optional[str] = None,
    limit: int = 100,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        elements = await _resolve_all(session, selector, by)
        out = []
        for el in elements[:limit]:
            out.append(el.get_attribute(attribute) if attribute else await el.text)
        return ok(count=len(out), items=out)


@safe_op
async def execute_js(
    mgr: SessionManager, script: str, session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        resp = await _searcher(session).execute_script(script)
    return ok(result=_script_value(resp))


@safe_op
async def wait_for_selector(
    mgr: SessionManager,
    selector: str,
    by: str = "auto",
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    timeout = mgr.config.default_timeout if timeout is None else timeout
    async with session.lock:
        await _resolve(session, selector, by, timeout)
    return ok(found=True)


@safe_op
async def scroll(
    mgr: SessionManager,
    to: Optional[str] = None,
    by: int = 0,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        if to == "top":
            await session.active_tab.execute_script("window.scrollTo(0, 0)")
        elif to == "bottom":
            await session.active_tab.execute_script(
                "window.scrollTo(0, document.body.scrollHeight)"
            )
        else:
            await session.active_tab.execute_script(f"window.scrollBy(0, {int(by)})")
    return ok()
