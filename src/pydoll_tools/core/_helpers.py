"""Shared helpers used across operation submodules."""

from __future__ import annotations

import asyncio
import random
from typing import Any, Optional

from pydoll.constants import By

from .errors import ElementNotFound
from .session import Session


async def _human_pause(session: Session, lo: float = 0.02, hi: float = 0.08) -> None:
    """Sleep a small jittered interval when the session prefers human-like timing."""
    if getattr(session, "humanize", False):
        await asyncio.sleep(random.uniform(lo, hi))

_BY_MAP = {
    "id": By.ID,
    "class_name": By.CLASS_NAME,
    "name": By.NAME,
    "tag_name": By.TAG_NAME,
    "css": By.CSS_SELECTOR,
    "xpath": By.XPATH,
}


def _script_value(resp: Any) -> Any:
    """Pull the JS return value out of a CDP ``Runtime.evaluate`` response dict."""
    if isinstance(resp, dict):
        inner = resp.get("result", {})
        if isinstance(inner, dict) and "result" in inner:
            return inner["result"].get("value")
    return resp


def _searcher(session: Session):
    """Return the object element queries run against (a frame when one is active)."""
    return session.active_frame if session.active_frame is not None else session.active_tab


async def _resolve(session: Session, selector: str, by: str, timeout: Optional[int]):
    """Locate a single element, re-resolving from selector text on every call.

    Honors ``session.active_frame`` so element ops work inside a switched-to iframe.
    """
    target = _searcher(session)
    wait = 0 if timeout is None else timeout
    try:
        if by == "auto":
            by = "xpath" if selector.lstrip().startswith(("/", "(")) else "css"
        if by in ("css", "xpath"):
            element = await target.query(selector, timeout=wait, raise_exc=True)
        elif by == "text":
            element = await target.find(text=selector, timeout=wait, raise_exc=True)
        else:
            element = await target.find(
                **{by: selector}, timeout=wait, raise_exc=True  # type: ignore[arg-type]
            )
    except Exception as exc:  # noqa: BLE001
        raise ElementNotFound(f"No element for {by}={selector!r}: {exc}") from exc
    if element is None:
        raise ElementNotFound(f"No element for {by}={selector!r}")
    return element


async def _resolve_all(session: Session, selector: str, by: str):
    """Locate every matching element (frame-aware)."""
    target = _searcher(session)
    if by == "auto":
        by = "xpath" if selector.lstrip().startswith(("/", "(")) else "css"
    if by in ("css", "xpath"):
        elements = await target.query(selector, find_all=True, raise_exc=False)
    else:
        elements = await target.find(
            **{by: selector}, find_all=True, raise_exc=False  # type: ignore[arg-type]
        )
    return elements or []


async def _cdp(tab: Any, method: str, params: Optional[dict[str, Any]] = None) -> Any:
    """Send a raw CDP command through pydoll's connection (internal use only)."""
    command: dict[str, Any] = {"method": method, "params": params or {}}
    return await tab._connection_handler.execute_command(command)


async def _element_center(element: Any) -> tuple[float, float]:
    """Return the viewport-space center (x, y) of an element via its bounds."""
    box = await element.get_bounds_using_js()
    x = box["x"] + box["width"] / 2
    y = box["y"] + box["height"] / 2
    return x, y
