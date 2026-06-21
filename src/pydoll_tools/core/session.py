"""Browser session lifecycle: maps a ``session_id`` to a live pydoll browser + tabs."""

from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field

from pydoll.browser.chromium import Chrome
from pydoll.browser.options import ChromiumOptions
from pydoll.browser.tab import Tab

from ..config import BrowserConfig
from .errors import SessionNotFound
from .stealth_scripts import EVASION_BUNDLE

DEFAULT_SESSION_ID = "default"


@dataclass
class Session:
    """A running browser and its tabs. ``lock`` serializes access to one browser."""

    id: str
    browser: Chrome
    active_tab: Tab
    tabs: dict[str, Tab] = field(default_factory=dict)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    # --- Phase 2 state (all opt-in; default values keep existing behavior) ---
    context_id: str | None = None  # browser-context id if this session is isolated
    network_capture: bool = False  # whether Network events are being buffered
    block_rules: list[str] = field(default_factory=list)  # URL patterns to block
    http_auth: dict[str, str] | None = None  # {username, password} for proxy/basic auth
    fetch_handler_installed: bool = False  # one Fetch.requestPaused callback installed
    dialog_policy: dict | None = None  # {accept: bool, prompt_text: str|None}
    active_frame: object | None = None  # IFrame element ops resolve inside, if set
    download_dir: str | None = None  # last configured download directory
    humanize: bool = True  # human-like timing for click/type/mouse
    stealth_applied: bool = False  # evasion bundle injected

    def tab_id(self, tab: Tab) -> str:
        return getattr(tab, "_target_id", "") or "tab"


class SessionManager:
    """Creates, tracks and tears down browser sessions.

    A single instance is shared by every tool in a ``get_tools()`` batch and by the
    MCP server process, so browser state persists across tool calls.
    """

    def __init__(self, config: BrowserConfig | None = None) -> None:
        self.config = config or BrowserConfig()
        self._sessions: dict[str, Session] = {}
        self._create_lock = asyncio.Lock()

    def _build_options(self) -> ChromiumOptions:
        opts = ChromiumOptions()
        if self.config.headless:
            opts.add_argument("--headless=new")
        if self.config.stealth:
            opts.add_argument("--disable-blink-features=AutomationControlled")
            opts.add_argument("--excludeSwitches=enable-automation")
            try:
                opts.webrtc_leak_protection = True
                opts.block_notifications = True
            except Exception:  # noqa: BLE001 - older pydoll may lack these props
                pass
        if self.config.binary_location:
            opts.binary_location = self.config.binary_location
        if self.config.download_dir:
            opts.set_default_download_directory(self.config.download_dir)
        for arg in self.config.extra_args:
            opts.add_argument(arg)
        return opts

    async def _bootstrap(self, session: Session) -> None:
        """Apply session defaults (stealth bundle) right after the tab is ready."""
        session.humanize = self.config.humanize
        if self.config.stealth:
            try:
                await session.active_tab._connection_handler.execute_command(
                    {"method": "Page.enable", "params": {}}
                )
                await session.active_tab._connection_handler.execute_command(
                    {
                        "method": "Page.addScriptToEvaluateOnNewDocument",
                        "params": {"source": EVASION_BUNDLE},
                    }
                )
                await session.active_tab.execute_script(EVASION_BUNDLE)
                session.stealth_applied = True
            except Exception:  # noqa: BLE001 - stealth is best-effort
                pass

    async def create(self, session_id: str | None = None) -> Session:
        """Start a new browser. Returns the created :class:`Session`."""
        sid = session_id or uuid.uuid4().hex[:12]
        async with self._create_lock:
            if sid in self._sessions:
                return self._sessions[sid]
            browser = Chrome(options=self._build_options())
            tab = await browser.start()
            session = Session(id=sid, browser=browser, active_tab=tab)
            session.tabs[session.tab_id(tab)] = tab
            self._sessions[sid] = session
        await self._bootstrap(session)
        return session

    async def create_context(
        self, proxy: str | None = None, bypass: str | None = None
    ) -> Session:
        """Create an isolated browser context (incognito-like, optional proxy).

        Reuses the default session's Chrome process but opens an isolated context with
        its own cookies/storage and an optional per-context proxy.
        """
        base = await self.get(DEFAULT_SESSION_ID)
        context_id = await base.browser.create_browser_context(
            proxy_server=proxy, proxy_bypass_list=bypass
        )
        tab = await base.browser.new_tab("", browser_context_id=context_id)
        sid = f"ctx-{context_id[:8]}"
        async with self._create_lock:
            session = Session(id=sid, browser=base.browser, active_tab=tab, context_id=context_id)
            session.tabs[session.tab_id(tab)] = tab
            self._sessions[sid] = session
        await self._bootstrap(session)
        return session

    async def get(self, session_id: str | None = None) -> Session:
        """Return an existing session, lazily creating the ``"default"`` one."""
        sid = session_id or DEFAULT_SESSION_ID
        if sid in self._sessions:
            return self._sessions[sid]
        if sid == DEFAULT_SESSION_ID:
            return await self.create(DEFAULT_SESSION_ID)
        raise SessionNotFound(f"No session named {sid!r}. Create it with create_session.")

    def list_ids(self) -> list[str]:
        return list(self._sessions)

    async def close(self, session_id: str) -> bool:
        session = self._sessions.pop(session_id, None)
        if session is None:
            return False
        try:
            if session.context_id is not None:
                # Isolated context: tear down the context, keep the shared browser.
                await session.browser.delete_browser_context(session.context_id)
            else:
                await session.browser.stop()
        except Exception:  # noqa: BLE001 - best-effort teardown
            pass
        return True

    async def close_all(self) -> None:
        for sid in list(self._sessions):
            await self.close(sid)
