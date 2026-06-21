"""Network control: capture, response bodies, request blocking, headers, auth."""

from __future__ import annotations

import fnmatch
from typing import Any, Optional

from pydoll.protocol.fetch.events import FetchEvent
from pydoll.protocol.fetch.types import AuthChallengeResponseType
from pydoll.protocol.network.types import ErrorReason

from .._helpers import _cdp
from ..errors import ok, safe_op
from ..session import Session, SessionManager


def _request_summary(entry: dict[str, Any]) -> dict[str, Any]:
    params = entry.get("params", entry)
    req = params.get("request", {})
    return {
        "request_id": params.get("requestId"),
        "url": req.get("url"),
        "method": req.get("method"),
        "type": params.get("type"),
    }


async def _install_fetch_handler(session: Session) -> None:
    """Install a single Fetch.requestPaused/authRequired handler (idempotent)."""
    if session.fetch_handler_installed:
        return
    tab = session.active_tab

    async def _on_paused(event: dict[str, Any]) -> None:
        params = event.get("params", {})
        request_id = params.get("requestId")
        url = params.get("request", {}).get("url", "")
        if request_id is None:
            return
        if any(fnmatch.fnmatch(url, pat) for pat in session.block_rules):
            await tab.fail_request(request_id, ErrorReason.BLOCKED_BY_CLIENT)
        else:
            await tab.continue_request(request_id)

    async def _on_auth(event: dict[str, Any]) -> None:
        request_id = event.get("params", {}).get("requestId")
        if request_id is None:
            return
        if session.http_auth:
            await tab.continue_with_auth(
                request_id,
                AuthChallengeResponseType.PROVIDE_CREDENTIALS,
                proxy_username=session.http_auth.get("username"),
                proxy_password=session.http_auth.get("password"),
            )
        else:
            await tab.continue_with_auth(request_id, AuthChallengeResponseType.DEFAULT)

    await tab.enable_fetch_events(handle_auth=True)
    await tab.on(FetchEvent.REQUEST_PAUSED, _on_paused)
    await tab.on(FetchEvent.AUTH_REQUIRED, _on_auth)
    session.fetch_handler_installed = True


@safe_op
async def enable_network_capture(
    mgr: SessionManager, session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    await session.active_tab.enable_network_events()
    session.network_capture = True
    return ok(enabled=True)


@safe_op
async def disable_network_capture(
    mgr: SessionManager, session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    await session.active_tab.disable_network_events()
    session.network_capture = False
    return ok(enabled=False)


@safe_op
async def get_network_logs(
    mgr: SessionManager, url_filter: Optional[str] = None, session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    logs = await session.active_tab.get_network_logs(filter=url_filter)
    summary = [_request_summary(dict(entry)) for entry in logs]
    return ok(count=len(summary), requests=summary)


@safe_op
async def get_response_body(
    mgr: SessionManager, request_id: str, session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    body = await session.active_tab.get_network_response_body(request_id)
    return ok(body=body)


@safe_op
async def set_request_blocking(
    mgr: SessionManager,
    patterns: list[str],
    enable: bool = True,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    """Block requests whose URL matches any fnmatch pattern (e.g. '*.png', '*ads*')."""
    session = await mgr.get(session_id)
    async with session.lock:
        if enable:
            await _install_fetch_handler(session)
            session.block_rules = list(patterns)
        else:
            session.block_rules = []
    return ok(blocking=session.block_rules)


@safe_op
async def set_extra_headers(
    mgr: SessionManager, headers: dict[str, str], session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    await session.active_tab.enable_network_events()
    await _cdp(session.active_tab, "Network.setExtraHTTPHeaders", {"headers": headers})
    return ok(headers=headers)


@safe_op
async def set_cloudflare_autosolve(
    mgr: SessionManager, enable: bool = True, session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    if enable:
        await session.active_tab.enable_auto_solve_cloudflare_captcha()
    else:
        await session.active_tab.disable_auto_solve_cloudflare_captcha()
    return ok(enabled=enable)


@safe_op
async def set_http_auth(
    mgr: SessionManager,
    username: str,
    password: str,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    """Answer HTTP basic / proxy auth challenges automatically."""
    session = await mgr.get(session_id)
    async with session.lock:
        session.http_auth = {"username": username, "password": password}
        await _install_fetch_handler(session)
    return ok(configured=True)
