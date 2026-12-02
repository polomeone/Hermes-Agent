# Price Alert Monitor Patterns

All price monitoring must be routed through `~/.hermes/skills/btc-trading/scripts/alert.py` rather than raw system cron jobs.

## Common Commands
- **Set level alert (default 15m interval):**
  ```bash
  python3 ~/.hermes/skills/btc-trading/scripts/alert.py set --symbol BTCUSDT --target 62000 --until "4h" --interval "15m" --note "4h resistance breakout watch"
  ```
- **Set hourly tracker with custom zone tolerance:**
  ```bash
  python3 ~/.hermes/skills/btc-trading/scripts/alert.py set --symbol BTCUSDT --target 58000 --zone 150 --until "23:00" --interval "1h" --note "Macro support test"
  ```
- **Check active monitors:**
  ```bash
  python3 ~/.hermes/skills/btc-trading/scripts/alert.py status
  ```
- **Stop monitor:**
  ```bash
  python3 ~/.hermes/skills/btc-trading/scripts/alert.py stop BTCUSDT
  ```

## Polling Behavior
- `alert.py` polls at fixed cron intervals (`--interval`): `15m` = :00, :15, :30, :45 UTC; `1h` = :00 UTC.
- Notification fires on the **next poll after** the price crosses the target zone — can lag candle close by up to one interval.
- Trading trigger = candle close condition (e.g., 15m close < level). Alert is a reminder, not the trigger itself.
- After candle close confirms, check `status` manually if push is delayed.
