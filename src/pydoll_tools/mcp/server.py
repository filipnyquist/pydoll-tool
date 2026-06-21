"""MCP server adapter. Registers every registry tool on a FastMCP instance."""

from __future__ import annotations

import argparse
import inspect
import os
from typing import Any

from mcp.server.fastmcp import FastMCP
from pydantic_core import PydanticUndefined

from ..config import BrowserConfig
from ..core.registry import all_groups, filter_specs, ToolSpec
from ..core.session import SessionManager

# One manager for the whole server process; torn down on exit.
_manager = SessionManager(BrowserConfig())


def _register(mcp: FastMCP, spec: ToolSpec, mgr: SessionManager) -> None:
    """Register one tool, expanding the spec's pydantic fields into real parameters.

    FastMCP builds the input schema by introspecting the handler's signature, so we
    synthesize a signature/annotations from the schema fields rather than passing the
    model as a single nested parameter.
    """

    async def _handler(**kwargs: Any) -> dict[str, Any]:
        return await spec.func(mgr, **kwargs)

    params = []
    annotations: dict[str, Any] = {}
    for field_name, field in spec.args_schema.model_fields.items():
        default = inspect.Parameter.empty
        if field.default is not PydanticUndefined:
            default = field.default
        elif field.default_factory is not None:
            default = field.default_factory()  # type: ignore[call-arg]
        params.append(
            inspect.Parameter(
                field_name,
                inspect.Parameter.KEYWORD_ONLY,
                default=default,
                annotation=field.annotation,
            )
        )
        annotations[field_name] = field.annotation
    annotations["return"] = dict
    _handler.__name__ = spec.name
    _handler.__doc__ = spec.description
    _handler.__signature__ = inspect.Signature(params)  # type: ignore[attr-defined]
    _handler.__annotations__ = annotations
    mcp.tool(name=spec.name, description=spec.description)(_handler)


def build_server(
    mgr: SessionManager | None = None, groups: list[str] | None = None
) -> FastMCP:
    """Construct a FastMCP server. ``groups`` limits which tool groups are exposed."""
    mgr = mgr or _manager
    mcp = FastMCP("pydoll-tools")
    for spec in filter_specs(groups=groups):
        _register(mcp, spec, mgr)
    return mcp


def _parse_toolsets(raw: str | None) -> list[str] | None:
    if not raw:
        return None
    groups = [g.strip() for g in raw.split(",") if g.strip()]
    return groups or None


def main() -> None:
    parser = argparse.ArgumentParser(description="pydoll-tools MCP server")
    parser.add_argument(
        "--transport",
        choices=["stdio", "http", "sse"],
        default="stdio",
        help="Transport to serve on (default: stdio).",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Host for HTTP/SSE transport.")
    parser.add_argument("--port", type=int, default=8000, help="Port for HTTP/SSE transport.")
    parser.add_argument(
        "--toolsets",
        default=os.getenv("PYDOLL_TOOLSETS"),
        help=f"Comma-separated tool groups to expose. Available: {', '.join(all_groups())}.",
    )
    args = parser.parse_args()

    mcp = build_server(groups=_parse_toolsets(args.toolsets))
    if args.transport in ("http", "sse"):
        mcp.settings.host = args.host
        mcp.settings.port = args.port
    transport = "streamable-http" if args.transport == "http" else args.transport
    try:
        mcp.run(transport=transport)
    finally:
        import asyncio

        asyncio.run(_manager.close_all())


if __name__ == "__main__":
    main()
