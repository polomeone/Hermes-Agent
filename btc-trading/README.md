[English](#btc-trading-hermes-agent-skill) | [Русский](#btc-trading-скилл-для-hermes-agent)

# btc-trading (Hermes Agent Skill)

Self-contained BTC/USDT derivatives confluence and multi-model consensus desk for [Hermes Agent](https://github.com/NousResearch/hermes-agent).

## Features
- **Live Binance Futures Derivatives Snapshot (`scripts/get_btc_market.py`):** Mark price, 24h range position, funding rate, 1h/4h Open Interest delta, retail vs. top-trader L/S ratio, and 4h/24h taker CVD.
- **Telegram Channel Setup Scraper (`scripts/fetch_channels.py`):** Fetches recent BTC posts (`<48h`) and background context (`2-7d`) from public Telegram channels defined in `channels.yaml`.
- **Multi-Model Consensus (`scripts/council.py`):** Queries independent subagents configured in `models.json` in parallel and logs raw + synthesized verdicts to `logs/`.
- **Chart Screenshot Analyzer (`scripts/vision_chart.py`):** Extracts timeframe, trend, key S/R levels, POI zone, and invalidation level from attached chart images.
- **On-Demand Price Alerts (`scripts/alert.py`):** Manages background target watches without polluting system cron.

## Structure
```text
btc-trading/
├── SKILL.md           # Agent protocol and strict 4-block response format
├── channels.yaml      # Monitored Telegram channels
├── models.json        # Vision and subagent model endpoints
├── setups.yaml        # Macro thesis, key levels, active and archived setups
├── references/        # Helper documentation for vision and alert commands
├── logs/              # Generated consensus dumps (gitignored)
└── scripts/           # Standalone Python scripts (stdlib only)
```

## Installation & Setup
1. Clone the repository and copy the skill into `~/.hermes/skills/`:
   ```bash
   git clone https://github.com/polomeone-commits/Hermes-Agent.git /tmp/hermes-skills && \
   mkdir -p ~/.hermes/skills && \
   cp -r /tmp/hermes-skills/btc-trading ~/.hermes/skills/ && \
   rm -rf /tmp/hermes-skills
   ```
2. Add the required API keys referenced in `models.json` to `~/.hermes/.env`:
   ```env
   GEMINI_API_KEY=...
   MISTRAL_API_KEY=...
   NANOGPT_API_KEY=...
   ```
3. Customize `channels.yaml` with your preferred Telegram channels and `setups.yaml` with your current key levels.
4. Lock skill scripts and protocol from accidental edits by the agent (leaving `setups.yaml` writable):
   ```bash
   find ~/.hermes/skills/btc-trading -type f ! -name "setups.yaml" -exec chmod 444 {} +
   ```
5. Test data collection:
   ```bash
   python3 ~/.hermes/skills/btc-trading/scripts/council.py --prepare
   ```

> **Disclaimer:** This skill is for informational and research purposes only and does not constitute financial or investment advice. Use at your own risk.

---

# btc-trading (Скилл для Hermes Agent)

Автономный аналитический модуль для оценки фьючерсного рынка BTC/USDT, проверки сетапов из Telegram-каналов по метрикам деривативов и мультимодельного консенсуса в [Hermes Agent](https://github.com/NousResearch/hermes-agent).

## Возможности
- **Срез деривативов Binance Futures (`scripts/get_btc_market.py`):** Mark price, позиция цены в 24ч диапазоне, ставка финансирования (Funding), изменение Open Interest за 1ч/4ч, соотношение L/S толпы и топ-трейдеров, а также 4ч/24ч фьючерсная дельта (CVD).
- **Парсер сетапов из Telegram (`scripts/fetch_channels.py`):** собирает свежие посты по BTC (`<48ч`) и фоновый контекст (`2–7 дней`) из публичных каналов, указанных в `channels.yaml`.
- **Мультимодельный консенсус (`scripts/council.py`):** параллельно опрашивает независимых субагентов из `models.json` и сохраняет сырые ответы и итоговый вердикт в `logs/`.
- **Анализ скриншотов графиков (`scripts/vision_chart.py`):** извлекает таймфрейм, тренд, уровни поддержки/сопротивления, зону POI и уровень инвалидации из прикреплённого изображения графика.
- **Фоновые алерты по цене (`scripts/alert.py`):** отслеживает достижение целевых уровней в фоне без засорения системного `cron`.

## Структура файлов
```text
btc-trading/
├── SKILL.md           # Протокол работы агента и строгий 4-блочный формат ответа
├── channels.yaml      # Список отслеживаемых Telegram-каналов
├── models.json        # Конфигурация vision-модели и субагентов
├── setups.yaml        # Макро-тезис, ключевые уровни, активные и архивные сетапы
├── references/        # Справочники по командам алертов и анализу графиков
├── logs/              # Логи консилиумов моделей (исключены из Git)
└── scripts/           # Автономные Python-скрипты (только стандартная библиотека)
```

## Установка и настройка
1. Склонируйте репозиторий и скопируйте скилл в `~/.hermes/skills/`:
   ```bash
   git clone https://github.com/polomeone-commits/Hermes-Agent.git /tmp/hermes-skills && \
   mkdir -p ~/.hermes/skills && \
   cp -r /tmp/hermes-skills/btc-trading ~/.hermes/skills/ && \
   rm -rf /tmp/hermes-skills
   ```
2. Добавьте API-ключи, указанные в `models.json`, в файл `~/.hermes/.env`:
   ```env
   GEMINI_API_KEY=...
   MISTRAL_API_KEY=...
   NANOGPT_API_KEY=...
   ```
3. Укажите нужные Telegram-каналы в `channels.yaml` и актуальные уровни в `setups.yaml`.
4. Закройте код и инструкции скилла от случайного изменения агентом (оставив `setups.yaml` открытым для обновления архива):
   ```bash
   find ~/.hermes/skills/btc-trading -type f ! -name "setups.yaml" -exec chmod 444 {} +
   ```
5. Проверьте сбор рыночных данных:
   ```bash
   python3 ~/.hermes/skills/btc-trading/scripts/council.py --prepare
   ```

> **Отказ от ответственности:** Скилл предназначен исключительно для информационных и исследовательских целей и не является финансовой или инвестиционной рекомендацией. Используйте на свой страх и риск.
