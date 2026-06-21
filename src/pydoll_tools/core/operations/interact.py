"""Element interaction operations (find, click, type, ...)."""

from __future__ import annotations

import json
from typing import Any, Optional

from .._helpers import _human_pause, _resolve
from ..errors import ok, safe_op
from ..session import SessionManager


def _timeout(mgr: SessionManager, timeout: Optional[int]) -> int:
    return mgr.config.default_timeout if timeout is None else timeout


@safe_op
async def find_element(
    mgr: SessionManager,
    selector: str,
    by: str = "auto",
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    """Confirm an element exists and return a stateless handle for later calls."""
    session = await mgr.get(session_id)
    async with session.lock:
        element = await _resolve(session, selector, by, _timeout(mgr, timeout))
        return ok(
            found=True,
            handle={"selector": selector, "by": by},
            tag=element.tag_name,
            text=(await element.text or "")[:200],
        )


@safe_op
async def click(
    mgr: SessionManager,
    selector: str,
    by: str = "auto",
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        element = await _resolve(session, selector, by, _timeout(mgr, timeout))
        await _human_pause(session)
        await element.click()
    return ok()


@safe_op
async def type_text(
    mgr: SessionManager,
    selector: str,
    text: str,
    by: str = "auto",
    clear_first: bool = True,
    humanize: Optional[bool] = None,
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    human = session.humanize if humanize is None else humanize
    async with session.lock:
        element = await _resolve(session, selector, by, _timeout(mgr, timeout))
        if clear_first:
            await element.clear()
        await _human_pause(session)
        await element.type_text(text, humanize=human)
    return ok()


@safe_op
async def clear(
    mgr: SessionManager,
    selector: str,
    by: str = "auto",
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        element = await _resolve(session, selector, by, _timeout(mgr, timeout))
        await element.clear()
    return ok()


@safe_op
async def get_attribute(
    mgr: SessionManager,
    selector: str,
    name: str,
    by: str = "auto",
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        element = await _resolve(session, selector, by, _timeout(mgr, timeout))
        return ok(value=element.get_attribute(name))


@safe_op
async def select_option(
    mgr: SessionManager,
    selector: str,
    value: str,
    by: str = "auto",
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        element = await _resolve(session, selector, by, _timeout(mgr, timeout))
        v = json.dumps(value)
        script = (
            f"const el=arguments[0], v={v};"
            "for(const o of el.options){if(o.value===v||o.text===v){el.value=o.value;"
            "el.dispatchEvent(new Event('change',{bubbles:true}));return true;}}return false;"
        )
        await session.active_tab.execute_script(script, element=element)
    return ok()
