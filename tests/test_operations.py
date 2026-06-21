"""Core operations against a real headless Chrome."""

import base64

from pydoll_tools.core import operations as ops

URL = "https://example.com"


async def test_navigate_and_extract(manager):
    res = await ops.navigate(manager, URL)
    assert res["ok"], res
    assert "example.com" in res["url"]
    assert "Example" in res["title"]

    text = await ops.get_text(manager)
    assert text["ok"]
    assert "Example Domain" in text["text"]

    h1 = await ops.get_text(manager, selector="h1")
    assert h1["ok"] and "Example Domain" in h1["text"]


async def test_find_click_and_attribute(manager):
    await ops.navigate(manager, URL)
    found = await ops.find_element(manager, "a")
    assert found["ok"] and found["found"]

    href = await ops.get_attribute(manager, "a", name="href")
    assert href["ok"] and href["value"].startswith("http")


async def test_execute_js(manager):
    await ops.navigate(manager, URL)
    res = await ops.execute_js(manager, "return 6 * 7")
    assert res["ok"] and res["result"] == 42


async def test_screenshot_is_base64_png(manager):
    await ops.navigate(manager, URL)
    res = await ops.screenshot(manager)
    assert res["ok"] and res["format"] == "jpeg"
    raw = base64.b64decode(res["base64"])
    assert raw[:2] == b"\xff\xd8"  # JPEG magic

    png = await ops.screenshot(manager, path="/tmp/pydoll_shot.png")
    assert png["ok"] and png["format"] == "png"
    assert base64.b64decode(png["base64"])[:8] == b"\x89PNG\r\n\x1a\n"


async def test_query_all(manager):
    await ops.navigate(manager, URL)
    res = await ops.query_all(manager, "a", attribute="href")
    assert res["ok"] and res["count"] >= 1


async def test_error_envelope_on_missing_element(manager):
    await ops.navigate(manager, URL)
    res = await ops.click(manager, "#definitely-not-here", timeout=1)
    assert res["ok"] is False
    assert res["error"]["code"] == "element_not_found"


async def test_session_lifecycle(manager):
    created = await ops.create_session(manager, session_id="alt")
    assert created["ok"] and created["session_id"] == "alt"
    listed = await ops.list_sessions(manager)
    assert "alt" in listed["sessions"]
    closed = await ops.close_session(manager, "alt")
    assert closed["ok"] and closed["closed"]
