"""The single catalogue of tools. Both adapters iterate over ``REGISTRY``.

Each :class:`ToolSpec` ties an operation function to its name, description, ``group``
and the pydantic args schema (sans the injected ``mgr``). Adding a tool here makes it
appear in BOTH the MCP server and the LangChain tool list.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Awaitable, Callable

from pydantic import BaseModel

from . import operations as ops
from . import schemas as s


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    func: Callable[..., Awaitable[dict[str, Any]]]
    args_schema: type[BaseModel]
    group: str = "core"


REGISTRY: list[ToolSpec] = [
    # ----------------------------------------------------------------- core: sessions
    ToolSpec("create_session", "Start a new browser session (optionally via a proxy context).",
             ops.create_session, s.CreateSessionArgs),
    ToolSpec("list_sessions", "List ids of all open browser sessions.",
             ops.list_sessions, BaseModel),
    ToolSpec("close_session", "Close a browser session and free its resources.",
             ops.close_session, s.SessionArg),
    # --------------------------------------------------------------- core: navigation
    ToolSpec("navigate", "Load a URL in the session's active tab.",
             ops.navigate, s.NavigateArgs),
    ToolSpec("current_url", "Get the active tab's current URL.", ops.current_url, s.SessionArg),
    ToolSpec("page_title", "Get the active tab's page title.", ops.page_title, s.SessionArg),
    ToolSpec("go_back", "Navigate back in history.", ops.go_back, s.SessionArg),
    ToolSpec("go_forward", "Navigate forward in history.", ops.go_forward, s.SessionArg),
    ToolSpec("reload", "Reload the active tab.", ops.reload, s.SessionArg),
    # ------------------------------------------------------------- core: find/interact
    ToolSpec("find_element", "Check an element exists; returns a reusable handle.",
             ops.find_element, s.SelectorArgs),
    ToolSpec("click", "Click the element matching a selector.", ops.click, s.SelectorArgs),
    ToolSpec("type_text", "Type text into the element matching a selector.",
             ops.type_text, s.TypeTextArgs),
    ToolSpec("clear", "Clear the value of an input element.", ops.clear, s.SelectorArgs),
    ToolSpec("get_attribute", "Read an attribute from a matched element.",
             ops.get_attribute, s.GetAttributeArgs),
    ToolSpec("select_option", "Select an <option> in a <select> by value or text.",
             ops.select_option, s.SelectOptionArgs),
    # ------------------------------------------------------------------ core: extract
    ToolSpec("get_text", "Get innerText of an element, or the whole page body.",
             ops.get_text, s.ExtractArgs),
    ToolSpec("get_html", "Get innerHTML of an element, or the whole page source.",
             ops.get_html, s.ExtractArgs),
    ToolSpec("query_all", "Return text or an attribute for every element matching a selector.",
             ops.query_all, s.QueryAllArgs),
    ToolSpec("execute_js", "Run JavaScript in the page; 'return X' yields a value.",
             ops.execute_js, s.ExecuteJsArgs),
    ToolSpec("wait_for_selector", "Wait until an element matching a selector appears.",
             ops.wait_for_selector, s.SelectorArgs),
    ToolSpec("scroll", "Scroll to top/bottom or by a pixel amount.", ops.scroll, s.ScrollArgs),
    # ------------------------------------------------------------------ core: capture
    ToolSpec("screenshot", "Capture a screenshot (page or element) as base64.",
             ops.screenshot, s.ScreenshotArgs),
    ToolSpec("print_pdf", "Render the page to a PDF, returned as base64.",
             ops.print_pdf, s.PdfArgs),
    # --------------------------------------------------------------------- core: tabs
    ToolSpec("new_tab", "Open a new tab (optionally at a URL) and make it active.",
             ops.new_tab, s.NewTabArgs),
    ToolSpec("list_tabs", "List tab ids in the session.", ops.list_tabs, s.SessionArg),
    ToolSpec("switch_tab", "Make a given tab the active one.", ops.switch_tab, s.SwitchTabArgs),
    ToolSpec("close_tab", "Close a tab by id.", ops.close_tab, s.CloseTabArgs),
    # ------------------------------------------------------------------ core: cookies
    ToolSpec("get_cookies", "Get cookies for the active tab.", ops.get_cookies, s.SessionArg),
    ToolSpec("set_cookies", "Set cookies on the active tab.", ops.set_cookies, s.SetCookiesArgs),
    ToolSpec("delete_cookies", "Delete all cookies in the active tab.",
             ops.delete_cookies, s.SessionArg),

    # =============================================================== group: input
    ToolSpec("mouse_move", "Move the mouse to viewport coordinates.",
             ops.mouse_move, s.MouseMoveArgs, "input"),
    ToolSpec("mouse_click", "Click at viewport coordinates with a given button.",
             ops.mouse_click, s.MouseClickArgs, "input"),
    ToolSpec("mouse_drag", "Drag the mouse from one point to another.",
             ops.mouse_drag, s.MouseDragArgs, "input"),
    ToolSpec("hover", "Move the mouse over the element matching a selector.",
             ops.hover, s.SelectorArgs, "input"),
    ToolSpec("double_click", "Double-click the element matching a selector.",
             ops.double_click, s.SelectorArgs, "input"),
    ToolSpec("right_click", "Right-click the element matching a selector.",
             ops.right_click, s.SelectorArgs, "input"),
    ToolSpec("key_press", "Press a key, optionally with modifiers.",
             ops.key_press, s.KeyPressArgs, "input"),
    ToolSpec("hotkey", "Press a key combination, e.g. ['control','a'].",
             ops.hotkey, s.HotkeyArgs, "input"),
    ToolSpec("press_key_in_element", "Press a key while an element is focused.",
             ops.press_key_in_element, s.PressKeyInElementArgs, "input"),

    # ============================================================ group: elements
    ToolSpec("upload_file", "Set files on an <input type=file> element.",
             ops.upload_file, s.UploadFileArgs, "elements"),
    ToolSpec("scroll_into_view", "Scroll an element into view.",
             ops.scroll_into_view, s.SelectorArgs, "elements"),
    ToolSpec("focus_element", "Focus an element.", ops.focus_element, s.SelectorArgs, "elements"),
    ToolSpec("element_state", "Report an element's visibility/enabled/bounds.",
             ops.element_state, s.SelectorArgs, "elements"),
    ToolSpec("wait_until_visible", "Wait until an element is visible (and interactable).",
             ops.wait_until_visible, s.WaitUntilVisibleArgs, "elements"),
    ToolSpec("get_children", "List an element's child elements.",
             ops.get_children, s.SelectorArgs, "elements"),
    ToolSpec("get_parent", "Get an element's parent.", ops.get_parent, s.SelectorArgs, "elements"),
    ToolSpec("get_siblings", "List an element's siblings.",
             ops.get_siblings, s.SelectorArgs, "elements"),

    # ============================================================= group: network
    ToolSpec("enable_network_capture", "Start buffering network requests.",
             ops.enable_network_capture, s.SessionArg, "network"),
    ToolSpec("disable_network_capture", "Stop buffering network requests.",
             ops.disable_network_capture, s.SessionArg, "network"),
    ToolSpec("get_network_logs", "Return captured requests (optionally URL-filtered).",
             ops.get_network_logs, s.NetworkLogsArgs, "network"),
    ToolSpec("get_response_body", "Fetch a captured response body by request id.",
             ops.get_response_body, s.ResponseBodyArgs, "network"),
    ToolSpec("set_request_blocking", "Block requests whose URL matches fnmatch patterns.",
             ops.set_request_blocking, s.RequestBlockingArgs, "network"),
    ToolSpec("set_extra_headers", "Send extra HTTP headers on every request.",
             ops.set_extra_headers, s.HeadersArgs, "network"),
    ToolSpec("set_http_auth", "Auto-answer HTTP basic / proxy auth challenges.",
             ops.set_http_auth, s.HttpAuthArgs, "network"),
    ToolSpec("set_cloudflare_autosolve", "Enable/disable Cloudflare captcha auto-solving.",
             ops.set_cloudflare_autosolve, s.CaptchaArgs, "network"),

    # ============================================================= group: dialogs
    ToolSpec("set_dialog_handler", "Auto-answer future alert/confirm/prompt dialogs.",
             ops.set_dialog_handler, s.DialogHandlerArgs, "dialogs"),
    ToolSpec("get_dialog", "Check for an open dialog and read its message.",
             ops.get_dialog, s.SessionArg, "dialogs"),
    ToolSpec("answer_dialog", "Answer a currently-open dialog.",
             ops.answer_dialog, s.DialogHandlerArgs, "dialogs"),

    # =========================================================== group: downloads
    ToolSpec("set_download_path", "Set the directory downloads are saved to.",
             ops.set_download_path, s.DownloadPathArgs, "downloads"),
    ToolSpec("download_via_click", "Click an element and wait for the download to finish.",
             ops.download_via_click, s.DownloadViaClickArgs, "downloads"),

    # ============================================================== group: frames
    ToolSpec("switch_to_frame", "Route element ops into an <iframe>.",
             ops.switch_to_frame, s.SelectorArgs, "frames"),
    ToolSpec("switch_to_main_frame", "Stop routing into an iframe.",
             ops.switch_to_main_frame, s.SessionArg, "frames"),
    ToolSpec("list_shadow_roots", "Count shadow roots on the page.",
             ops.list_shadow_roots, s.ShadowRootsArgs, "frames"),

    # ============================================================ group: contexts
    ToolSpec("create_context", "Open an isolated browser context (optional proxy).",
             ops.create_context, s.CreateContextArgs, "contexts"),
    ToolSpec("list_contexts", "List browser context ids.", ops.list_contexts, s.SessionArg,
             "contexts"),
    ToolSpec("close_context", "Close an isolated-context session by id.",
             ops.close_context, s.SessionArg, "contexts"),

    # =========================================================== group: emulation
    ToolSpec("set_geolocation", "Override the page's geolocation.",
             ops.set_geolocation, s.GeolocationArgs, "emulation"),
    ToolSpec("set_timezone", "Override the page's timezone.",
             ops.set_timezone, s.TimezoneArgs, "emulation"),
    ToolSpec("set_viewport", "Override viewport/device metrics.",
             ops.set_viewport, s.ViewportArgs, "emulation"),
    ToolSpec("set_offline", "Toggle offline mode.", ops.set_offline, s.OfflineArgs, "emulation"),
    ToolSpec("set_network_throttle", "Throttle network bandwidth/latency.",
             ops.set_network_throttle, s.ThrottleArgs, "emulation"),
    ToolSpec("set_user_agent", "Override the User-Agent string.",
             ops.set_user_agent, s.UserAgentArgs, "emulation"),
    ToolSpec("set_window_size", "Resize the browser window.",
             ops.set_window_size, s.WindowSizeArgs, "emulation"),
    ToolSpec("set_window_position", "Move the browser window.",
             ops.set_window_position, s.WindowPositionArgs, "emulation"),
    ToolSpec("maximize_window", "Maximize the browser window.",
             ops.maximize_window, s.SessionArg, "emulation"),
    ToolSpec("minimize_window", "Minimize the browser window.",
             ops.minimize_window, s.SessionArg, "emulation"),
    ToolSpec("grant_permissions", "Grant browser permissions (e.g. geolocation).",
             ops.grant_permissions, s.GrantPermissionsArgs, "emulation"),
    ToolSpec("reset_permissions", "Reset all granted permissions.",
             ops.reset_permissions, s.SessionArg, "emulation"),

    # ============================================================= group: storage
    ToolSpec("local_storage_get", "Read a localStorage key (or dump all).",
             ops.local_storage_get, s.StorageGetArgs, "storage"),
    ToolSpec("local_storage_set", "Set a localStorage key.",
             ops.local_storage_set, s.StorageSetArgs, "storage"),
    ToolSpec("local_storage_clear", "Clear localStorage.",
             ops.local_storage_clear, s.SessionArg, "storage"),
    ToolSpec("session_storage_get", "Read a sessionStorage key (or dump all).",
             ops.session_storage_get, s.StorageGetArgs, "storage"),
    ToolSpec("session_storage_set", "Set a sessionStorage key.",
             ops.session_storage_set, s.StorageSetArgs, "storage"),
    ToolSpec("session_storage_clear", "Clear sessionStorage.",
             ops.session_storage_clear, s.SessionArg, "storage"),

    # ============================================================= group: stealth
    ToolSpec("apply_stealth", "Inject anti-detection evasions (auto-applied at session start).",
             ops.apply_stealth, s.SessionArg, "stealth"),
    ToolSpec("set_fingerprint", "Apply one coherent browser identity (UA/platform/langs/webgl).",
             ops.set_fingerprint, s.FingerprintArgs, "stealth"),
    ToolSpec("use_random_fingerprint", "Apply a random realistic device profile.",
             ops.use_random_fingerprint, s.RandomFingerprintArgs, "stealth"),
    ToolSpec("set_humanize", "Toggle human-like timing for clicks/typing/mouse.",
             ops.set_humanize, s.HumanizeArgs, "stealth"),

    # ========================================================== group: understand
    ToolSpec("extract_structured", "Extract typed data via a declarative field spec.",
             ops.extract_structured, s.ExtractStructuredArgs, "understand"),
    ToolSpec("get_interactive_elements", "List actionable elements with selectors + labels.",
             ops.get_interactive_elements, s.InteractiveElementsArgs, "understand"),
    ToolSpec("read_page", "Get the page's main readable content as clean text.",
             ops.read_page, s.ReadPageArgs, "understand"),
    ToolSpec("describe_page", "Outline the page: title, headings tree, element counts.",
             ops.describe_page, s.SessionArg, "understand"),
    ToolSpec("find_by_text", "Locate a clickable element by visible text; returns a selector.",
             ops.find_by_text, s.FindByTextArgs, "understand"),
    ToolSpec("click_by_text", "Find an element by visible text/label and click it.",
             ops.click_by_text, s.ClickByTextArgs, "understand"),
    ToolSpec("type_by_text", "Find an input by its label/placeholder and type into it.",
             ops.type_by_text, s.TypeByTextArgs, "understand"),
]


def filter_specs(
    include: list[str] | None = None,
    exclude: list[str] | None = None,
    groups: list[str] | None = None,
) -> list[ToolSpec]:
    specs = REGISTRY
    if groups:
        wanted_groups = set(groups)
        specs = [t for t in specs if t.group in wanted_groups]
    if include:
        wanted = set(include)
        specs = [t for t in specs if t.name in wanted]
    if exclude:
        unwanted = set(exclude)
        specs = [t for t in specs if t.name not in unwanted]
    return specs


def all_groups() -> list[str]:
    seen: dict[str, None] = {}
    for spec in REGISTRY:
        seen.setdefault(spec.group, None)
    return list(seen)
