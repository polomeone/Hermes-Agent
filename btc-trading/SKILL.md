---
name: btc-trading
description: BTC/USDT dual-layer setup desk, market confluence checker, and multi-model consensus analyzer.
category: finance
---

# BTC Trading Desk Protocol (Multi-Model Consensus)

## 1. HARD RULES
- **MANUAL EXECUTION ONLY:** The agent never executes trades. Its role is to filter actionable BTC setups from monitored Telegram channels, cross-check them against live derivatives data (OI, Funding, Futures CVD, L/S Ratio), and deliver a concrete action plan with exact triggers.
- **STATE ISOLATION:** Monitored Telegram channels live in `~/.hermes/skills/btc-trading/channels.yaml`; key levels and active setups live in `~/.hermes/skills/btc-trading/setups.yaml`; vision and subagent models live in `~/.hermes/skills/btc-trading/models.json`. Never modify Python scripts (`*.py`) or this `SKILL.md` during routine analysis.
- **STRICT EXECUTION SEQUENCE** (do not reorder steps):
  1. **Gather Data:** Run `python3 ~/.hermes/skills/btc-trading/scripts/council.py --prepare` and read `/tmp/btc_trade_context.json`.
  1.5. **Verify Channels (scraper fallback):** Read `~/.hermes/skills/btc-trading/channels.yaml` and scrape `https://t.me/s/<username>` for every listed channel — `fetch_channels.py` misses posts tagged `#обзор`, long analytical breakdowns, and posts behind `VIEW IN TELEGRAM`. No single scraper is complete: `web_extract` on t.me/s/ pages returns a rotated/truncated slice that can show stale posts as newest, while plain `curl` can serve a cached page missing the latest ones. Reliable method: `curl` the full HTML with a desktop browser User-Agent, split on `tgme_widget_message_wrap`, extract `data-post` / `<time datetime>` / `tgme_widget_message_text`. Cross-check both sources and union the results. If the user reports a fresh post neither source shows, enumerate post IDs upward (`https://t.me/s/<channel>/<id>` for context, or `web_extract` per ID) until text stops appearing. Never read post text off a single-post page (`t.me/<channel>/<id>`) — its meta description is the channel blurb, not the post. Timebox the dig: if a post's text resists 2–3 extraction methods, report the gap and move on instead of looping.
  2. **Blind Initial Take (BEFORE subagents):** Based on `setups.yaml`, `fresh_btc_posts`, verified channels, and derivatives metrics, form and record your independent initial thesis in your reasoning *before* calling `council.py`.
  3. **Query Subagents:** Run `python3 ~/.hermes/skills/btc-trading/scripts/council.py` to collect subagent verdicts and obtain the generated `log_file` path in `logs/`.
  4. **Final Synthesis:** Compare your initial thesis with the subagent verdicts, append a `## 5. Final Verdict (Main Model)` section to the end of `log_file`, and respond to the user strictly following the 4-block format in Section 4.

## 2. MARKET & CHANNEL READING RULES
- **Channel Filter — Report, Do Not Censor:** Report ALL recent posts from `fresh_btc_posts` (`age_hours <= 48`) in Block 2 for every channel listed in `channels.yaml`. Do not subjectively discard a post as "not a signal" — let the user evaluate it. If a post is a macro overview without a specific entry, state explicitly: *"Fresh overview DD.MM — [core thesis], no concrete setup."* Mention `older_btc_context` posts (2–7 days) only as background targets, never as active entries. If `fresh_btc_posts` is empty across all channels, state clearly: *"No fresh BTC setups in channels — trading strictly off derivatives metrics and setups.yaml."*
- **Market Mechanics (OI + CVD + L/S):**
  - Price rising + falling OI (`change_4h_pct < 0`) = short squeeze (fuel running out). If `ls_ratio.global_accounts > 2.0` near resistance (`position_in_24h_range_pct > 85%`), high risk of rejection and downward stop hunt against longs.
  - Price rising + rising OI (`change_1h_pct > 0` and `change_4h_pct > 0`) + `BUY_PRESSURE` = genuine long accumulation; favor resistance breakout.
  - Price falling + rising OI + `SELL_PRESSURE` = aggressive short buildup.
- **No Hedging or Vague Probabilities:** Never output "55/45" or "could go up or down." Commit to **one primary scenario** with an **exact trigger** (specific timeframe candle close above/below a specific level) and a clear **invalidation level**.
- **STOP-LOSS DIRECTION BY L/S RATIO (CRITICAL CHECK):** An L/S ratio > 2.0 means long accounts outnumber shorts 2-to-1. Long stop-losses sit **BELOW** the market (triggered on drops), while short stop-losses sit **ABOVE** (triggered on rallies). Never confuse the two: a long-heavy crowd does not have its stops above price. When L/S > 2.0 near resistance, the primary trap is a brief upward sweep of short stops followed by a flush downward to liquidate crowded longs.
  - **Pre-Block-1 Ritual:** Before writing Block 1 ("Where the Market Is Being Pulled"), verify aloud in reasoning: *"L/S is X — so longs/shorts outnumber the other side by X. Where are their stops? On the opposite side."*

