# Chart Vision Reference

Analyze BTC/USDT chart screenshots sent by the user.

## Command
```bash
python3 ~/.hermes/skills/btc-trading/scripts/vision_chart.py <image_path>
```

## Output Schema
Returns JSON with `timeframe`, `trend`, `key_levels` (`support` / `resistance`), `poi_entry_zone`, `invalidation_level`, and `summary`.

## Configuration & Fallback
- Model and API credentials are configured under the `vision` key in `~/.hermes/skills/btc-trading/models.json`.
- If the API key is missing or the endpoint fails, the script returns `{"status": "fallback", ...}` so the main agent can proceed using the user's text description.
