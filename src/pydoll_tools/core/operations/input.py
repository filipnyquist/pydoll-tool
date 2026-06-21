"""Low-level mouse and keyboard control."""

from __future__ import annotations

from typing import Any, Optional

from pydoll.constants import Key
from pydoll.protocol.input.types import KeyModifier, MouseButton

from .._helpers import _element_center, _human_pause, _resolve
from ..errors import OperationError, ok, safe_op
from ..session import SessionManager


def _key(name: str) -> Key:
    try:
        return getattr(Key, name.strip().upper())
    except AttributeError as exc:
        raise OperationError(f"Unknown key {name!r}") from exc


def _modifiers(names: Optional[list[str]]) -> Optional[int]:
    if not names:
        return None
    total = 0
    for n in names:
        try:
            total |= int(getattr(KeyModifier, n.strip().upper()))
        except AttributeError as exc:
            raise OperationError(f"Unknown modifier {n!r}") from exc
    return total


def _button(name: str) -> MouseButton:
    try:
        return MouseButton(name.strip().lower())
    except ValueError as exc:
        raise OperationError(f"Unknown mouse button {name!r}") from exc


# ------------------------------------------------------------------------------ mouse
@safe_op
async def mouse_move(
    mgr: SessionManager, x: float, y: float, session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        await session.active_tab.mouse.move(x, y, humanize=session.humanize)
    return ok()


@safe_op
async def mouse_click(
    mgr: SessionManager,
    x: float,
    y: float,
    button: str = "left",
    clicks: int = 1,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        await _human_pause(session)
        await session.active_tab.mouse.click(
            x, y, button=_button(button), click_count=clicks, humanize=session.humanize
        )
    return ok()


@safe_op
async def mouse_drag(
    mgr: SessionManager,
    start_x: float,
    start_y: float,
    end_x: float,
    end_y: float,
    humanize: bool = False,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        await session.active_tab.mouse.drag(
            start_x, start_y, end_x, end_y, humanize=humanize or session.humanize
        )
    return ok()


@safe_op
async def hover(
    mgr: SessionManager,
    selector: str,
    by: str = "auto",
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    timeout = mgr.config.default_timeout if timeout is None else timeout
    async with session.lock:
        element = await _resolve(session, selector, by, timeout)
        x, y = await _element_center(element)
        await session.active_tab.mouse.move(x, y)
    return ok(x=x, y=y)


@safe_op
async def double_click(
    mgr: SessionManager,
    selector: str,
    by: str = "auto",
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    timeout = mgr.config.default_timeout if timeout is None else timeout
    async with session.lock:
        element = await _resolve(session, selector, by, timeout)
        x, y = await _element_center(element)
        await session.active_tab.mouse.double_click(x, y)
    return ok()


@safe_op
async def right_click(
    mgr: SessionManager,
    selector: str,
    by: str = "auto",
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    timeout = mgr.config.default_timeout if timeout is None else timeout
    async with session.lock:
        element = await _resolve(session, selector, by, timeout)
        x, y = await _element_center(element)
        await session.active_tab.mouse.click(x, y, button=MouseButton.RIGHT)
    return ok()


# --------------------------------------------------------------------------- keyboard
@safe_op
async def key_press(
    mgr: SessionManager,
    key: str,
    modifiers: Optional[list[str]] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    async with session.lock:
        await session.active_tab.keyboard.press(_key(key), modifiers=_modifiers(modifiers))
    return ok()


@safe_op
async def hotkey(
    mgr: SessionManager, keys: list[str], session_id: Optional[str] = None
) -> dict[str, Any]:
    """Press a key combination, e.g. ['control', 'a'] or ['control', 'shift', 't']."""
    session = await mgr.get(session_id)
    if not 2 <= len(keys) <= 3:
        raise OperationError("hotkey expects 2 or 3 keys")
    enums = [_key(k) for k in keys]
    async with session.lock:
        await session.active_tab.keyboard.hotkey(*enums)
    return ok()


@safe_op
async def press_key_in_element(
    mgr: SessionManager,
    selector: str,
    key: str,
    by: str = "auto",
    modifiers: Optional[list[str]] = None,
    timeout: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    timeout = mgr.config.default_timeout if timeout is None else timeout
    async with session.lock:
        element = await _resolve(session, selector, by, timeout)
        await element.press_keyboard_key(_key(key), modifiers=_modifiers(modifiers))
    return ok()
