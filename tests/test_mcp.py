"""MCP server roundtrip via an in-memory client session."""

import json

from mcp.shared.memory import create_connected_server_and_client_session

from pydoll_tools.config import BrowserConfig
from pydoll_tools.core.session import SessionManager
from pydoll_tools.mcp.server import build_server


async def test_list_and_call_tools():
    mgr = SessionManager(BrowserConfig(headless=True))
    mcp = build_server(mgr)
    try:
        async with create_connected_server_and_client_session(mcp._mcp_server) as client:
            listed = await client.list_tools()
            names = {t.name for t in listed.tools}
            assert {"navigate", "get_text", "screenshot"} <= names

            nav = await client.call_tool("navigate", {"url": "https://example.com"})
            payload = json.loads(nav.content[0].text)
            assert payload["ok"] and "example.com" in payload["url"]

            text = await client.call_tool("get_text", {})
            assert "Example Domain" in json.loads(text.content[0].text)["text"]
    finally:
        await mgr.close_all()
