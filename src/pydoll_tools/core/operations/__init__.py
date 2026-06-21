"""All browser operations — the single source of truth shared by both adapters.

Submodules group ops by concern; everything is re-exported here so callers keep using
``from ..core import operations as ops`` unchanged.
"""

from .capture import print_pdf, screenshot
from .contexts import close_context, create_context, list_contexts
from .cookies import delete_cookies, get_cookies, set_cookies
from .dialogs import answer_dialog, get_dialog, set_dialog_handler
from .downloads import download_via_click, set_download_path
from .elements import (
    element_state,
    focus_element,
    get_children,
    get_parent,
    get_siblings,
    scroll_into_view,
    upload_file,
    wait_until_visible,
)
from .emulation import (
    grant_permissions,
    maximize_window,
    minimize_window,
    reset_permissions,
    set_geolocation,
    set_network_throttle,
    set_offline,
    set_timezone,
    set_user_agent,
    set_viewport,
    set_window_position,
    set_window_size,
)
from .extract import (
    execute_js,
    get_html,
    get_text,
    query_all,
    scroll,
    wait_for_selector,
)
from .frames import list_shadow_roots, switch_to_frame, switch_to_main_frame
from .input import (
    double_click,
    hotkey,
    hover,
    key_press,
    mouse_click,
    mouse_drag,
    mouse_move,
    press_key_in_element,
    right_click,
)
from .interact import (
    clear,
    click,
    find_element,
    get_attribute,
    select_option,
    type_text,
)
from .navigation import (
    current_url,
    go_back,
    go_forward,
    navigate,
    page_title,
    reload,
)
from .network import (
    disable_network_capture,
    enable_network_capture,
    get_network_logs,
    get_response_body,
    set_cloudflare_autosolve,
    set_extra_headers,
    set_http_auth,
    set_request_blocking,
)
from .sessions import close_session, create_session, list_sessions
from .stealth import (
    apply_stealth,
    set_fingerprint,
    set_humanize,
    use_random_fingerprint,
)
from .storage import (
    local_storage_clear,
    local_storage_get,
    local_storage_set,
    session_storage_clear,
    session_storage_get,
    session_storage_set,
)
from .tabs import close_tab, list_tabs, new_tab, switch_tab
from .understand import (
    click_by_text,
    describe_page,
    extract_structured,
    find_by_text,
    get_interactive_elements,
    read_page,
    type_by_text,
)

__all__ = [
    # sessions / contexts
    "create_session", "list_sessions", "close_session",
    "create_context", "list_contexts", "close_context",
    # navigation
    "navigate", "current_url", "page_title", "go_back", "go_forward", "reload",
    # interact
    "find_element", "click", "type_text", "clear", "get_attribute", "select_option",
    # extract
    "get_text", "get_html", "query_all", "execute_js", "wait_for_selector", "scroll",
    # capture
    "screenshot", "print_pdf",
    # tabs
    "new_tab", "list_tabs", "switch_tab", "close_tab",
    # cookies
    "get_cookies", "set_cookies", "delete_cookies",
    # input
    "mouse_move", "mouse_click", "mouse_drag", "hover", "double_click", "right_click",
    "key_press", "hotkey", "press_key_in_element",
    # elements
    "upload_file", "scroll_into_view", "focus_element", "element_state",
    "wait_until_visible", "get_children", "get_parent", "get_siblings",
    # network
    "enable_network_capture", "disable_network_capture", "get_network_logs",
    "get_response_body", "set_request_blocking", "set_extra_headers", "set_http_auth",
    "set_cloudflare_autosolve",
    # dialogs
    "set_dialog_handler", "get_dialog", "answer_dialog",
    # downloads
    "set_download_path", "download_via_click",
    # frames
    "switch_to_frame", "switch_to_main_frame", "list_shadow_roots",
    # emulation / window / permissions
    "set_geolocation", "set_timezone", "set_viewport", "set_offline",
    "set_network_throttle", "set_user_agent", "set_window_size", "set_window_position",
    "maximize_window", "minimize_window", "grant_permissions", "reset_permissions",
    # storage
    "local_storage_get", "local_storage_set", "local_storage_clear",
    "session_storage_get", "session_storage_set", "session_storage_clear",
    # stealth
    "apply_stealth", "set_fingerprint", "use_random_fingerprint", "set_humanize",
    # understand
    "extract_structured", "get_interactive_elements", "read_page", "describe_page",
    "find_by_text", "click_by_text", "type_by_text",
]
