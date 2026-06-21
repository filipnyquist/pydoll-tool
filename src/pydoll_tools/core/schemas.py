"""Pydantic argument models, reused as MCP input schemas AND LangChain ``args_schema``."""

from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

# How a selector string should be interpreted. ``auto`` picks xpath if the value
# starts with ``/`` or ``(``, otherwise treats it as a CSS selector.
SelectorBy = Literal["auto", "css", "xpath", "id", "class_name", "name", "tag_name", "text"]


class SessionArg(BaseModel):
    session_id: Optional[str] = Field(
        None, description="Browser session to act on. Omit to use the auto-created 'default' session."
    )


class CreateSessionArgs(BaseModel):
    session_id: Optional[str] = Field(
        None, description="Explicit id for the new session. Omit to auto-generate one."
    )
    proxy: Optional[str] = Field(
        None, description="Proxy server (e.g. http://host:port). Opens an isolated context."
    )


class NavigateArgs(SessionArg):
    url: str = Field(..., description="URL to load, e.g. https://example.com")
    timeout: int = Field(300, description="Max seconds to wait for navigation.")


class SelectorArgs(SessionArg):
    selector: str = Field(..., description="Selector value (CSS, XPath, id, text, ...).")
    by: SelectorBy = Field("auto", description="How to interpret 'selector'.")
    timeout: Optional[int] = Field(
        None, description="Seconds to wait for the element. Defaults to the session timeout."
    )


class TypeTextArgs(SelectorArgs):
    text: str = Field(..., description="Text to type into the element.")
    clear_first: bool = Field(True, description="Clear existing value before typing.")
    humanize: Optional[bool] = Field(
        None, description="Human-like per-key delays. Omit to use the session default."
    )


class GetAttributeArgs(SelectorArgs):
    name: str = Field(..., description="Attribute name to read, e.g. 'href'.")


class SelectOptionArgs(SelectorArgs):
    value: str = Field(..., description="Option value or visible text to select.")


class ExtractArgs(SessionArg):
    selector: Optional[str] = Field(
        None, description="Optional selector to scope extraction. Omit for the whole page."
    )
    by: SelectorBy = Field("auto", description="How to interpret 'selector' when given.")


class QueryAllArgs(SessionArg):
    selector: str = Field(..., description="Selector matching multiple elements.")
    by: SelectorBy = Field("auto", description="How to interpret 'selector'.")
    attribute: Optional[str] = Field(
        None, description="If set, return this attribute per match instead of text."
    )
    limit: int = Field(100, description="Maximum number of matches to return.")


class ExecuteJsArgs(SessionArg):
    script: str = Field(..., description="JavaScript to run. Use 'return ...' to get a value.")


class ScreenshotArgs(SessionArg):
    selector: Optional[str] = Field(None, description="Optional element selector to capture.")
    by: SelectorBy = Field("auto", description="How to interpret 'selector' when given.")
    full_page: bool = Field(False, description="Capture beyond the viewport (full page).")
    path: Optional[str] = Field(None, description="If set, also save the PNG to this path.")


class PdfArgs(SessionArg):
    path: Optional[str] = Field(None, description="If set, also save the PDF to this path.")
    landscape: bool = Field(False, description="Landscape orientation.")


class ScrollArgs(SessionArg):
    to: Literal["top", "bottom"] | None = Field(None, description="Scroll to top or bottom.")
    by: int = Field(0, description="Pixels to scroll vertically (positive = down).")


class NewTabArgs(SessionArg):
    url: str = Field("", description="Optional URL to open in the new tab.")


class SwitchTabArgs(SessionArg):
    tab_id: str = Field(..., description="Tab id from list_tabs.")


class CloseTabArgs(SessionArg):
    tab_id: str = Field(..., description="Tab id from list_tabs.")


class SetCookiesArgs(SessionArg):
    cookies: list[dict[str, Any]] = Field(
        ..., description="List of CDP cookie dicts, each with at least name, value, domain."
    )


class HeadersArgs(SessionArg):
    headers: dict[str, str] = Field(..., description="Header name -> value to send on requests.")


class UserAgentArgs(SessionArg):
    user_agent: str = Field(..., description="User-Agent string to use.")


class CaptchaArgs(SessionArg):
    enable: bool = Field(True, description="Enable or disable Cloudflare auto-solve.")


