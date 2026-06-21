"""Expose the registry as LangChain ``StructuredTool`` objects for LangGraph/LangChain."""

from __future__ import annotations

import asyncio
import json
from typing import Any

from langchain_core.tools import StructuredTool

from ..config import BrowserConfig
from ..core.registry import ToolSpec, filter_specs
from ..core.session import SessionManager


def _make_tool(spec: ToolSpec, mgr: SessionManager) -> StructuredTool:
    async def _arun(**kwargs: Any) -> str:
        result = await spec.func(mgr, **kwargs)
        return json.dumps(result, default=str)

    def _run(**kwargs: Any) -> str:
        # Sync entry point for non-async agents; pydoll itself is async.
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(_arun(**kwargs))
        raise RuntimeError(
            f"{spec.name} must be called via the async interface (ainvoke) inside an event loop."
        )

    return StructuredTool.from_function(
        func=_run,
        coroutine=_arun,
        name=spec.name,
        description=spec.description,
        args_schema=spec.args_schema,
    )


def get_tools(
    session_manager: SessionManager | None = None,
    *,
    config: BrowserConfig | None = None,
    groups: list[str] | None = None,
    include: list[str] | None = None,
    exclude: list[str] | None = None,
) -> list[StructuredTool]:
    """Build LangChain tools sharing one :class:`SessionManager`.

    Every tool in the returned list shares the same manager, so browser state persists
    across an agent's steps. Pass your own ``session_manager`` to share state with other
    code (e.g. the MCP server), or ``config`` to customise the auto-created one.

    Narrow the surface with ``groups`` (e.g. ``["core", "input"]``), ``include`` or
    ``exclude`` — the full set is ~80 tools.

    Example::

        from langgraph.prebuilt import create_react_agent
        from pydoll_tools.langchain import get_tools

        agent = create_react_agent("anthropic:claude-sonnet-4-6", tools=get_tools())
    """
    mgr = session_manager or SessionManager(config)
    tools = [_make_tool(spec, mgr) for spec in filter_specs(include, exclude, groups)]
    # Stash the manager so callers can reach it for cleanup.
    for tool in tools:
        tool.metadata = {**(tool.metadata or {}), "session_manager": mgr}
    return tools


async def aclose_tools(tools: list[StructuredTool]) -> None:
    """Close every browser session backing the given tools."""
    managers = {
        id(t.metadata["session_manager"]): t.metadata["session_manager"]
        for t in tools
        if t.metadata and "session_manager" in t.metadata
    }
    for mgr in managers.values():
        await mgr.close_all()
