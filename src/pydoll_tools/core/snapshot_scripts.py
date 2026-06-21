"""JavaScript builders used by the `understand` ops to summarize a page for an AI agent.

Each function returns a self-contained ``return``-style script body for
``tab.execute_script``. Parameters are embedded as JSON literals (pydoll does not bind
``arguments`` unless an element is passed). Pure strings — no package imports.
"""

from __future__ import annotations

import json

# Shared helper appended to scripts that need a robust unique CSS selector.
_CSS_PATH = r"""
function cssPath(el) {
  if (el.id) return '#' + CSS.escape(el.id);
  const parts = [];
  while (el && el.nodeType === 1 && parts.length < 5) {
    let sel = el.nodeName.toLowerCase();
    if (el.classList && el.classList.length) {
      sel += '.' + Array.from(el.classList).slice(0, 2).map(c => CSS.escape(c)).join('.');
    }
    const parent = el.parentNode;
    if (parent) {
      const sibs = Array.from(parent.children).filter(c => c.nodeName === el.nodeName);
      if (sibs.length > 1) sel += ':nth-of-type(' + (sibs.indexOf(el) + 1) + ')';
    }
    parts.unshift(sel);
    el = el.parentElement;
  }
  return parts.join(' > ');
}
"""


def interactive_elements_js(limit: int, viewport_only: bool) -> str:
    return (
        _CSS_PATH
        + f"const LIMIT = {int(limit)};\nconst VIEWPORT_ONLY = {json.dumps(bool(viewport_only))};\n"
        + r"""
const SEL = 'a[href], button, input, select, textarea, [role=button], [role=link],' +
  '[role=tab], [role=menuitem], [role=checkbox], [role=radio], [onclick], [contenteditable=""],' +
  '[contenteditable=true]';
const out = [];
const seen = new Set();
for (const el of document.querySelectorAll(SEL)) {
  if (out.length >= LIMIT) break;
  if (seen.has(el)) continue;
  seen.add(el);
  const rect = el.getBoundingClientRect();
  const style = getComputedStyle(el);
  const visible = rect.width > 0 && rect.height > 0 &&
    style.visibility !== 'hidden' && style.display !== 'none';
  if (!visible) continue;
  if (VIEWPORT_ONLY && (rect.bottom < 0 || rect.top > innerHeight)) continue;
  const label = (el.getAttribute('aria-label') || el.innerText || el.value ||
    el.getAttribute('placeholder') || el.getAttribute('alt') || el.getAttribute('title') || ''
  ).trim().slice(0, 120);
  out.push({
    index: out.length,
    tag: el.nodeName.toLowerCase(),
    role: el.getAttribute('role') || (el.type || el.nodeName.toLowerCase()),
    label: label,
    selector: cssPath(el),
    type: el.type || null,
    enabled: !el.disabled,
  });
}
return JSON.stringify(out);
"""
    )


def read_page_js(scope: str | None) -> str:
    return f"const SCOPE = {json.dumps(scope)};\n" + r"""
let root = null;
if (SCOPE) { try { root = document.querySelector(SCOPE); } catch (e) {} }
if (!root) root = document.querySelector('main, article, [role=main]');
if (!root) {
  let best = document.body, bestScore = 0;
  for (const el of document.querySelectorAll('article, section, .content, #content, main, div')) {
    const len = (el.innerText || '').length;
    const links = el.querySelectorAll('a').length;
    const score = len - links * 40;  // penalize link-heavy nav blocks
    if (score > bestScore) { bestScore = score; best = el; }
  }
  root = best;
}
const text = (root.innerText || '').replace(/\n{3,}/g, '\n\n').trim();
return JSON.stringify({ title: document.title, text: text.slice(0, 20000) });
"""


DESCRIBE_PAGE = r"""
const headings = [];
for (const h of document.querySelectorAll('h1, h2, h3, h4, h5, h6')) {
  const t = (h.innerText || '').trim();
  if (t) headings.push({ level: parseInt(h.nodeName.substring(1)), text: t.slice(0, 160) });
}
return JSON.stringify({
  title: document.title,
  url: location.href,
  headings: headings.slice(0, 100),
  counts: {
    links: document.querySelectorAll('a[href]').length,
    forms: document.forms.length,
    images: document.images.length,
    inputs: document.querySelectorAll('input, textarea, select').length,
    buttons: document.querySelectorAll('button, [role=button]').length,
  },
});
"""


def find_by_text_js(text: str, role: str | None, exact: bool) -> str:
    return (
        _CSS_PATH
        + f"const NEEDLE = {json.dumps((text or '').strip().lower())};\n"
        + f"const ROLE = {json.dumps(role)};\nconst EXACT = {json.dumps(bool(exact))};\n"
        + r"""
const SEL = 'a, button, input, select, textarea, label, [role=button], [role=link],' +
  '[role=tab], [role=menuitem], [onclick]';
let best = null, bestScore = 1e9;
for (const el of document.querySelectorAll(SEL)) {
  if (ROLE && (el.getAttribute('role') || el.nodeName.toLowerCase()) !== ROLE) continue;
  const rect = el.getBoundingClientRect();
  if (rect.width === 0 || rect.height === 0) continue;
  const label = (el.getAttribute('aria-label') || el.innerText || el.value ||
    el.getAttribute('placeholder') || el.getAttribute('title') || '').trim().toLowerCase();
  if (!label) continue;
  let ok = false, score = 0;
  if (EXACT) { ok = label === NEEDLE; }
  else if (label === NEEDLE) { ok = true; }
  else if (label.includes(NEEDLE)) { ok = true; score = label.length - NEEDLE.length; }
  if (ok && score < bestScore) { bestScore = score; best = el; }
}
if (!best) return JSON.stringify({ found: false });
const token = 'pd' + Math.floor(performance.now() * 1000).toString(36);
best.setAttribute('data-pydoll-id', token);
return JSON.stringify({
  found: true,
  selector: '[data-pydoll-id="' + token + '"]',
  tag: best.nodeName.toLowerCase(),
  text: (best.innerText || best.value || '').trim().slice(0, 120),
});
"""
    )
