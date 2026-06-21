"""LangChain adapter: schema correctness and live invocation."""

import json

from pydoll_tools.config import BrowserConfig
from pydoll_tools.langchain import aclose_tools, get_tools


def test_tools_have_schemas():
    tools = get_tools(config=BrowserConfig(headless=True))
    names = {t.name for t in tools}
    assert {"navigate", "get_text", "screenshot"} <= names
    navigate = next(t for t in tools if t.name == "navigate")
    schema = navigate.args_schema.model_json_schema()
    assert "url" in schema["properties"]
    assert schema["required"] == ["url"]


def test_filtering():
    tools = get_tools(include=["navigate", "get_text"], config=BrowserConfig(headless=True))
    assert {t.name for t in tools} == {"navigate", "get_text"}


async def test_async_invoke_drives_browser():
    tools = get_tools(config=BrowserConfig(headless=True))
    navigate = next(t for t in tools if t.name == "navigate")
    get_text = next(t for t in tools if t.name == "get_text")
    try:
        nav = json.loads(await navigate.ainvoke({"url": "https://example.com"}))
        assert nav["ok"]
        text = json.loads(await get_text.ainvoke({}))
        assert text["ok"] and "Example Domain" in text["text"]
    finally:
        await aclose_tools(tools)
