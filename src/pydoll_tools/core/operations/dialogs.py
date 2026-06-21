"""JavaScript dialog (alert/confirm/prompt) handling."""

from __future__ import annotations

from typing import Any, Optional

from pydoll.protocol.page.events import PageEvent

from ..errors import ok, safe_op
from ..session import Session, SessionManager


async def _install_dialog_handler(session: Session) -> None:
    if session.dialog_policy is None:
        return
    tab = session.active_tab

    async def _on_dialog(_event: dict[str, Any]) -> None:
        policy = session.dialog_policy or {}
        if await tab.has_dialog():
            await tab.handle_dialog(
                accept=policy.get("accept", True), prompt_text=policy.get("prompt_text")
            )

    await tab.enable_page_events()
    await tab.on(PageEvent.JAVASCRIPT_DIALOG_OPENING, _on_dialog)


@safe_op
async def set_dialog_handler(
    mgr: SessionManager,
    accept: bool = True,
    prompt_text: Optional[str] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    """Auto-answer future dialogs: accept/dismiss, with optional prompt text."""
    session = await mgr.get(session_id)
    async with session.lock:
        session.dialog_policy = {"accept": accept, "prompt_text": prompt_text}
        await _install_dialog_handler(session)
    return ok(accept=accept)


@safe_op
async def get_dialog(mgr: SessionManager, session_id: Optional[str] = None) -> dict[str, Any]:
    session = await mgr.get(session_id)
    present = await session.active_tab.has_dialog()
    message = await session.active_tab.get_dialog_message() if present else None
    return ok(present=present, message=message)


@safe_op
async def answer_dialog(
    mgr: SessionManager,
    accept: bool = True,
    prompt_text: Optional[str] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    """Answer a dialog that is currently open."""
    session = await mgr.get(session_id)
    if not await session.active_tab.has_dialog():
        return ok(handled=False)
    await session.active_tab.handle_dialog(accept=accept, prompt_text=prompt_text)
    return ok(handled=True)
