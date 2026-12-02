#!/usr/bin/env python3
import json
import urllib.request
import sys

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
FAPI = "https://fapi.binance.com"

def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=8) as resp:
        return json.loads(resp.read().decode("utf-8"))

def get_market_snapshot(symbol="BTCUSDT"):
    try:
        prem = fetch_json(f"{FAPI}/fapi/v1/premiumIndex?symbol={symbol}")
        mark_price = float(prem["markPrice"])
        funding_rate = float(prem["lastFundingRate"]) * 100

        # Текущий OI и история OI (1h, 5 баров = 4 часа назад)
        oi_now_data = fetch_json(f"{FAPI}/fapi/v1/openInterest?symbol={symbol}")
        oi_btc = float(oi_now_data["openInterest"])

        oi_hist = fetch_json(f"{FAPI}/futures/data/openInterestHist?symbol={symbol}&period=1h&limit=5")
        oi_change_1h_pct = 0.0
        oi_change_4h_pct = 0.0
        if len(oi_hist) >= 2:
            prev_1h = float(oi_hist[-2]["sumOpenInterest"])
            curr = float(oi_hist[-1]["sumOpenInterest"])
            oi_change_1h_pct = ((curr - prev_1h) / prev_1h) * 100
        if len(oi_hist) >= 5:
            prev_4h = float(oi_hist[0]["sumOpenInterest"])
            curr = float(oi_hist[-1]["sumOpenInterest"])
            oi_change_4h_pct = ((curr - prev_4h) / prev_4h) * 100

        # L/S Ratio: все аккаунты vs топ-трейдеры (по позициям)
        ls_global = fetch_json(f"{FAPI}/futures/data/globalLongShortAccountRatio?symbol={symbol}&period=1h&limit=1")
        ls_ratio = float(ls_global[0]["longShortRatio"]) if ls_global else 1.0

        ls_top = fetch_json(f"{FAPI}/futures/data/topLongShortPositionRatio?symbol={symbol}&period=1h&limit=1")
        top_ls_ratio = float(ls_top[0]["longShortRatio"]) if ls_top else 1.0

        # Фьючерсные свечи 1h (24 шт): реальный Taker Buy vs Taker Sell (CVD)
        klines = fetch_json(f"{FAPI}/fapi/v1/klines?symbol={symbol}&interval=1h&limit=24")
        high_24h = max(float(k[2]) for k in klines)
        low_24h = min(float(k[3]) for k in klines)

        taker_buy_24h = sum(float(k[9]) for k in klines)
        total_vol_24h = sum(float(k[5]) for k in klines)
        taker_sell_24h = total_vol_24h - taker_buy_24h
        delta_24h = taker_buy_24h - taker_sell_24h

        # Локальная дельта за последние 4 часа
        taker_buy_4h = sum(float(k[9]) for k in klines[-4:])
        total_vol_4h = sum(float(k[5]) for k in klines[-4:])
        delta_4h = taker_buy_4h - (total_vol_4h - taker_buy_4h)

        range_span = high_24h - low_24h
        pos_in_range_pct = ((mark_price - low_24h) / range_span * 100) if range_span > 0 else 50.0

        return {
            "status": "ok",
            "symbol": symbol,
            "mark_price": round(mark_price, 2),
            "range_24h": [round(low_24h, 2), round(high_24h, 2)],
            "position_in_24h_range_pct": round(pos_in_range_pct, 1),
            "funding_8h_pct": round(funding_rate, 4),
            "open_interest": {
                "btc": round(oi_btc, 2),
                "usd_mln": round((oi_btc * mark_price) / 1_000_000, 2),
                "change_1h_pct": round(oi_change_1h_pct, 2),
                "change_4h_pct": round(oi_change_4h_pct, 2)
            },
            "ls_ratio": {
                "global_accounts": round(ls_ratio, 2),
                "top_traders_positions": round(top_ls_ratio, 2)
            },
            "futures_cvd": {
                "delta_24h_btc": round(delta_24h, 2),
                "delta_4h_btc": round(delta_4h, 2),
                "bias_4h": "BUY_PRESSURE" if delta_4h > 0 else "SELL_PRESSURE",
                "bias_24h": "BUY_PRESSURE" if delta_24h > 0 else "SELL_PRESSURE"
            }
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}

if __name__ == "__main__":
    sym = sys.argv[1].upper() if len(sys.argv) > 1 else "BTCUSDT"
    print(json.dumps(get_market_snapshot(sym), ensure_ascii=False, indent=2))
