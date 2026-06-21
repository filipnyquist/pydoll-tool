"""Element power tools: upload, state, traversal, focus, scroll-into-view."""

from __future__ import annotations

from typing import Any, Optional

from .._helpers import _resolve
from ..errors import ok, safe_op
from ..session import SessionManager


def _timeout(mgr: SessionManager, timeout: Optional[int]) -> int:
    return mgr.config.default_timeout if timeout is None else timeout


async def _summarize(el: Any) -> dict[str, Any]:
    return {"tag": el.tag_name, "text": (await el.text or "")[:120]}


@safe_op
async def upload_file(
    mgr: SessionManager,
    selector: str,
    files: list[str],
    by: str = "auto",
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    """Set files on an <input type=file> element."""
    session = await mgr.get(session_id)
    async with session.lock:
        element = await _resolve(session, selector, by, _timeout(mgr, timeout))
        await element.set_input_files(files)
    return ok(files=files)


@safe_op
async def scroll_into_view(
    mgr: SessionManager,
    selector: str,
    by: str = "auto",
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        element = await _resolve(session, selector, by, _timeout(mgr, timeout))
        await element.scroll_into_view()
    return ok()


@safe_op
async def focus_element(
    mgr: SessionManager,
    selector: str,
    by: str = "auto",
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        element = await _resolve(session, selector, by, _timeout(mgr, timeout))
        await element.focus()
    return ok()


@safe_op
async def element_state(
    mgr: SessionManager,
    selector: str,
    by: str = "auto",
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        el = await _resolve(session, selector, by, _timeout(mgr, timeout))
        bounds = None
        try:
            bounds = await el.get_bounds_using_js()
        except Exception:  # noqa: BLE001 - bounds optional (e.g. hidden element)
            pass
        return ok(
            tag=el.tag_name,
            visible=await el.is_visible(),
            enabled=el.is_enabled,
            interactable=await el.is_interactable(),
            bounds=bounds,
        )


@safe_op
async def wait_until_visible(
    mgr: SessionManager,
    selector: str,
    by: str = "auto",
    interactable: bool = False,
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    wait = _timeout(mgr, timeout)
    async with session.lock:
        element = await _resolve(session, selector, by, wait)
        await element.wait_until(is_visible=True, is_interactable=interactable, timeout=wait)
    return ok(visible=True)


@safe_op
async def get_children(
    mgr: SessionManager,
    selector: str,
    by: str = "auto",
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        el = await _resolve(session, selector, by, _timeout(mgr, timeout))
        children = await el.get_children_elements(raise_exc=False)
        return ok(count=len(children), children=[await _summarize(c) for c in children])


@safe_op
async def get_parent(
    mgr: SessionManager,
    selector: str,
    by: str = "auto",
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        el = await _resolve(session, selector, by, _timeout(mgr, timeout))
        parent = await el.get_parent_element()
        return ok(parent=await _summarize(parent) if parent else None)


@safe_op
async def get_siblings(
    mgr: SessionManager,
    selector: str,
    by: str = "auto",
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        el = await _resolve(session, selector, by, _timeout(mgr, timeout))
        siblings = await el.get_siblings_elements(raise_exc=False)
        return ok(count=len(siblings), siblings=[await _summarize(srb) for srb in siblings])
