# pydoll-tools

Browser automation built on [pydoll](https://github.com/autoscrape-labs/pydoll) (async,
webdriver-free, Chrome DevTools Protocol). The same capabilities are exposed two ways from one
codebase:

- **As an MCP server** — over stdio (Claude Desktop/Code) or streamable-HTTP.
- **As LangChain/LangGraph tools** — `from pydoll_tools.langchain import get_tools`.

Both layers are thin adapters over a shared async core (`pydoll_tools.core`), so browser logic is
never duplicated. ~80 tools across these groups give near-full control of the browser:

| group | tools |
|-------|-------|
| `core` | navigate, find/click/type, extract text/html, screenshot, PDF, tabs, cookies, sessions |
| `input` | raw mouse (move/click/drag at x,y), keyboard hotkeys, hover, double/right-click |
| `elements` | file upload, scroll-into-view, focus, element state/bounds, DOM traversal |
| `network` | capture request logs, read response bodies, block URLs, extra headers, HTTP/proxy auth |
| `dialogs` | auto-answer or inspect alert/confirm/prompt |
| `downloads` | set download dir, click-to-download with capture |
| `frames` | switch into iframes, shadow roots |
| `contexts` | isolated incognito contexts with per-context proxy |
| `emulation` | geolocation, timezone, viewport/device, offline, throttle, window, permissions |
| `storage` | localStorage / sessionStorage |
| `stealth` | hide automation signals, set/rotate a realistic fingerprint, human-like timing |
| `understand` | structured extraction + AI page snapshots (interactive elements, readable text, outline, find/act by text) |

## Install

```bash
uv sync --extra all          # core + mcp + langchain
# or pick what you need:
pip install "pydoll-tools[mcp]"
pip install "pydoll-tools[langchain]"
```

## Run as an MCP server

```bash
pydoll-mcp                              # stdio (default), all ~80 tools
pydoll-mcp --transport http             # streamable-HTTP on 127.0.0.1:8000
pydoll-mcp --toolsets core,input,network  # expose only chosen groups
```

`--toolsets` (or the `PYDOLL_TOOLSETS` env var) trims the surface so an agent isn't shown all
~80 tools at once.

Add to Claude Code:

```bash
claude mcp add pydoll -- pydoll-mcp
```

## Use as LangChain/LangGraph tools

```python
from langgraph.prebuilt import create_react_agent
from pydoll_tools.langchain import get_tools

agent = create_react_agent("anthropic:claude-sonnet-4-6", tools=get_tools())
# narrow the surface:  get_tools(groups=["core", "input"])
```

All tools in a single `get_tools()` batch share one browser `SessionManager`, so state persists
across agent steps. Call `await aclose_tools()` (or `SessionManager.close_all()`) to clean up.

## Sessions

Tools take an optional `session_id`. Omit it and a lazily-created `"default"` session is used, so
simple agents never have to think about sessions. Use `create_session` / `list_sessions` /
`close_session` to juggle several concurrent browsers.

## Stealth & human-like behavior

Sessions start **stealthed by default**: anti-automation launch flags plus an evasion bundle
(injected on every document) that hides `navigator.webdriver`, normalizes plugins/WebGL/`chrome.runtime`,
etc. Clicks/typing/mouse use **human-like timing by default**. Tune with `set_fingerprint`,
`use_random_fingerprint` (rotates realistic device profiles), `set_humanize`, or the
`PYDOLL_STEALTH=0` / `PYDOLL_HUMANIZE=0` env vars.

## Understanding a page (for agents)

Instead of parsing raw HTML, an agent can call:
- `get_interactive_elements` — a compact menu of clickable/typable elements with selectors + labels
- `describe_page` / `read_page` — structural outline and reader-mode main text
- `find_by_text` / `click_by_text` / `type_by_text` — act by visible text or label
- `extract_structured` — declarative typed extraction, e.g.

```json
{"fields": [{"name": "title", "selector": "h1"},
            {"name": "price", "selector": ".price", "transform": "float"}],
 "scope": ".card", "many": true}
```
