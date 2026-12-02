#!/usr/bin/env python3
import base64
import json
import mimetypes
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = Path.home() / ".hermes" / ".env"
MODELS_CFG = SKILL_DIR / "models.json"

PROMPT = (
    "You are a professional crypto market analyst. Analyze the attached BTC/USDT chart.\n"
    "Return STRICTLY valid JSON without markdown formatting:\n"
    "{\n"
    '  "timeframe": "candle timeframe (15m, 1h, 4h, 1D)",\n'
    '  "trend": "Bullish / Bearish / Range",\n'
    '  "key_levels": {\n'
    '    "support": [list_of_prices],\n'
    '    "resistance": [list_of_prices]\n'
    "  },\n"
    '  "poi_entry_zone": [min_price, max_price],\n'
    '  "invalidation_level": structure_invalidation_price,\n'
    '  "summary": "1-2 sentences on key patterns (liquidity sweep, FVG, order block, retest)"\n'
    "}"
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


def analyze(image_path: str):
    load_env()
    if not os.path.exists(image_path):
        return {"status": "error", "message": f"File {image_path} not found"}

    cfg = {
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "key_env": "GEMINI_API_KEY",
        "model": "gemini-3.5-flash-lite",
    }
    if MODELS_CFG.exists():
        cfg.update(json.loads(MODELS_CFG.read_text(encoding="utf-8")).get("vision", {}))

    api_key = os.getenv(cfg["key_env"], "")
    if not api_key:
        return {"status": "fallback", "message": f"{cfg['key_env']} is not set. Falling back to user text."}

    mime_type, _ = mimetypes.guess_type(image_path)
    if not mime_type:
        mime_type = "image/jpeg"

    try:
        with open(image_path, "rb") as f:
            b64_image = base64.b64encode(f.read()).decode("utf-8")

        url = f"{cfg['base_url'].rstrip('/')}/models/{cfg['model']}:generateContent"
        payload = {
            "contents": [{
                "parts": [
                    {"text": PROMPT},
                    {"inline_data": {"mime_type": mime_type, "data": b64_image}}
                ]
            }],
            "generationConfig": {"temperature": 0.2}
        }

        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key}
        )

        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            raw_text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            raw_text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text, flags=re.IGNORECASE)
            parsed = json.loads(raw_text.strip())
            parsed["status"] = "ok"
            return parsed

    except urllib.error.HTTPError as e:
        return {"status": "fallback", "code": e.code, "message": f"Vision HTTP error ({e.code}), falling back to text"}
    except Exception as e:
        return {"status": "fallback", "message": str(e)}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"status": "error", "message": "Usage: vision_chart.py <image_path>"}))
        sys.exit(1)

    print(json.dumps(analyze(sys.argv[1]), ensure_ascii=False, indent=2))
