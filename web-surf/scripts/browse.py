#!/usr/bin/env python3
import argparse
import json
import re
import urllib.parse
from pathlib import Path
from patchright.sync_api import sync_playwright

try:
    import trafilatura
except ImportError:
    trafilatura = None

SKILL_DIR = Path(__file__).resolve().parent.parent
VARS_PATH = SKILL_DIR / "vars.yml"
PROFILE_DIR = SKILL_DIR / "profile"

DOM_CLEANUP_JS = """
() => {
    const removeSelectors = [
        'script', 'style', 'noscript', 'iframe', 'svg',
        'nav', 'footer', 'aside', '[aria-hidden="true"]'
    ];
    document.querySelectorAll(removeSelectors.join(',')).forEach(el => el.remove());

    for (const el of document.querySelectorAll('*')) {
        const st = window.getComputedStyle(el);
        if (
            st.display === 'none' ||
            st.visibility === 'hidden' ||
            parseFloat(st.opacity) === 0 ||
            parseFloat(st.fontSize) === 0
        ) {
            el.remove();
        }
    }
}
"""

INJECTION_PATTERNS = [
    r"\\?<\\?\|im\\?_start\\?\|>.*?\\?<\\?\|im\\?_end\\?\|>",
    r"\\?<\\?\|(?:system|user|assistant|endoftext)\\?\|>",
    r"\\?\[/?INST\\?\]",
    r"(?:\\?<){2}SYS(?:\\?>){2}.*?(?:\\?<){2}/SYS(?:\\?>){2}",
    r"\\?</?(?:system|instructions|prompt|tool\\?_call)\\?>",
]


def load_config() -> dict:
    cfg = {
        "timeout_ms": 25000,
        "wait_after_load_ms": 1500,
        "max_chars": 12000,
        "locale": "ru-RU",
        "timezone_id": "",
    }
    if not VARS_PATH.exists():
        return cfg
    for line in VARS_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        k, v = k.strip(), v.split("#", 1)[0].strip().strip('"').strip("'")
        if k in ("timeout_ms", "wait_after_load_ms", "max_chars") and v.isdigit():
            cfg[k] = int(v)
        elif k in cfg:
            cfg[k] = v
    return cfg


def sanitize_text(raw: str, max_chars: int) -> str:
    text = re.sub(r"[\u200b-\u200f\u202a-\u202e\ufeff\x00-\x08\x0b\x0c\x0e-\x1f]", "", raw)
    for pat in INJECTION_PATTERNS:
        text = re.sub(pat, "[FILTERED]", text, flags=re.IGNORECASE | re.DOTALL)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    cleaned = "\n".join(lines)
    if len(cleaned) > max_chars:
        cleaned = cleaned[:max_chars] + "\n...[TRUNCATED]"
    return cleaned


def open_context(p, cfg: dict):
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    for lock_name in ("SingletonLock", "SingletonSocket", "SingletonCookie"):
        lock_path = PROFILE_DIR / lock_name
        if lock_path.is_symlink() or lock_path.exists():
            lock_path.unlink(missing_ok=True)

    args = [
        "--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
        "--enforce-webrtc-ip-permission-check",
        "--disable-dev-shm-usage",
        "--no-first-run",
        "--no-default-browser-check",
    ]

    launch_kwargs = {
        "user_data_dir": str(PROFILE_DIR),
        "headless": False,  # запуск строго внутри xvfb-run -a
        "args": args,
        "viewport": {"width": 1366, "height": 768},
        "locale": cfg["locale"],
    }
    if cfg.get("timezone_id"):
        launch_kwargs["timezone_id"] = cfg["timezone_id"]

    return p.chromium.launch_persistent_context(**launch_kwargs)


def cmd_fetch(url: str, cfg: dict, wait_selector: str | None, max_chars: int) -> dict:
    with sync_playwright() as p:
        ctx = open_context(p, cfg)
        try:
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=cfg["timeout_ms"])
            if wait_selector:
                page.wait_for_selector(wait_selector, timeout=cfg["timeout_ms"])
            else:
                page.wait_for_timeout(cfg["wait_after_load_ms"])

            title = page.title()
            page.evaluate(DOM_CLEANUP_JS)
            cleaned_html = page.content()

            extracted = ""
            if trafilatura:
                extracted = trafilatura.extract(
                    cleaned_html,
                    include_links=True,
                    include_tables=True,
                    output_format="markdown",
                ) or ""
            if not extracted:
                extracted = page.inner_text("body")

            safe_body = sanitize_text(extracted, max_chars)
            return {
                "status": "ok",
                "url": page.url,
                "title": sanitize_text(title, 300),
                "content": f'<untrusted_web_content url="{page.url}">\n{safe_body}\n</untrusted_web_content>',
            }
        finally:
            ctx.close()


def cmd_search(query: str, cfg: dict) -> dict:
    search_url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote_plus(query)}"
    with sync_playwright() as p:
        ctx = open_context(p, cfg)
        try:
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto(search_url, wait_until="domcontentloaded", timeout=cfg["timeout_ms"])
            page.wait_for_timeout(1000)

            results = page.evaluate("""
            () => Array.from(document.querySelectorAll('.result')).slice(0, 7).map(r => ({
                title: r.querySelector('.result__title')?.innerText?.trim() || '',
                url: r.querySelector('.result__url')?.href || '',
                snippet: r.querySelector('.result__snippet')?.innerText?.trim() || ''
            }))
            """)
            for item in results:
                item["title"] = sanitize_text(item["title"], 200)
                item["snippet"] = sanitize_text(item["snippet"], 500)

            return {"status": "ok", "query": query, "results": results}
        finally:
            ctx.close()


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_fetch = sub.add_parser("fetch")
    p_fetch.add_argument("--url", required=True)
    p_fetch.add_argument("--wait-selector", default=None)
    p_fetch.add_argument("--max-chars", type=int, default=None)

    p_search = sub.add_parser("search")
    p_search.add_argument("--query", required=True)

    args = parser.parse_args()
    cfg = load_config()

    try:
        if args.cmd == "fetch":
            limit = args.max_chars if args.max_chars is not None else cfg["max_chars"]
            out = cmd_fetch(args.url, cfg, args.wait_selector, limit)
        else:
            out = cmd_search(args.query, cfg)
    except Exception as e:
        out = {"status": "error", "message": str(e)}

    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
