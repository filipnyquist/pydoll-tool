"""Typed errors and a uniform result envelope shared by both adapters."""

from __future__ import annotations

import functools
import inspect
from typing import Any, Awaitable, Callable, TypeVar


class OperationError(Exception):
    """Base class for operation failures. ``code`` is a stable machine-readable tag."""

    code = "operation_error"


class SessionNotFound(OperationError):
    code = "session_not_found"


class ElementNotFound(OperationError):
    code = "element_not_found"


class OperationTimeout(OperationError):
    code = "timeout"


def ok(**data: Any) -> dict[str, Any]:
    """Build a success envelope."""
    return {"ok": True, **data}


def err(exc: Exception) -> dict[str, Any]:
    """Build an error envelope from an exception."""
    code = getattr(exc, "code", exc.__class__.__name__)
    return {"ok": False, "error": {"code": code, "message": str(exc) or exc.__class__.__name__}}


F = TypeVar("F", bound=Callable[..., Awaitable[Any]])


def safe_op(func: F) -> F:
    """Wrap an async operation so any exception becomes an ``{"ok": False, ...}`` envelope.

    Operations that already return a dict are passed through; bare return values are
    wrapped in ``ok(result=...)`` for consistency.
    """

    @functools.wraps(func)
    async def wrapper(*args: Any, **kwargs: Any) -> dict[str, Any]:
        try:
            result = func(*args, **kwargs)
            if inspect.isawaitable(result):
                result = await result
            if isinstance(result, dict) and "ok" in result:
                return result
            return ok(result=result)
        except Exception as exc:  # noqa: BLE001 - intentional uniform envelope
            return err(exc)

    return wrapper  # type: ignore[return-value]