## 2.4 TIME & CANDLE CLOSE VERIFICATION
- **Check current UTC time before answering:** Run `date -u +"%Y-%m-%d %H:%M:%S %Z"`. Context from `council.py --prepare` may be hours old.
- **Sleep before a scheduled close check, never after:** when waiting for a candle close, put `sleep N` in its own terminal call (or run the wait, then fetch in a fresh call) — piping `curl` immediately after a long `sleep` in the same command can yield an empty response body that breaks the JSON parse. If a Binance `curl` returns an empty body (hit intermittently on `premiumIndex` and `openInterestHist`, not just klines), simply re-run it before diagnosing the endpoint.
- **4h candles close at 00:00, 04:00, 08:00, 12:00, 16:00, and 20:00 UTC.** An intrabar wick past a level is NOT a confirmed breakout or breakdown. Never declare a setup invalidated until the candle closes. Verify actual open/close via `curl -s "https://fapi.binance.com/fapi/v1/klines?symbol=BTCUSDT&interval=4h&limit=2"`.

## 2.5 DATA SOURCE — BINANCE FUTURES ONLY
- **Binance Futures (`fapi.binance.com`)** is the sole authorized price and derivatives source. Never substitute OKX, Bitget, Mudrex, or other exchanges for BTC prices.
- **API Fallback:** If `council.py --prepare` returns `"status": "error"` (SSL timeout / HTTP 451), OR returns `"status": "ok"` but with `mark_price: null` (partial failure — the script succeeded on channels but fetched no price), query Binance Futures directly via terminal:
  1. `curl -s --connect-timeout 5 --max-time 10 "https://fapi.binance.com/fapi/v1/premiumIndex?symbol=BTCUSDT"` (mark price, funding)
  2. `curl -s --connect-timeout 5 --max-time 10 "https://fapi.binance.com/fapi/v1/ticker/24hr?symbol=BTCUSDT"` (24h range, volume, change)
  3. `curl -s --connect-timeout 5 --max-time 10 "https://fapi.binance.com/futures/data/openInterestHist?symbol=BTCUSDT&period=1h&limit=5"` (OI change — compute 1h/4h % from the series; required for the Block-1 fuel line)
  4. `curl -s --connect-timeout 5 --max-time 10 "https://fapi.binance.com/futures/data/globalLongShortAccountRatio?symbol=BTCUSDT&period=1h&limit=3"` and `.../futures/data/takerlongshortRatio?...` (L/S crowd, taker CVD direction)
  Never use spot `api.binance.com` (prone to HTTP 451 blocks on this host). If Binance Futures itself is unreachable, report: *"Data unavailable — Binance Futures API unreachable."*

## 3. CHART VISION & SETUP ARCHIVING
- When the user attaches a chart image, run `python3 ~/.hermes/skills/btc-trading/scripts/vision_chart.py <image_path>`.
- Move expired or invalidated setups (> 7 days old or breached) from `tactical_setups` to `archive` in `setups.yaml`.

## 4. USER RESPONSE FORMAT (CONCISE & ACTIONABLE)
- **Language:** Always write the entire response (including block headers, status labels, and triggers) in the user's language (e.g., Russian when prompted in Russian).
Deliver the response strictly in 4 blocks without filler. **No probability splits ("55/45", "50/50")** — commit to one primary scenario with exact triggers. **One recommendation only, never a menu:** the user explicitly rejects multi-variant outputs ("10 options I don't know how to find"). The action plan contains exactly one direction, one entry trigger, one target, one invalidation — never several candidate entries, alternate levels, or "options to consider". The only permitted second line besides the plan is the invalidation clause.

1. **Where the Market Is Being Pulled (Mechanics):**
   - Price: `$X` (24h range position: `X%` — near high/low).
   - Fuel: OI 1h/4h (`X% / Y%`) + CVD (`BUY/SELL`) + L/S Crowd (`X`) → *1 plain sentence on who is trapped and which side offers the cleanest stop liquidity.*
2. **Fresh Channel Setups (< 48h) & `setups.yaml`:**
   - *<Channel Name from channels.yaml>:* [fresh BTC setup or "no fresh BTC setups; prior context $X from DD.MM"] *(repeat for each channel in `channels.yaml`)*
   - *Active `setups.yaml`:* [setup ID/name, date, direction, status]. *Archive:* [name, date, archive reason].
   - *Confluence:* [whether derivatives metrics confirm or contradict channel/setup bias].
