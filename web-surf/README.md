# web-surf

[English](#english) | [Русский](#русский)

---

## English

Stealth web-browsing and search skill for **Hermes Agent** built on `Patchright` + `Xvfb` + `Trafilatura`.

### Features
- **Anti-bot stealth:** Uses `Patchright` with a persistent browser profile (`profile/`) to pass WAF/Cloudflare checks without CDP automation leaks (`navigator.webdriver`), preserving session cookies across runs.
- **WebRTC IP leak protection:** Enforces `--force-webrtc-ip-handling-policy=disable_non_proxied_udp` so real or local host IPs do not leak over UDP/STUN.
- **Prompt-injection sanitization:** Removes hidden DOM nodes (`display:none`, `opacity:0`, `font-size:0`), strips zero-width characters and LLM control tokens, and wraps output inside `<untrusted_web_content>`.
- **Token-efficient extraction:** Extracts main page content via `Trafilatura` into clean Markdown with a configurable character limit.

### Installation

1. Extract or copy the `web-surf` directory into `~/.hermes/skills/web-surf`.
2. Make the scripts executable and run the installer:
   ```bash
   chmod +x ~/.hermes/skills/web-surf/scripts/install.sh ~/.hermes/skills/web-surf/scripts/browse.py
   ~/.hermes/skills/web-surf/scripts/install.sh
   ```
3. Restart Hermes gateway so the skill trigger is loaded:
   ```bash
   hermes gateway restart
   ```

### Configuration

`install.sh` automatically creates `vars.yml` from `vars.example.yml`. Edit `vars.yml` to adjust defaults:

| Parameter | Default | Description |
|---|---|---|
| `timeout_ms` | `25000` | Navigation timeout in milliseconds |
| `wait_after_load_ms` | `1500` | Extra wait time for dynamic JS rendering |
| `max_chars` | `12000` | Maximum output length returned to the agent |
| `locale` | `"en-US"` | Browser locale (`Accept-Language` & `navigator.language`) |
| `timezone_id` | `""` | Optional IANA timezone (e.g. `"Europe/Moscow"`; empty = host timezone) |

### Optional Hardening

To prevent the agent from modifying skill instructions or weakening the sanitizer when encountering blocked pages:

```bash
chmod 444 ~/.hermes/skills/web-surf/SKILL.md ~/.hermes/skills/web-surf/vars.example.yml
chmod 555 ~/.hermes/skills/web-surf/scripts/browse.py ~/.hermes/skills/web-surf/scripts/install.sh
```

---

## Русский

Стелс-скилл для веб-сёрфинга и поиска в **Hermes Agent** на базе `Patchright` + `Xvfb` + `Trafilatura`.

### Возможности
- **Обход антибот-защиты:** использует `Patchright` и постоянный профиль браузера (`profile/`) без утечек CDP-автоматизации (`navigator.webdriver`), сохраняя куки между запросами.
- **Защита от утечки IP через WebRTC:** принудительно включает политику `--force-webrtc-ip-handling-policy=disable_non_proxied_udp`, блокируя утечку реального или локального IP сервера через UDP/STUN.
- **Санитайзер от промпт-инъекций:** вырезает скрытые элементы DOM (`display:none`, `opacity:0`, `font-size:0`), удаляет невидимые символы и управляющие токены LLM, оборачивая результат в тег `<untrusted_web_content>`.
- **Экономия токенов:** извлекает основной текст статьи через `Trafilatura` в компактный Markdown с жёстким ограничением длины.

### Установка

1. Распакуйте или скопируйте папку `web-surf` в `~/.hermes/skills/web-surf`.
2. Выдайте права на запуск и выполните установщик:
   ```bash
   chmod +x ~/.hermes/skills/web-surf/scripts/install.sh ~/.hermes/skills/web-surf/scripts/browse.py
   ~/.hermes/skills/web-surf/scripts/install.sh
   ```
3. Перезапустите шлюз Hermes, чтобы агент подхватил триггеры скилла:
   ```bash
   hermes gateway restart
   ```

### Настройка

Скрипт `install.sh` автоматически создаёт рабочий файл `vars.yml` из шаблона `vars.example.yml`. Основные параметры в `vars.yml`:

| Параметр | По умолчанию | Описание |
|---|---|---|
| `timeout_ms` | `25000` | Таймаут загрузки страницы в миллисекундах |
| `wait_after_load_ms` | `1500` | Дополнительная пауза для отрисовки динамического JS |
| `max_chars` | `12000` | Максимальный объём текста (в символах), возвращаемый агенту |
| `locale` | `"en-US"` | Локаль браузера (`Accept-Language` и `navigator.language`) |
| `timezone_id` | `""` | Часовой пояс IANA (например, `"Europe/Moscow"`; пусто — системный) |

### Дополнительная защита (опционально)

Чтобы агент не мог самостоятельно изменять инструкции скилла или ослаблять фильтры санитайзера при блокировке со стороны сайта:

```bash
chmod 444 ~/.hermes/skills/web-surf/SKILL.md ~/.hermes/skills/web-surf/vars.example.yml
chmod 555 ~/.hermes/skills/web-surf/scripts/browse.py ~/.hermes/skills/web-surf/scripts/install.sh
```
