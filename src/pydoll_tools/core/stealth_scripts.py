"""Stealth evasion JavaScript and a pool of realistic device profiles.

Pure data — no imports — so it can be used from ``session.py`` (bootstrap) and the
stealth ops without circular imports. The evasion bundle is injected via CDP
``Page.addScriptToEvaluateOnNewDocument`` so it runs before page scripts on every
document, surviving navigations.
"""

from __future__ import annotations

# Core anti-detection bundle. Idempotent and defensive (wrapped in try/catch).
EVASION_BUNDLE = r"""
(() => {
  const patch = (obj, prop, value) => {
    try { Object.defineProperty(obj, prop, { get: () => value, configurable: true }); }
    catch (e) {}
  };

  // 1. navigator.webdriver -> undefined
  patch(navigator, 'webdriver', undefined);

  // 2. window.chrome.runtime stub
  try {
    if (!window.chrome) window.chrome = {};
    if (!window.chrome.runtime) window.chrome.runtime = {};
  } catch (e) {}

  // 3. permissions.query consistency (notifications == denied when Notification denied)
  try {
    const orig = window.navigator.permissions && window.navigator.permissions.query;
    if (orig) {
      window.navigator.permissions.query = (parameters) =>
        parameters && parameters.name === 'notifications'
          ? Promise.resolve({ state: Notification.permission })
          : orig(parameters);
    }
  } catch (e) {}

  // 4. plugins / mimeTypes look populated
  try {
    if (!navigator.plugins || navigator.plugins.length === 0) {
      const fake = [
        { name: 'Chrome PDF Plugin', filename: 'internal-pdf-viewer' },
        { name: 'Chrome PDF Viewer', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai' },
        { name: 'Native Client', filename: 'internal-nacl-plugin' },
      ];
      patch(navigator, 'plugins', fake);
      patch(navigator, 'mimeTypes', [{ type: 'application/pdf' }]);
    }
  } catch (e) {}

  // 5. WebGL vendor/renderer spoof (only when overrides provided)
  try {
    const V = window.__pydollWebGL;
    if (V) {
      const getParam = WebGLRenderingContext.prototype.getParameter;
      WebGLRenderingContext.prototype.getParameter = function (p) {
        if (p === 37445) return V.vendor;   // UNMASKED_VENDOR_WEBGL
        if (p === 37446) return V.renderer; // UNMASKED_RENDERER_WEBGL
        return getParam.call(this, p);
      };
      if (window.WebGL2RenderingContext) {
        const getParam2 = WebGL2RenderingContext.prototype.getParameter;
        WebGL2RenderingContext.prototype.getParameter = function (p) {
          if (p === 37445) return V.vendor;
          if (p === 37446) return V.renderer;
          return getParam2.call(this, p);
        };
      }
    }
  } catch (e) {}
})();
"""


def fingerprint_script(props: dict) -> str:
    """Build a JS override for navigator props + WebGL, applied on every new document.

    ``props`` may contain: languages (list), platform, hardwareConcurrency,
    deviceMemory, webgl_vendor, webgl_renderer.
    """
    import json

    languages = props.get("languages")
    platform = props.get("platform")
    hardware = props.get("hardware_concurrency")
    memory = props.get("device_memory")
    vendor = props.get("webgl_vendor")
    renderer = props.get("webgl_renderer")

    lines = ["(() => {", "  const patch = (o,p,v)=>{try{Object.defineProperty(o,p,{get:()=>v,configurable:true});}catch(e){}};"]
    if languages:
        lines.append(f"  patch(navigator,'languages',{json.dumps(languages)});")
        if languages:
            lines.append(f"  patch(navigator,'language',{json.dumps(languages[0])});")
    if platform:
        lines.append(f"  patch(navigator,'platform',{json.dumps(platform)});")
    if hardware:
        lines.append(f"  patch(navigator,'hardwareConcurrency',{int(hardware)});")
    if memory:
        lines.append(f"  patch(navigator,'deviceMemory',{int(memory)});")
    if vendor or renderer:
        lines.append(
            "  window.__pydollWebGL="
            + json.dumps({"vendor": vendor or "Intel Inc.", "renderer": renderer or "Intel Iris OpenGL Engine"})
            + ";"
        )
    lines.append("})();")
    return "\n".join(lines)


# A small pool of realistic, internally-consistent device identities.
DEVICE_PROFILES: list[dict] = [
    {
        "name": "win10-chrome",
        "device_type": "desktop",
        "user_agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        ),
        "platform": "Win32",
        "languages": ["en-US", "en"],
        "viewport": {"width": 1920, "height": 1080},
        "hardware_concurrency": 8,
        "device_memory": 8,
        "webgl_vendor": "Google Inc. (NVIDIA)",
        "webgl_renderer": "ANGLE (NVIDIA, NVIDIA GeForce GTX 1660 Direct3D11 vs_5_0 ps_5_0, D3D11)",
        "ua_brands": [
            {"brand": "Chromium", "version": "124"},
            {"brand": "Google Chrome", "version": "124"},
            {"brand": "Not-A.Brand", "version": "99"},
        ],
        "ua_platform": "Windows",
        "mobile": False,
    },
    {
        "name": "macos-chrome",
        "device_type": "desktop",
        "user_agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        ),
        "platform": "MacIntel",
        "languages": ["en-US", "en"],
        "viewport": {"width": 1680, "height": 1050},
        "hardware_concurrency": 10,
        "device_memory": 16,
        "webgl_vendor": "Google Inc. (Apple)",
        "webgl_renderer": "ANGLE (Apple, Apple M1 Pro, OpenGL 4.1)",
        "ua_brands": [
            {"brand": "Chromium", "version": "124"},
            {"brand": "Google Chrome", "version": "124"},
            {"brand": "Not-A.Brand", "version": "99"},
        ],
        "ua_platform": "macOS",
        "mobile": False,
    },
    {
        "name": "linux-chrome",
        "device_type": "desktop",
        "user_agent": (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        ),
        "platform": "Linux x86_64",
        "languages": ["en-US", "en"],
        "viewport": {"width": 1920, "height": 1080},
        "hardware_concurrency": 12,
        "device_memory": 16,
        "webgl_vendor": "Google Inc. (Intel)",
        "webgl_renderer": "ANGLE (Intel, Mesa Intel(R) UHD Graphics 630, OpenGL 4.6)",
        "ua_brands": [
            {"brand": "Chromium", "version": "124"},
            {"brand": "Google Chrome", "version": "124"},
            {"brand": "Not-A.Brand", "version": "99"},
        ],
        "ua_platform": "Linux",
        "mobile": False,
    },
    {
        "name": "android-pixel",
        "device_type": "mobile",
        "user_agent": (
            "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36"
        ),
        "platform": "Linux armv8l",
        "languages": ["en-US", "en"],
        "viewport": {"width": 412, "height": 915},
        "hardware_concurrency": 8,
        "device_memory": 8,
        "webgl_vendor": "Google Inc. (Qualcomm)",
        "webgl_renderer": "ANGLE (Qualcomm, Adreno (TM) 730, OpenGL ES 3.2)",
        "ua_brands": [
            {"brand": "Chromium", "version": "124"},
            {"brand": "Google Chrome", "version": "124"},
            {"brand": "Not-A.Brand", "version": "99"},
        ],
        "ua_platform": "Android",
        "mobile": True,
    },
]
