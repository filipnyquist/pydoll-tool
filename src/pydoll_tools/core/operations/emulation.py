"""Device/network emulation, window control and permissions."""

from __future__ import annotations

from typing import Any, Optional

from pydoll.protocol.browser.types import PermissionType

from .._helpers import _cdp
from ..errors import OperationError, ok, safe_op
from ..session import SessionManager


# ------------------------------------------------------------------------- emulation
@safe_op
async def set_geolocation(
    mgr: SessionManager,
    latitude: float,
    longitude: float,
    accuracy: float = 100.0,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    await _cdp(
        session.active_tab,
        "Emulation.setGeolocationOverride",
        {"latitude": latitude, "longitude": longitude, "accuracy": accuracy},
    )
    return ok(latitude=latitude, longitude=longitude)


@safe_op
async def set_timezone(
    mgr: SessionManager, timezone: str, session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    await _cdp(session.active_tab, "Emulation.setTimezoneOverride", {"timezoneId": timezone})
    return ok(timezone=timezone)


@safe_op
async def set_viewport(
    mgr: SessionManager,
    width: int,
    height: int,
    device_scale: float = 1.0,
    mobile: bool = False,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    await _cdp(
        session.active_tab,
        "Emulation.setDeviceMetricsOverride",
        {"width": width, "height": height, "deviceScaleFactor": device_scale, "mobile": mobile},
    )
    return ok(width=width, height=height)


@safe_op
async def set_offline(
    mgr: SessionManager, offline: bool = True, session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    await session.active_tab.enable_network_events()
    await _cdp(
        session.active_tab,
        "Network.emulateNetworkConditions",
        {"offline": offline, "latency": 0, "downloadThroughput": -1, "uploadThroughput": -1},
    )
    return ok(offline=offline)


@safe_op
async def set_network_throttle(
    mgr: SessionManager,
    download_kbps: float,
    upload_kbps: float,
    latency_ms: float = 0.0,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    """Throttle the connection. Throughputs are in kilobits/sec (0 = unlimited)."""
    session = await mgr.get(session_id)
    await session.active_tab.enable_network_events()
    down = -1 if download_kbps <= 0 else download_kbps * 1000 / 8
    up = -1 if upload_kbps <= 0 else upload_kbps * 1000 / 8
    await _cdp(
        session.active_tab,
        "Network.emulateNetworkConditions",
        {
            "offline": False,
            "latency": latency_ms,
            "downloadThroughput": down,
            "uploadThroughput": up,
        },
    )
    return ok(download_kbps=download_kbps, upload_kbps=upload_kbps, latency_ms=latency_ms)


@safe_op
async def set_user_agent(
    mgr: SessionManager, user_agent: str, session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    await _cdp(
        session.active_tab, "Network.setUserAgentOverride", {"userAgent": user_agent}
    )
    return ok(user_agent=user_agent)


# ---------------------------------------------------------------------------- window
@safe_op
async def set_window_size(
    mgr: SessionManager, width: int, height: int, session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    await session.browser.set_window_bounds({"width": width, "height": height})
    return ok(width=width, height=height)


@safe_op
async def set_window_position(
    mgr: SessionManager, x: int, y: int, session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    await session.browser.set_window_bounds({"left": x, "top": y})
    return ok(x=x, y=y)


@safe_op
async def maximize_window(mgr: SessionManager, session_id: Optional[str] = None) -> dict[str, Any]:
    session = await mgr.get(session_id)
    await session.browser.set_window_maximized()
    return ok()


@safe_op
async def minimize_window(mgr: SessionManager, session_id: Optional[str] = None) -> dict[str, Any]:
    session = await mgr.get(session_id)
    await session.browser.set_window_minimized()
    return ok()


# ----------------------------------------------------------------------- permissions
@safe_op
async def grant_permissions(
    mgr: SessionManager,
    permissions: list[str],
    origin: Optional[str] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    """Grant browser permissions (e.g. ['geolocation', 'clipboard_read_write'])."""
    session = await mgr.get(session_id)
    try:
        perms = [getattr(PermissionType, p.strip().upper()) for p in permissions]
    except AttributeError as exc:
        raise OperationError(f"Unknown permission in {permissions}") from exc
    await session.browser.grant_permissions(perms, origin=origin)
    return ok(granted=permissions)


@safe_op
async def reset_permissions(
    mgr: SessionManager, session_id: Optional[str] = None
) -> dict[str, Any]:
    session = await mgr.get(session_id)
    await session.browser.reset_permissions()
    return ok()
