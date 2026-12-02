# Data Sources — council.py Coverage

## What council.py --prepare fetches

| Source | Data | Notes |
|--------|------|-------|
| Binance Futures API | Mark price, 24h range, OI (BTC + USD), OI 1h/4h delta, Funding 8h | Direct REST calls |
| Binance Futures API | L/S Ratio (global accounts + top traders) | Accounts vs positions |
| Binance Futures API | Futures CVD (cumulative volume delta) 4h and 24h | Buy/sell pressure bias |
| Telegram (web scrape) | Fresh BTC posts from tracked channels (`t.me/s/...`) | Filtered by age (< 48h = FRESH, 2-7d = OLD_CONTEXT) |
| Local file | `setups.yaml` — global context, tactical setups, archive | Read as-is, not modified |

## What council.py does NOT fetch

If the user asks for these, say honestly that the script does not pull them and offer to check manually:

| Data | Why missing | Manual check alternative |
|------|-------------|--------------------------|
| Spot orderbook depth (bids/asks) | Not in Binance Futures scope, council.py is derivatives-first | Binance spot book or TradingView DOM |
| Spot volume (BTC/USDT) | Same — scope decision | CoinMarketCap, CoinGecko, or Binance spot ticker |
| Liquidations (long/short cascade heatmap) | Not in the script; requires websocket or Coinalyze-type aggregator | Coinglass liquidation heatmap, Binance liquidation feed |
| BTC Dominance (BTC.D) | Macro metric, not per-symbol | TradingView BTC.D or CoinMarketCap dominance widget |
| COT (Commitment of Traders) | Bitcoin futures on CME, not Binance; weekly data | CFTC website or Coinalyze |
| Orderflow / Footprint charts | Requires third-party (Exocharts, Coinalyze, TSVIZ) | Screenshot from user |

## When to supplement manually

- **User sends a chart/screenshot** → use `vision_chart.py` per skill section 3.
- **Liquidations heatmap** matters most near extremes (price near 24h high/low + OI diverging) — user can share a Coinglass screenshot.
- **Depth book** useful at resistance/support tests — user can paste bid/ask stack.
- **BTC.D trend** is relevant for altcoin season analysis, not for BTC/USDT standalone entries.
