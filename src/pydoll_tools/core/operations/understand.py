"""AI-friendly page understanding: structured extraction + readable snapshots."""

from __future__ import annotations

import json
from typing import Any, Optional

from pydoll.extractor.field import Field as ExtractField
from pydoll.extractor.model import ExtractionModel

from .._helpers import _script_value
from ..errors import OperationError, ok, safe_op
from ..session import SessionManager
from ..snapshot_scripts import (
    DESCRIBE_PAGE,
    find_by_text_js,
    interactive_elements_js,
    read_page_js,
)
from . import interact

# Named transforms an agent may request per field: (callable, output annotation).
_TRANSFORMS = {
    "int": (int, int),
    "float": (float, float),
    "strip": (lambda s: s.strip(), str),
    "lower": (lambda s: s.lower(), str),
    "upper": (lambda s: s.upper(), str),
    "bool": (lambda s: str(s).strip().lower() in ("1", "true", "yes", "on"), bool),
}


def _build_model(fields: list[dict[str, Any]]) -> type[ExtractionModel]:
    """Build an ExtractionModel subclass from a JSON field spec."""
    ns: dict[str, Any] = {"__annotations__": {}}
    for f in fields:
        name = f.get("name")
        if not name:
            raise OperationError("each field needs a 'name'")
        transform = annotation = None
        if f.get("transform"):
            transform, annotation = _TRANSFORMS[f["transform"]]
        # Optional[...] so a missing value falls back to the default cleanly.
        ns["__annotations__"][name] = Optional[annotation or str]
        ns[name] = ExtractField(
            selector=f.get("selector"),
            attribute=f.get("attribute"),
            default=f.get("default", None),
            transform=transform,
        )
    return type("DynamicExtractionModel", (ExtractionModel,), ns)


@safe_op
async def extract_structured(
    mgr: SessionManager,
    fields: list[dict[str, Any]],
    scope: Optional[str] = None,
    many: bool = False,
    limit: Optional[int] = None,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    """Extract typed data from the page using a declarative field spec.

    Each field: {name, selector, attribute?, transform?, default?}.
    With ``many=True`` returns one record per element matched by ``scope``.
    """
    session = await mgr.get(session_id)
    model = _build_model(fields)
    async with session.lock:
        if many:
            if not scope:
                raise OperationError("many=True requires a 'scope' selector")
            results = await session.active_tab.extract_all(model, scope=scope, limit=limit)
            return ok(count=len(results), items=[r.model_dump() for r in results])
        result = await session.active_tab.extract(model, scope=scope)
        return ok(data=result.model_dump())


@safe_op
async def get_interactive_elements(
    mgr: SessionManager,
    limit: int = 100,
    viewport_only: bool = False,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    """Return a compact action menu of clickable/typable elements with selectors."""
    session = await mgr.get(session_id)
    async with session.lock:
        resp = await session.active_tab.execute_script(
            interactive_elements_js(limit, viewport_only)
        )
    elements = json.loads(_script_value(resp) or "[]")
    return ok(count=len(elements), elements=elements)


@safe_op
async def read_page(
    mgr: SessionManager, scope: Optional[str] = None, session_id: Optional[str] = None
) -> dict[str, Any]:
    """Return the page's main readable content as clean text."""
    session = await mgr.get(session_id)
    async with session.lock:
        resp = await session.active_tab.execute_script(read_page_js(scope))
    data = json.loads(_script_value(resp) or "{}")
    return ok(**data)


@safe_op
async def describe_page(mgr: SessionManager, session_id: Optional[str] = None) -> dict[str, Any]:
    """Return a structural outline: title, url, headings tree and element counts."""
    session = await mgr.get(session_id)
    async with session.lock:
        resp = await session.active_tab.execute_script(DESCRIBE_PAGE)
    data = json.loads(_script_value(resp) or "{}")
    return ok(**data)


async def _find_by_text(session, text: str, role: Optional[str], exact: bool) -> dict[str, Any]:
    resp = await session.active_tab.execute_script(find_by_text_js(text, role, exact))
    return json.loads(_script_value(resp) or '{"found": false}')


@safe_op
async def find_by_text(
    mgr: SessionManager,
    text: str,
    role: Optional[str] = None,
    exact: bool = False,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    """Locate a clickable element by visible text / label; returns a usable selector."""
    session = await mgr.get(session_id)
    async with session.lock:
        found = await _find_by_text(session, text, role, exact)
    if not found.get("found"):
        return ok(found=False)
    return ok(found=True, selector=found["selector"], tag=found["tag"], text=found["text"])


@safe_op
async def click_by_text(
    mgr: SessionManager,
    text: str,
    role: Optional[str] = None,
    exact: bool = False,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    """Find an element by visible text/label and click it."""
    session = await mgr.get(session_id)
    async with session.lock:  # tag the element; release before delegating (lock isn't reentrant)
        found = await _find_by_text(session, text, role, exact)
    if not found.get("found"):
        return ok(clicked=False, found=False)
    res = await interact.click(mgr, found["selector"], by="css", session_id=session_id)
    if not res.get("ok"):
        return res
    return ok(clicked=True, text=found["text"])


@safe_op
async def type_by_text(
    mgr: SessionManager,
    label: str,
    text: str,
    exact: bool = False,
    session_id: Optional[str] = None,
) -> dict[str, Any]:
    """Find an input by its label/placeholder and type into it."""
    session = await mgr.get(session_id)
    async with session.lock:
        found = await _find_by_text(session, label, None, exact)
    if not found.get("found"):
        return ok(typed=False, found=False)
    res = await interact.type_text(
        mgr, found["selector"], text=text, by="css", session_id=session_id
    )
    if not res.get("ok"):
        return res
    return ok(typed=True)