3. **Model Consensus (1 line per returned subagent + main model):**
   - *Main Model:* ...
   - *<Subagent Name>:* ... (repeat for every subagent `council.py` returned — do NOT assume a fixed count; the models.json roster may list 3 or 5)
   - End with the tally (e.g., *5/5 SHORT*) and whether it aligns with the main-model initial thesis.
   - **All-subagents-failed fallback:** if every subagent returned `status: error` (billing 402 / connection reset), do not stall or retry indefinitely — run at most one retry, then report the consensus as unavailable with the error reason in one line, and give the main-model verdict alone with tally *1/1* plus an explicit disclaimer that the multi-model check is missing. Never fabricate subagent verdicts.
4. **Action Plan & Triggers:**
   - **Status:** `[WAIT FOR TRIGGER / MARKET ENTRY / STAND ASIDE]`
   - **Decision Zone:** `$X – $Y` — price corridor where direction resolves (above = scenario A, below = scenario B).
   - **Primary Scenario:** [LONG or SHORT] — enter only on `[specific level + TF candle close]`, target `$X`, invalidation `$Y`.
   - **Alternative (Invalidation):** if `[TF]` closes above/below `$Z`, scenario is void.
   - **Log:** `logs/...`

Metrics NOT fetched by the script (mention only if asked): spot volume, order book depth, liquidation heatmaps, BTC.D, COT.

## On-Demand Price Monitoring & Alerts
- **STRICT PROHIBITION:** NEVER use the built-in `cron` tool, system `crontab`, `systemd`, or custom bash/python polling loops to watch prices.
- **Explain before arming:** when the user asks for a watch/alert, first state the plan (target level(s), interval, deadline, what happens on trigger), then arm it. If a single-symbol plan genuinely needs two levels, say up front that only one can be live at a time and name the priority level.
- When the user asks to monitor a price every N minutes/hours until a set time or alert near a level:
  1. Run ONLY this single command:
     `python3 ~/.hermes/skills/btc-trading/scripts/alert.py set --symbol <SYMBOL> --target <PRICE> --until "<HH:MM or Nh>" --interval "<15m|1h>" --note "<SHORT_REASON>"`
     *(Examples: `BTCUSDT`, `SUIUSDT`. `--interval` defaults to `15m`; add `--zone` only if the user specifies an exact tolerance).*
  2. Reply to the user ONLY with the exact confirmation string returned by the script. Do not create any extra jobs.
- Check active watches: `python3 ~/.hermes/skills/btc-trading/scripts/alert.py status`
- Stop a watch: `python3 ~/.hermes/skills/btc-trading/scripts/alert.py stop <SYMBOL|ALL>` — `stop` is symbol-wide and kills every watch on that symbol, including ones armed by another session (which `status` will list). To remove one watch while keeping another intent, stop the symbol and immediately re-arm the wanted watch, then re-confirm with `status`.
- **ONE alert per symbol:** `alert.py` keeps a single watch per symbol — a new `set` on the same symbol silently kills the previous worker (`kill_existing` in `cmd_set`). When one plan needs two levels (e.g. downside pocket + upside entry zone), arm only the higher-priority level and re-arm the second after the first triggers or expires. Always run `status` after a `set` to confirm what is actually live. Also note: `set` refuses and prints `already in target zone` if price is inside the zone — a watch never starts from inside its own trigger.

## 5. FOLLOW-UP QUESTIONS (after the 4-block report)
- **Re-fetch live data before answering:** Run `date -u` + `curl -s "https://fapi.binance.com/fapi/v1/klines?symbol=BTCUSDT&interval=1h&limit=2"` (and `premiumIndex` if funding matters) — the earlier `--prepare` context goes stale within minutes, and follow-ups ask "where are we NOW relative to the plan". Convert kline epoch `t` to UTC to know which candle is live vs closed.
- **Answer in plain language, not the 4-block format:** follow-ups ask to simplify the plan. Give a short numbered/stepped answer: what we wait for (level + TF), what each reaction means (bounce = A, breakdown close = B), and the one level that cancels the plan. No re-run of council or full report unless asked.
- **Fake-out mechanic (generalizable):** with L/S > 2.0, an intrabar bounce off the target support zone is a likely upward stop-hunt (sweep short stops above) before the real flush down into long stops — a low-volume bounce off the zone is NOT a reversal; the entry signal is the 1h/15m REACTION at the zone (rejection wick = bounce entry; close below = breakdown entry), never the touch itself.
- **Kill the plan the moment invalidation confirms:** when a candle closes past the stated invalidation level, state explicitly in the next update that the scenario is dead and the plan is closed. A dead plan must not linger in later status answers; move to the next decision zone instead.

### Reference Files
- `references/cron-patterns.md` — alert monitor command patterns (hourly tracker, level-touch alert, daily briefing).
- `references/vision-chart.md` — chart screenshot vision analyzer usage and fallback behavior.
- `references/data-sources.md` — coverage matrix of fetched vs. manual market metrics.
