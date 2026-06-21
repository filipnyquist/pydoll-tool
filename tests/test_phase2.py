"""Phase 2 capabilities: input, elements, network, emulation, storage, dialogs, frames."""

import os
import pathlib
import tempfile

from pydoll_tools.core import operations as ops
from pydoll_tools.core.registry import REGISTRY, all_groups, filter_specs

FIXTURE_URL = (pathlib.Path(__file__).parent / "fixture.html").resolve().as_uri()


# ------------------------------------------------------------------------ registry
def test_registry_groups_and_uniqueness():
    names = [t.name for t in REGISTRY]
    assert len(names) == len(set(names)), "duplicate tool names"
    assert len(REGISTRY) >= 80
    assert {"input", "network", "emulation", "storage"} <= set(all_groups())
    core_only = filter_specs(groups=["core"])
    assert core_only and all(t.group == "core" for t in core_only)


# --------------------------------------------------------------------------- input
async def test_hotkey_and_type(manager):
    await ops.navigate(manager, FIXTURE_URL)
    await ops.click(manager, "#text")
    await ops.type_text(manager, "#text", "hello")
    res = await ops.hotkey(manager, ["control", "a"])
    assert res["ok"]
    state = await ops.element_state(manager, "#text")
    assert state["ok"] and state["visible"] and state["enabled"]
    assert state["bounds"] and state["bounds"]["width"] > 0


async def test_hover_uses_bounds(manager):
    await ops.navigate(manager, FIXTURE_URL)
    res = await ops.hover(manager, "#title")
    assert res["ok"] and res["x"] > 0


# ------------------------------------------------------------------------ elements
async def test_upload_and_traversal(manager):
    await ops.navigate(manager, FIXTURE_URL)
    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as fh:
        fh.write(b"data")
        path = fh.name
    try:
        up = await ops.upload_file(manager, "#file", files=[path])
        assert up["ok"]
        count = await ops.execute_js(
            manager, "return document.querySelector('#file').files.length"
        )
        assert count["ok"] and count["result"] == 1
    finally:
        os.unlink(path)
    kids = await ops.get_children(manager, "#parent")
    assert kids["ok"] and kids["count"] == 2


# ------------------------------------------------------------------------- network
async def test_network_capture_and_body(manager):
    await ops.enable_network_capture(manager)
    await ops.navigate(manager, FIXTURE_URL)
    logs = await ops.get_network_logs(manager)
    assert logs["ok"] and logs["count"] >= 1
    rid = next((r["request_id"] for r in logs["requests"] if r["request_id"]), None)
    assert rid is not None
    body = await ops.get_response_body(manager, request_id=rid)
    assert body["ok"]


async def test_request_blocking_roundtrip(manager):
    on = await ops.set_request_blocking(manager, patterns=["*.png"])
    assert on["ok"] and on["blocking"] == ["*.png"]
    off = await ops.set_request_blocking(manager, patterns=[], enable=False)
    assert off["ok"] and off["blocking"] == []


# ----------------------------------------------------------------------- emulation
async def test_viewport_and_offline(manager):
    await ops.navigate(manager, FIXTURE_URL)
    vp = await ops.set_viewport(manager, width=400, height=600)
    assert vp["ok"]
    width = await ops.execute_js(manager, "return window.innerWidth")
    assert width["ok"] and width["result"] == 400

    await ops.set_offline(manager, offline=True)
    failed = await ops.navigate(manager, "https://example.com", timeout=10)
    assert failed["ok"] is False
    await ops.set_offline(manager, offline=False)


async def test_geolocation_override(manager):
    await ops.navigate(manager, FIXTURE_URL)
    await ops.grant_permissions(manager, permissions=["geolocation"])
    res = await ops.set_geolocation(manager, latitude=48.8, longitude=2.3)
    assert res["ok"]


# ------------------------------------------------------------------------- storage
async def test_local_storage_roundtrip(manager):
    await ops.navigate(manager, FIXTURE_URL)
    await ops.local_storage_set(manager, key="k", value="v")
    got = await ops.local_storage_get(manager, key="k")
    assert got["ok"] and got["value"] == "v"
    dump = await ops.local_storage_get(manager)
    assert dump["ok"] and dump["value"].get("k") == "v"


# ------------------------------------------------------------------------- dialogs
async def test_dialog_autohandle(manager):
    await ops.navigate(manager, FIXTURE_URL)
    res = await ops.set_dialog_handler(manager, accept=True)
    assert res["ok"]
    # If the handler weren't installed, clicking would block on the alert.
    clicked = await ops.click(manager, "#alertbtn")
    assert clicked["ok"]


# -------------------------------------------------------------------------- frames
async def test_iframe_switch(manager):
    await ops.navigate(manager, FIXTURE_URL)
    sw = await ops.switch_to_frame(manager, "#frame")
    assert sw["ok"]
    inner = await ops.get_text(manager, selector="#inner")
    assert inner["ok"] and "inside frame" in inner["text"]
    await ops.switch_to_main_frame(manager)
