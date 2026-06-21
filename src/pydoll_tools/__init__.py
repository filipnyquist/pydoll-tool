"""pydoll-tools: browser automation as an MCP server or LangChain/LangGraph tools."""

from .config import BrowserConfig
from .core.session import SessionManager

__all__ = ["BrowserConfig", "SessionManager", "__version__"]

__version__ = "0.1.0"
