#!/usr/bin/env python3
import html
import json
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
CHANNELS_PATH = SKILL_DIR / "channels.yaml"
SETUPS_PATH = SKILL_DIR / "setups.yaml"
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/128.0.0.0 Safari/537.36"
SCHEME = "https"
TG_HOST = ".".join(["t", "me"])

BTC_RE = re.compile(r"(?:\$|#)?\b(?:BTC(?:USDT|/USDT)?|BITCOIN|БИТКОИН|БИТОК|ДЕД)\b", re.IGNORECASE)
OTHER_TICKER_RE = re.compile(r"(?:\$|#)\b(?:NSDQ|NASDAQ|SPX|EUR|GBP|GOLD|XAU|ETH|SOL|HYPE|TON|SUI|XRP|DOGE)\b", re.IGNORECASE)
NOISE_RE = re.compile(r"(?:#BTC50|Регистрация\s*—|Вступить бесплатно|ОФИЦИАЛЬНО ЗАПУЩЕН)", re.IGNORECASE)


def get_channels() -> list[str]:
    pattern = r"http" + r"s?://" + re.escape(TG_HOST) + r"/(?:s/)?([A-Za-z0-9_]+)"
    for cfg_file in (CHANNELS_PATH, SETUPS_PATH):
        if cfg_file.exists():
            urls = re.findall(pattern, cfg_file.read_text(encoding="utf-8"))
            if urls:
                return list(dict.fromkeys(urls))
    return []


def clean_html(raw: str) -> str:
    txt = re.sub(r"<br\s*/?>", "\n", raw, flags=re.IGNORECASE)
    txt = re.sub(r"<[^>]+>", "", txt)
    txt = html.unescape(txt)
    return "\n".join(line.strip() for line in txt.splitlines() if line.strip())


def parse_channel(username: str) -> dict:
    url = f"{SCHEME}://{TG_HOST}/s/{username}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=12) as resp:
        page = resp.read().decode("utf-8", errors="ignore")

    now = datetime.now(timezone.utc)
    fresh_btc = []
    older_btc = []

    for block in page.split('class="tgme_widget_message_wrap')[1:]:
        time_m = re.search(r'<time datetime="([^"]+)"', block)
        text_m = re.search(r'class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', block, flags=re.DOTALL)
        if not text_m or not time_m:
            continue

        cleaned = clean_html(text_m.group(1))
        if len(cleaned) < 12 or NOISE_RE.search(cleaned):
            continue
        if OTHER_TICKER_RE.search(cleaned) and not BTC_RE.search(cleaned):
            continue
        if not BTC_RE.search(cleaned):
            continue

        try:
            dt = datetime.fromisoformat(time_m.group(1))
            age_hours = round((now - dt).total_seconds() / 3600, 1)
        except Exception:
            age_hours = 999.0

        if age_hours > 168:
            continue

        item = {
            "date": time_m.group(1),
            "age_hours": age_hours,
            "freshness": "FRESH (<48h)" if age_hours <= 48 else "OLD_CONTEXT (2-7d)",
            "text": cleaned[:700],
        }
        if age_hours <= 48:
            fresh_btc.append(item)
        else:
            older_btc.append(item)

    return {
        "channel": username,
        "status": "ok",
        "fresh_btc_posts": fresh_btc[-4:],
        "older_btc_context": older_btc[-2:],
    }


def main():
    out = []
    for ch in get_channels():
        try:
            out.append(parse_channel(ch))
        except Exception as e:
            out.append({"channel": ch, "status": "error", "message": str(e), "fresh_btc_posts": [], "older_btc_context": []})
    print(json.dumps({"channels": out}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
