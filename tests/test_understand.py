"""AI-friendly understanding: structured extract + page snapshots + find/act by text."""

import pathlib

from pydoll_tools.core import operations as ops

FIXTURE_URL = (pathlib.Path(__file__).parent / "fixture.html").resolve().as_uri()


async def test_extract_structured_single(manager):
    await ops.navigate(manager, FIXTURE_URL)
    res = await ops.extract_structured(
        manager,
        fields=[
            {"name": "title", "selector": "#title"},
            {"name": "link", "selector": "#link", "attribute": "href"},
        ],
    )
    assert res["ok"], res
    assert res["data"]["title"] == "Fixture Page"
    assert res["data"]["link"].startswith("http")


async def test_extract_structured_many_with_transform(manager):
    await ops.navigate(manager, FIXTURE_URL)
    res = await ops.extract_structured(
        manager,
        fields=[
            {"name": "name", "selector": ".name"},
            {"name": "price", "selector": ".price", "transform": "float"},
        ],
        scope=".card",
        many=True,
    )
    assert res["ok"] and res["count"] == 2
    assert res["items"][0]["name"] == "Widget"
    assert res["items"][0]["price"] == 9.99  # transformed to float


async def test_interactive_elements(manager):
    await ops.navigate(manager, FIXTURE_URL)
    res = await ops.get_interactive_elements(manager)
    assert res["ok"] and res["count"] >= 4
    labels = {e["label"] for e in res["elements"]}
    assert any("Submit Order" in (label or "") for label in labels)
    # every element carries a usable selector
    assert all(e["selector"] for e in res["elements"])


async def test_describe_page(manager):
    await ops.navigate(manager, FIXTURE_URL)
    res = await ops.describe_page(manager)
    assert res["ok"]
    assert res["title"] == "Fixture"  # document.title
    levels = [h["level"] for h in res["headings"]]
    assert 1 in levels and 2 in levels
    assert res["counts"]["buttons"] >= 2


async def test_read_page(manager):
    await ops.navigate(manager, FIXTURE_URL)
    res = await ops.read_page(manager)
    assert res["ok"] and "Widget" in res["text"]


async def test_find_and_click_by_text(manager):
    await ops.navigate(manager, FIXTURE_URL)
    found = await ops.find_by_text(manager, text="Submit Order")
    assert found["ok"] and found["found"]
    assert found["selector"].startswith("[data-pydoll-id")
    clicked = await ops.click_by_text(manager, text="Submit Order")
    assert clicked["ok"] and clicked["clicked"]


async def test_type_by_text(manager):
    await ops.navigate(manager, FIXTURE_URL)
    res = await ops.type_by_text(manager, label="Your name", text="Ada")
    assert res["ok"] and res["typed"]
    val = await ops.execute_js(manager, "return document.querySelector('#text').value")
    assert val["result"] == "Ada"
