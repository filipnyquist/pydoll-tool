# CLAUDE.md

Guidance for Claude Code (and other AI agents) working in this repository.

## What this is

`pydoll-tools` — browser automation built on [pydoll](https://github.com/autoscrape-labs/pydoll)
(async, webdriver-free, Chrome DevTools Protocol). The same capabilities are exposed two ways from
**one** codebase:

- **MCP server** (`pydoll_tools.mcp.server`) — stdio + streamable-HTTP.
- **LangChain/LangGraph tools** (`pydoll_tools.langchain.get_tools`).

Both are thin adapters over a shared async core; browser logic is never duplicated.

## Architecture (read before editing)

```
MCP client ───▶ mcp/server.py ──┐
                                ▼
LangGraph ───▶ langchain/tools.py ──▶ core/registry.py ──▶ core/operations/* ──▶ pydoll (Chrome/CDP)
                                                ▲                  │
                                                │                  ▼
                                       core/schemas.py     core/session.py (SessionManager)
```

- **`core/operations/`** — every browser action is one `@safe_op` async function. This is the ONLY
  layer that talks to pydoll. Each op takes `(mgr, ..., session_id=None)` and returns a
  JSON-serializable envelope via `@safe_op` (`{"ok": true, ...}` or `{"ok": false, "error": {...}}`).
- **`core/registry.py`** — the single catalogue. One `ToolSpec(name, description, func, args_schema,
  group)` per tool. **Adding a tool here makes it appear in BOTH adapters automatically.**
- **`core/schemas.py`** — one pydantic model per op, reused as the MCP input schema AND the LangChain
  `args_schema`. One schema, two adapters.
- **`core/session.py`** — `SessionManager` maps `session_id` → a live `Chrome` + tabs. A lazy
  `"default"` session means simple callers never pass a `session_id`. Sessions also hold opt-in
  state (network capture, dialog policy, `active_frame`, humanize, stealth).
- **`core/_helpers.py`** — shared `_resolve` (selector → element, frame-aware), `_script_value`
  (unwrap CDP eval result), `_cdp` (raw CDP for internal use only), `_human_pause`.
- **`core/stealth_scripts.py` / `core/snapshot_scripts.py`** — dependency-free JS + data (no imports,
  to avoid circular deps).

## The golden rule: how to add a tool

1. Write an `async def` op in the right `core/operations/<module>.py`, decorated with `@safe_op`.
   Re-export it from `core/operations/__init__.py`.
2. Add its pydantic args model to `core/schemas.py`.
3. Add one `ToolSpec(...)` line to `REGISTRY` in `core/registry.py` with the correct `group`.

That's it — it now shows up in the MCP server and `get_tools()`. Do NOT hand-write per-tool wrappers
in the adapters.

## Conventions

- **Element handles are stateless**: `find_element` returns `{selector, by}`, re-resolved each call.
  Never pass raw CDP node ids across tool calls.
- **Selectors**: `by="auto"` treats values starting with `/` or `(` as XPath, else CSS. Also
  `id|class_name|name|tag_name|text|css|xpath`.
- **Errors**: raise typed errors from `core/errors.py`; `@safe_op` converts them to the uniform
  envelope. Don't let exceptions escape ops.
- **Locks**: `session.lock` is a plain (non-reentrant) `asyncio.Lock`. An op that delegates to
  another op (e.g. `click_by_text` → `click`) must release the lock first.
- **pydoll specifics** (verified against the installed version, not assumptions):
  - `tab.title`/`current_url`/`page_source` are async properties → `await tab.title`.
  - `execute_script` does NOT bind `arguments` unless an `element=` is passed; embed values as JSON
    literals in the script instead.
  - Base64 screenshots default to JPEG (PNG only when a `.png` path is given).
  - Enums: `MouseButton`/`KeyModifier` live in `pydoll.protocol.input.types`; `Key` in
    `pydoll.constants`.

## Commands

```bash
uv sync --extra dev                 # install (pydoll, mcp, langchain, pytest, ruff)
uv run pytest -q                    # full suite (drives real headless Chrome)
uv run ruff check src/ tests/       # lint
uv run pydoll-mcp                   # run MCP server (stdio)
uv run pydoll-mcp --transport http --toolsets core,understand
```

- Tests launch a real headless Chrome and use `tests/fixture.html`. The `manager` fixture in
  `tests/conftest.py` runs with `humanize=False` for speed.
- There are ~95 tools across 12 groups; `--toolsets` / `get_tools(groups=[...])` narrow the surface.

## Stealth & humanize

Sessions are stealthed and humanized **by default** (`config.py`, applied in
`SessionManager._bootstrap`). Tests keep `stealth=True` (cheap) but `humanize=False` (fast). Env
toggles: `PYDOLL_STEALTH=0`, `PYDOLL_HUMANIZE=0`.

## Gotchas

- Don't reintroduce `core/operations.py` — it was split into the `core/operations/` package.
- Keep `*_scripts.py` import-free to avoid circular imports with `session.py`.
- When wrapping a new pydoll method, introspect the installed version first (signatures shift between
  releases) rather than trusting docs or memory.
