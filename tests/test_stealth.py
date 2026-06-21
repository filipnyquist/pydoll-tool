"""Stealth / anti-detection and humanize."""

import pathlib

from pydoll_tools.config import BrowserConfig
from pydoll_tools.core import operations as ops
from pydoll_tools.core.session import SessionManager

FIXTURE_URL = (pathlib.Path(__file__).parent / "fixture.html").resolve().as_uri()


async def _eval(manager, expr):
    res = await ops.execute_js(manager, f"return {expr}")
    assert res["ok"], res
    return res["result"]


async def test_stealth_bootstrap_hides_webdriver(manager):
    # manager has stealth on by default -> bundle injected at session create.
    await ops.navigate(manager, FIXTURE_URL)
    assert await _eval(manager, "navigator.webdriver") in (None, False)
    assert await _eval(manager, "navigator.plugins.length") >= 1
    assert await _eval(manager, "typeof window.chrome") == "object"


async def test_apply_stealth_idempotent(manager):
    await ops.navigate(manager, FIXTURE_URL)
    res = await ops.apply_stealth(manager)
    assert res["ok"] and res["applied"]


async def test_set_fingerprint_changes_navigator(manager):
    await ops.navigate(manager, FIXTURE_URL)
    res = await ops.set_fingerprint(
        manager, platform="Win32", languages=["fr-FR", "fr"], webgl_vendor="ACME GL"
    )
    assert res["ok"]
    await ops.reload(manager)
    assert await _eval(manager, "navigator.platform") == "Win32"
    assert await _eval(manager, "navigator.languages.join(',')") == "fr-FR,fr"


async def test_random_fingerprint_applies(manager):
    await ops.navigate(manager, FIXTURE_URL)
    res = await ops.use_random_fingerprint(manager, device_type="desktop")
    assert res["ok"] and res["device_type"] == "desktop"
    assert res["profile"]


async def test_humanize_default_on():
    mgr = SessionManager(BrowserConfig(headless=True))  # humanize defaults True
    try:
        session = await mgr.get()
        assert session.humanize is True
        toggled = await ops.set_humanize(mgr, enabled=False)
        assert toggled["ok"] and toggled["humanize"] is False
        assert (await mgr.get()).humanize is False
    finally:
        await mgr.close_all()
