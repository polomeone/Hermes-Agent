#!/usr/bin/env python3
import argparse
import json
import os
import signal
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

HERMES_HOME = Path(os.environ.get("HERMES_HOME", Path.home() / ".hermes"))
ENV_FILE = HERMES_HOME / ".env"
STATE_DIR = HERMES_HOME / "state" / "alerts"
HEADERS = {"User-Agent": "Mozilla/5.0"}


def normalize_symbol(symbol: str) -> str:
    sym = symbol.upper().replace("-", "").replace("/", "").strip()
    if sym.isalnum() and not sym.endswith(("USDT", "USDC")):
        sym += "USDT"
    return sym


def make_watch_id(symbol: str, target: float) -> str:
    target_tag = f"{target:g}".replace(".", "_")
    return f"{symbol}_{target_tag}"


def load_env() -> dict:
    env = dict(os.environ)
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    return env


def get_price(symbol: str) -> tuple[float, str]:
    sym = normalize_symbol(symbol)
    try:
        url = f"https://fapi.binance.com/fapi/v1/ticker/price?symbol={sym}"
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=8) as resp:
            return float(json.loads(resp.read().decode())["price"]), "Binance Futures"
    except Exception:
        url = f"https://api.bybit.com/v5/market/tickers?category=linear&symbol={sym}"
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode())
            return float(data["result"]["list"][0]["lastPrice"]), "Bybit Linear"


def send_telegram(text: str) -> None:
    env = load_env()
    token = env.get("TELEGRAM_BOT_TOKEN") or env.get("TG_BOT_TOKEN")
    chat_id = (
        env.get("TELEGRAM_ALLOWED_USERS")
        or env.get("TELEGRAM_CHAT_ID")
        or env.get("OWNER_ID")
    )
    if not token or not chat_id:
        raise RuntimeError("TELEGRAM_BOT_TOKEN or CHAT_ID not found in .env")
    chat_id = chat_id.split(",")[0].strip()

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode()
    req = urllib.request.Request(url, data=payload, method="POST")
    with urllib.request.urlopen(req, timeout=10) as resp:
        resp.read()


def parse_until(val: str) -> float:
    now = datetime.now()
    val = val.strip().lower()
    if val.endswith("h") and val[:-1].isdigit():
        return (now + timedelta(hours=int(val[:-1]))).timestamp()
    if val.endswith("m") and val[:-1].isdigit():
        return (now + timedelta(minutes=int(val[:-1]))).timestamp()
    if ":" in val:
        hh, mm = map(int, val.split(":", 1))
        dt = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if dt <= now:
            dt += timedelta(days=1)
        return dt.timestamp()
    raise ValueError(f"Invalid --until format: {val} (expected HH:MM, 4h, or 30m)")


def parse_interval(val: str) -> int:
    val = val.strip().lower()
    if val.endswith("h") and val[:-1].isdigit():
        return int(val[:-1]) * 3600
    if val.endswith("m") and val[:-1].isdigit():
        return int(val[:-1]) * 60
    if val.isdigit():
        return int(val)
    raise ValueError(f"Invalid --interval format: {val} (expected 15m, 1h, etc.)")


def parse_zone(zone_val: str | None, target: float) -> float:
    if not zone_val:
        return round(target * 0.0015, 6)
    val = str(zone_val).strip()
    if val.endswith("%"):
        return round(target * (float(val[:-1]) / 100.0), 6)
    return float(val)


def pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def kill_meta_file(meta_file: Path) -> None:
    if not meta_file.exists():
        return
    try:
        meta = json.loads(meta_file.read_text(encoding="utf-8"))
        pid = int(meta.get("pid", 0))
        if pid and pid_alive(pid):
            os.kill(pid, signal.SIGTERM)
            time.sleep(0.1)
    except Exception:
        pass
    meta_file.unlink(missing_ok=True)


def cmd_set(args) -> None:
    sym = normalize_symbol(args.symbol)
    cur, source = get_price(sym)
    target = float(args.target)
    zone = parse_zone(args.zone, target)

    if abs(target - cur) <= zone:
        print(f"{sym} is already in target zone: current {cur:g} ({source}), target {target:g} (±{zone:g}$).")
        return

    direction = "up" if target > cur else "down"
    deadline_ts = parse_until(args.until)
    interval_sec = parse_interval(args.interval)
    watch_id = make_watch_id(sym, target)

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    meta_file = STATE_DIR / f"{watch_id}.json"
    kill_meta_file(meta_file)

    proc = subprocess.Popen(
        [
            sys.executable,
            str(Path(__file__).resolve()),
            "_worker",
            "--watch-id", watch_id,
            "--symbol", sym,
            "--target", str(target),
            "--direction", direction,
            "--zone", str(zone),
            "--interval", str(interval_sec),
            "--deadline", str(deadline_ts),
            "--note", args.note or "",
        ],
        start_new_session=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    until_str = datetime.fromtimestamp(deadline_ts).strftime("%Y-%m-%d %H:%M")
    meta = {
        "pid": proc.pid,
        "watch_id": watch_id,
        "symbol": sym,
        "target": target,
        "direction": direction,
        "zone": zone,
        "interval": args.interval,
        "until": until_str,
        "note": args.note or "",
    }
    meta_file.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        f"Alert set: {sym} -> {target:g} (±{zone:g}$) | "
        f"current {cur:g} ({source}) | step {args.interval} | until {until_str}"
    )