# ---------------------------------------------------------------- Phase 2: input
class MouseMoveArgs(SessionArg):
    x: float = Field(..., description="Viewport X coordinate.")
    y: float = Field(..., description="Viewport Y coordinate.")


class MouseClickArgs(MouseMoveArgs):
    button: Literal["left", "right", "middle"] = Field("left", description="Mouse button.")
    clicks: int = Field(1, description="Number of clicks.")


class MouseDragArgs(SessionArg):
    start_x: float = Field(..., description="Drag start X.")
    start_y: float = Field(..., description="Drag start Y.")
    end_x: float = Field(..., description="Drag end X.")
    end_y: float = Field(..., description="Drag end Y.")
    humanize: bool = Field(False, description="Use a human-like drag path.")


class KeyPressArgs(SessionArg):
    key: str = Field(..., description="Key name, e.g. 'enter', 'tab', 'a', 'arrowdown'.")
    modifiers: Optional[list[str]] = Field(
        None, description="Modifiers: any of 'ctrl','alt','shift','meta'."
    )


class HotkeyArgs(SessionArg):
    keys: list[str] = Field(
        ..., description="2-3 keys pressed together, e.g. ['control','a']."
    )


class PressKeyInElementArgs(SelectorArgs):
    key: str = Field(..., description="Key name to press in the element.")
    modifiers: Optional[list[str]] = Field(None, description="Modifiers to hold.")


# ------------------------------------------------------------- Phase 2: elements
class UploadFileArgs(SelectorArgs):
    files: list[str] = Field(..., description="Absolute file paths to set on the input.")


class WaitUntilVisibleArgs(SelectorArgs):
    interactable: bool = Field(False, description="Also wait until the element is interactable.")


# -------------------------------------------------------------- Phase 2: network
class NetworkLogsArgs(SessionArg):
    url_filter: Optional[str] = Field(None, description="Substring to filter request URLs.")


class ResponseBodyArgs(SessionArg):
    request_id: str = Field(..., description="Request id from get_network_logs.")


class RequestBlockingArgs(SessionArg):
    patterns: list[str] = Field(
        ..., description="fnmatch URL patterns to block, e.g. ['*.png','*ads*']."
    )
    enable: bool = Field(True, description="Enable blocking (False clears the rules).")


class HttpAuthArgs(SessionArg):
    username: str = Field(..., description="Username for HTTP/proxy auth.")
    password: str = Field(..., description="Password for HTTP/proxy auth.")


# -------------------------------------------------------------- Phase 2: dialogs
class DialogHandlerArgs(SessionArg):
    accept: bool = Field(True, description="Accept (True) or dismiss (False) future dialogs.")
    prompt_text: Optional[str] = Field(None, description="Text to enter for prompt() dialogs.")


# ------------------------------------------------------------ Phase 2: downloads
class DownloadPathArgs(SessionArg):
    path: str = Field(..., description="Directory to save downloads into.")


class DownloadViaClickArgs(SelectorArgs):
    keep_dir: Optional[str] = Field(None, description="Directory to persist the file in.")
    return_base64: bool = Field(False, description="Also return the file contents as base64.")
    download_timeout: float = Field(60.0, description="Max seconds to wait for completion.")


# --------------------------------------------------------------- Phase 2: frames
class ShadowRootsArgs(SessionArg):
    deep: bool = Field(False, description="Recurse into nested shadow roots.")


# ------------------------------------------------------------- Phase 2: contexts
class CreateContextArgs(BaseModel):
    proxy: Optional[str] = Field(None, description="Proxy server for this context.")
    bypass: Optional[str] = Field(None, description="Comma-separated proxy bypass list.")


# ------------------------------------------------------- Phase 2: emulation/window
class GeolocationArgs(SessionArg):
    latitude: float = Field(..., description="Latitude.")
    longitude: float = Field(..., description="Longitude.")
    accuracy: float = Field(100.0, description="Accuracy in meters.")


class TimezoneArgs(SessionArg):
    timezone: str = Field(..., description="IANA timezone id, e.g. 'Europe/Paris'.")


class ViewportArgs(SessionArg):
    width: int = Field(..., description="Viewport width in px.")
    height: int = Field(..., description="Viewport height in px.")
    device_scale: float = Field(1.0, description="Device pixel ratio.")
    mobile: bool = Field(False, description="Emulate a mobile device.")


