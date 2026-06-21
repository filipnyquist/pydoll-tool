"""Stealth / anti-detection and human-like behavior operations."""

from __future__ import annotations

import random
from typing import Any, Optional

from .._helpers import _cdp
from ..errors import ok, safe_op
from ..session import Session, SessionManager
from ..stealth_scripts import DEVICE_PROFILES, EVASION_BUNDLE, fingerprint_script


async def _inject_on_new_document(session: Session, source: str) -> None:
    await _cdp(session.active_tab, "Page.enable")
    await _cdp(
        session.active_tab, "Page.addScriptToEvaluateOnNewDocument", {"source": source}
    )


@safe_op
async def apply_stealth(mgr: SessionManager, session_id: Optional[str] = None) -> dict[str, Any]:
    """Inject the anti-detection bundle (persists across navigations)."""
    session = await mgr.get(session_id)
    async with session.lock:
        await _inject_on_new_document(session, EVASION_BUNDLE)
        await session.active_tab.execute_script(EVASION_BUNDLE)
        session.stealth_applied = True
    return ok(applied=True)


async def _apply_fingerprint(session: Session, profile: dict[str, Any]) -> None:
    tab = session.active_tab
    # User-Agent + Client Hints
    ua = profile.get("user_agent")
    if ua:
        metadata = None
        if profile.get("ua_brands"):
            metadata = {
                "brands": profile["ua_brands"],
                "fullVersionList": profile["ua_brands"],
                "platform": profile.get("ua_platform", ""),
                "platformVersion": "",
                "architecture": "x86" if not profile.get("mobile") else "",
                "model": "",
                "mobile": bool(profile.get("mobile")),
            }
        params: dict[str, Any] = {"userAgent": ua}
        if profile.get("languages"):
            params["acceptLanguage"] = ",".join(profile["languages"])
        if profile.get("platform"):
            params["platform"] = profile["platform"]
        if metadata:
            params["userAgentMetadata"] = metadata
        await _cdp(tab, "Network.setUserAgentOverride", params)
    # Timezone / locale
    if profile.get("timezone"):
        await _cdp(tab, "Emulation.setTimezoneOverride", {"timezoneId": profile["timezone"]})
    if profile.get("locale"):
        try:
            await _cdp(tab, "Emulation.setLocaleOverride", {"locale": profile["locale"]})
        except Exception:  # noqa: BLE001 - not all builds support locale override
            pass
    # JS-visible navigator + WebGL props, on every new document and current one
    script = fingerprint_script(profile)
    await _inject_on_new_document(session, script)
    await tab.execute_script(script)


@safe_op
async def set_fingerprint(
    mgr: SessionManager,
    user_agent: Optional[str] = None,
    platform: Optional[str] = None,
    languages: Optional[list[str]] = None,
    timezone: Optional[str] = None,
    locale: Optional[str] = None,
    hardware_concurrency: Optional[int] = None,
    device_memory: Optional[int] = None,
    webgl_vendor: Optional[str] = None,
    webgl_renderer: Optional[str] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    """Apply one coherent browser identity (UA, platform, languages, timezone, WebGL)."""
    session = await mgr.get(session_id)
    profile = {
        "user_agent": user_agent,
        "platform": platform,
        "languages": languages,
        "timezone": timezone,
        "locale": locale,
        "hardware_concurrency": hardware_concurrency,
        "device_memory": device_memory,
        "webgl_vendor": webgl_vendor,
        "webgl_renderer": webgl_renderer,
    }
    async with session.lock:
        await _apply_fingerprint(session, profile)
    return ok(applied=True)


@safe_op
async def use_random_fingerprint(
    mgr: SessionManager, device_type: Optional[str] = None, session_id: Optional[str] = None
) -> dict[str, Any]:
    """Pick a realistic device profile (optionally 'desktop'/'mobile') and apply it."""
    session = await mgr.get(session_id)
    pool = DEVICE_PROFILES
    if device_type:
        pool = [p for p in DEVICE_PROFILES if p["device_type"] == device_type] or DEVICE_PROFILES
    profile = random.choice(pool)
    async with session.lock:
        await _apply_fingerprint(session, profile)
        vp = profile.get("viewport")
        if vp:
            await _cdp(
                session.active_tab,
                "Emulation.setDeviceMetricsOverride",
                {
                    "width": vp["width"],
                    "height": vp["height"],
                    "deviceScaleFactor": 1,
                    "mobile": bool(profile.get("mobile")),
                },
            )
    return ok(profile=profile["name"], device_type=profile["device_type"])


@safe_op
async def set_humanize(
    mgr: SessionManager, enabled: bool = True, session_id: Optional[str] = None
) -> dict[str, Any]:
    """Toggle human-like timing for clicks/typing/mouse in this session."""
    session = await mgr.get(session_id)
    session.humanize = enabled
    return ok(humanize=enabled)