def cmd_worker(args) -> None:
    meta_file = STATE_DIR / f"{args.watch_id}.json"
    my_pid = os.getpid()
    try:
        while True:
            now = time.time()
            if now >= args.deadline:
                break

            sleep_for = min(args.interval, max(1.0, args.deadline - now))
            time.sleep(sleep_for)

            if time.time() > args.deadline + 5:
                break

            try:
                price, source = get_price(args.symbol)
            except Exception:
                continue

            hit = (
                price <= (args.target + args.zone)
                if args.direction == "down"
                else price >= (args.target - args.zone)
            )

            if hit:
                note = f"\nNote: {args.note}" if args.note else ""
                send_telegram(
                    f"⚡ {args.symbol} reached {args.target:g}\n"
                    f"Current price: {price:g} ({source}){note}"
                )
                break
    finally:
        if meta_file.exists():
            try:
                current_pid = json.loads(meta_file.read_text(encoding="utf-8")).get("pid")
                if current_pid == my_pid:
                    meta_file.unlink(missing_ok=True)
            except Exception:
                pass


def cmd_status(_args) -> None:
    if not STATE_DIR.exists():
        print("No active price alerts.")
        return
    found = False
    for f in sorted(STATE_DIR.glob("*.json")):
        try:
            meta = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if pid_alive(meta.get("pid", 0)):
            found = True
            print(
                f"{meta['symbol']} -> {meta['target']:g} (±{meta['zone']:g}$) | "
                f"step {meta['interval']} | until {meta['until']} | {meta['note']}"
            )
        else:
            f.unlink(missing_ok=True)
    if not found:
        print("No active price alerts.")


def cmd_stop(args) -> None:
    if not STATE_DIR.exists():
        print("No active price alerts.")
        return
    is_all = args.symbol.upper() == "ALL"
    sym_filter = None if is_all else normalize_symbol(args.symbol)
    stopped = []

    for f in sorted(STATE_DIR.glob("*.json")):
        try:
            meta = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            f.unlink(missing_ok=True)
            continue

        file_sym = meta.get("symbol", f.stem.split("_")[0])
        file_target = float(meta.get("target", 0))

        if not is_all and file_sym != sym_filter:
            continue
        if args.target is not None and abs(file_target - float(args.target)) > 1e-9:
            continue

        kill_meta_file(f)
        stopped.append(f"{file_sym}@{file_target:g}")

    print(f"Stopped: {', '.join(stopped)}" if stopped else "No active price alerts.")


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)

    p_set = sub.add_parser("set")
    p_set.add_argument("--symbol", required=True, help="BTCUSDT, SUIUSDT, etc.")
    p_set.add_argument("--target", type=float, required=True)
    p_set.add_argument("--until", required=True, help="HH:MM (e.g. 20:00) or 4h")
    p_set.add_argument("--interval", default="15m", help="15m, 1h, etc.")
    p_set.add_argument("--zone", default=None, help="Tolerance in $ (e.g. 100 or 0.02) or %% (0.2%%)")
    p_set.add_argument("--note", default="")
    p_set.set_defaults(func=cmd_set)

    p_work = sub.add_parser("_worker")
    p_work.add_argument("--watch-id", required=True)
    p_work.add_argument("--symbol", required=True)
    p_work.add_argument("--target", type=float, required=True)
    p_work.add_argument("--direction", required=True)
    p_work.add_argument("--zone", type=float, required=True)
    p_work.add_argument("--interval", type=int, required=True)
    p_work.add_argument("--deadline", type=float, required=True)
    p_work.add_argument("--note", default="")
    p_work.set_defaults(func=cmd_worker)

    p_st = sub.add_parser("status")
    p_st.set_defaults(func=cmd_status)

    p_stop = sub.add_parser("stop")
    p_stop.add_argument("symbol", nargs="?", default="ALL", help="BTCUSDT, SUIUSDT, or ALL")
    p_stop.add_argument("--target", type=float, default=None, help="Optional specific target price to stop")
    p_stop.set_defaults(func=cmd_stop)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
