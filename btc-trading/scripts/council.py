#!/usr/bin/env python3
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPTS_DIR.parent
ENV_PATH = Path.home() / ".hermes" / ".env"
MODELS_CFG = SKILL_DIR / "models.json"
SETUPS_PATH = SKILL_DIR / "setups.yaml"
CONTEXT_PATH = Path("/tmp/btc_trade_context.json")
LOGS_DIR = SKILL_DIR / "logs"

SUBAGENT_PROMPT = (
    "You are an independent crypto derivatives analyst. You are provided with:\n"
    "1. Live BTCUSDT snapshot (price, OI and 1h/4h changes, Funding, retail vs top-trader L/S ratio, 4h/24h futures CVD, position within 24h range).\n"
    "2. Fresh posts from monitored Telegram channels.\n"
    "3. Current key levels and thesis from setups.yaml.\n\n"
    "Task: Assess the most likely short-term BTCUSDT price move (where liquidity/stops are targeted) and check whether channel ideas are confirmed by real derivatives metrics.\n\n"
    "Respond strictly in this structure (concise, under 180 words):\n"
    "- DIRECTION: [LONG / SHORT / RANGE — stop hunt above or below]\n"
    "- CHANNEL SETUP CHECK: [aligned with OI/CVD or fading the crowd]\n"
    "- KEY DRIVER: [1-2 sentences citing OI, Funding, CVD, and L/S numbers]\n"
    "- MAIN RISK / INVALIDATION: [exact price level or candle close that breaks the thesis]"
)


def load_env():
    if not ENV_PATH.exists():
        return
    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def run_json_script(script_name: str) -> dict:
    script_path = SCRIPTS_DIR / script_name
    if not script_path.exists():
        return {"status": "error", "message": f"Script {script_name} not found"}
    res = subprocess.run([sys.executable, str(script_path)], capture_output=True, text=True)
    if res.returncode != 0:
        return {"status": "error", "message": res.stderr.strip() or f"Exit code {res.returncode}"}
    try:
        return json.loads(res.stdout)
    except Exception as e:
        return {"status": "error", "message": f"Invalid JSON from {script_name}: {e}", "raw": res.stdout[:300]}


def build_context() -> dict:
    market = run_json_script("get_btc_market.py")
    channels_raw = run_json_script("fetch_channels.py")
    setups_raw = SETUPS_PATH.read_text(encoding="utf-8") if SETUPS_PATH.exists() else ""

    bundle = {
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "market": market,
        "channels_data": channels_raw,
        "setups_yaml": setups_raw,
    }
    CONTEXT_PATH.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    return bundle


def call_subagent(cfg: dict, user_payload: str) -> dict:
    name = cfg.get("name", cfg.get("model", "unknown"))
    model = cfg["model"]
    api_type = cfg.get("api_type", "openai")
    base_url = cfg["base_url"].rstrip("/")
    api_key = os.getenv(cfg["key_env"], "")

    if not api_key:
        return {"name": name, "model": model, "status": "error", "text": f"Env var {cfg['key_env']} is not set"}

    try:
        extra_headers = dict(cfg.get("headers", {}))
        if "nano-gpt.com" in base_url and "User-Agent" not in extra_headers:
            extra_headers["User-Agent"] = "Mozilla/5.0"

        if api_type == "gemini":
            url = f"{base_url}/models/{model}:generateContent"
            body = {
                "contents": [{"parts": [{"text": f"{SUBAGENT_PROMPT}\n\nDATA:\n{user_payload}"}]}],
                "generationConfig": {"temperature": 0.2, "maxOutputTokens": 600},
            }
            headers = {
                "Content-Type": "application/json",
                "x-goog-api-key": api_key,
                **extra_headers,
            }
        else:
            url = f"{base_url}/chat/completions"
            body = {
                "model": model,
                "messages": [
                    {"role": "system", "content": SUBAGENT_PROMPT},
                    {"role": "user", "content": user_payload},
                ],
                "temperature": 0.2,
                "max_tokens": 600,
            }
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
                **extra_headers,
            }

        req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers)
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if api_type == "gemini":
                text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            else:
                text = data["choices"][0]["message"]["content"].strip()
            return {"name": name, "model": model, "status": "ok", "text": text}

    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="ignore")[:300]
        return {"name": name, "model": model, "status": "error", "text": f"HTTP {e.code}: {err_body}"}
    except Exception as e:
        return {"name": name, "model": model, "status": "error", "text": str(e)}


def main():
    load_env()

    if "--prepare" in sys.argv:
        bundle = build_context()
        print(json.dumps({
            "status": "ok",
            "context_file": str(CONTEXT_PATH),
            "mark_price": bundle.get("market", {}).get("mark_price"),
            "channels_count": len(bundle.get("channels_data", {}).get("channels", [])),
        }, ensure_ascii=False, indent=2))
        return

    if not MODELS_CFG.exists():
        print(json.dumps({"status": "error", "message": f"Config not found: {MODELS_CFG}"}, ensure_ascii=False))
        return

    if not CONTEXT_PATH.exists() or "--fresh" in sys.argv:
        context_data = build_context()
    else:
        context_data = json.loads(CONTEXT_PATH.read_text(encoding="utf-8"))

    models_data = json.loads(MODELS_CFG.read_text(encoding="utf-8"))
    active_agents = [m for m in models_data.get("subagents", []) if m.get("enabled", True)]

    if not active_agents:
        print(json.dumps({"status": "error", "message": "No subagents with enabled: true in models.json"}, ensure_ascii=False))
        return

    compact_payload = json.dumps(context_data, ensure_ascii=False, indent=2)

    with ThreadPoolExecutor(max_workers=len(active_agents)) as pool:
        futures = [pool.submit(call_subagent, cfg, compact_payload) for cfg in active_agents]
        results = [f.result() for f in futures]

    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log_file = LOGS_DIR / f"{ts}_BTCUSDT.md"

    md_lines = [
        f"# BTCUSDT Raw Council Dump - {ts}",
        "",
        "## 1. Market Snapshot (Binance Futures)",
        json.dumps(context_data.get("market", {}), ensure_ascii=False, indent=2),
        "",
        "## 2. Channel Posts",
    ]

    channels = context_data.get("channels_data", {}).get("channels", [])
    if not channels:
        md_lines.append("No fresh channel posts retrieved.")
    else:
        for ch in channels:
            md_lines.append(f"### Channel: {ch.get('channel')} ({ch.get('status')})")
            for p in ch.get("fresh_btc_posts", []):
                md_lines.append(f"- **[FRESH] {p.get('date', '')}**: {p.get('text', '')}")
            for p in ch.get("older_btc_context", []):
                md_lines.append(f"- **[CONTEXT] {p.get('date', '')}**: {p.get('text', '')}")
            md_lines.append("")

    for idx, res in enumerate(results, start=1):
        md_lines.extend([
            f"## {idx + 2}. Subagent {idx} - {res['name']} ({res['model']})",
            res["text"],
            "",
        ])

    log_file.write_text("\n".join(md_lines), encoding="utf-8")

    print(json.dumps({
        "status": "ok",
        "log_file": str(log_file),
        "subagents": results,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