class OfflineArgs(SessionArg):
    offline: bool = Field(True, description="Take the page offline (False restores).")


class ThrottleArgs(SessionArg):
    download_kbps: float = Field(..., description="Download speed in kbit/s (0 = unlimited).")
    upload_kbps: float = Field(..., description="Upload speed in kbit/s (0 = unlimited).")
    latency_ms: float = Field(0.0, description="Added latency in ms.")


class WindowSizeArgs(SessionArg):
    width: int = Field(..., description="Window width in px.")
    height: int = Field(..., description="Window height in px.")


class WindowPositionArgs(SessionArg):
    x: int = Field(..., description="Window left position in px.")
    y: int = Field(..., description="Window top position in px.")


class GrantPermissionsArgs(SessionArg):
    permissions: list[str] = Field(
        ..., description="Permission names, e.g. ['geolocation','clipboard_read_write']."
    )
    origin: Optional[str] = Field(None, description="Restrict to this origin.")


# -------------------------------------------------------------- Phase 2: storage
class StorageGetArgs(SessionArg):
    key: Optional[str] = Field(None, description="Key to read. Omit to dump all entries.")


class StorageSetArgs(SessionArg):
    key: str = Field(..., description="Storage key.")
    value: str = Field(..., description="Storage value.")


# --------------------------------------------------------------- Phase 3: stealth
class FingerprintArgs(SessionArg):
    user_agent: Optional[str] = Field(None, description="User-Agent string.")
    platform: Optional[str] = Field(None, description="navigator.platform, e.g. 'Win32'.")
    languages: Optional[list[str]] = Field(None, description="navigator.languages list.")
    timezone: Optional[str] = Field(None, description="IANA timezone, e.g. 'Europe/Paris'.")
    locale: Optional[str] = Field(None, description="Locale, e.g. 'en-US'.")
    hardware_concurrency: Optional[int] = Field(None, description="navigator.hardwareConcurrency.")
    device_memory: Optional[int] = Field(None, description="navigator.deviceMemory (GB).")
    webgl_vendor: Optional[str] = Field(None, description="Spoofed WebGL unmasked vendor.")
    webgl_renderer: Optional[str] = Field(None, description="Spoofed WebGL unmasked renderer.")


class RandomFingerprintArgs(SessionArg):
    device_type: Optional[Literal["desktop", "mobile"]] = Field(
        None, description="Restrict the random profile to this device type."
    )


class HumanizeArgs(SessionArg):
    enabled: bool = Field(True, description="Enable human-like timing for this session.")


# ------------------------------------------------------------ Phase 3: understand
class FieldSpec(BaseModel):
    name: str = Field(..., description="Output key for this field.")
    selector: Optional[str] = Field(None, description="CSS/XPath selector for the value.")
    attribute: Optional[str] = Field(
        None, description="Attribute to read instead of text, e.g. 'href'."
    )
    transform: Optional[Literal["int", "float", "strip", "lower", "upper", "bool"]] = Field(
        None, description="Optional transform applied to the extracted string."
    )
    default: Optional[str] = Field(None, description="Default if the field is missing.")


class ExtractStructuredArgs(SessionArg):
    fields: list[FieldSpec] = Field(..., description="Field specs to extract.")
    scope: Optional[str] = Field(
        None, description="Selector to scope extraction (required when many=True)."
    )
    many: bool = Field(False, description="Return one record per element matched by 'scope'.")
    limit: Optional[int] = Field(None, description="Max records when many=True.")


class InteractiveElementsArgs(SessionArg):
    limit: int = Field(100, description="Maximum elements to return.")
    viewport_only: bool = Field(False, description="Only elements currently in the viewport.")


class ReadPageArgs(SessionArg):
    scope: Optional[str] = Field(None, description="Selector to scope readable content.")


class FindByTextArgs(SessionArg):
    text: str = Field(..., description="Visible text or label to match.")
    role: Optional[str] = Field(None, description="Restrict to an ARIA role / tag.")
    exact: bool = Field(False, description="Require an exact match.")


class ClickByTextArgs(FindByTextArgs):
    pass


class TypeByTextArgs(SessionArg):
    label: str = Field(..., description="Label/placeholder of the input to target.")
    text: str = Field(..., description="Text to type.")
    exact: bool = Field(False, description="Require an exact label match.")
