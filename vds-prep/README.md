[English](#vds-prep-hermes-agent-skill) | [Русский](#vds-prep-скилл-для-hermes-agent)

# vds-prep (Hermes Agent Skill)

Automated Ubuntu 24.04 / 26.04 VDS baseline provisioning, security hardening, and lightweight status monitoring using `ansible-core`.

## What It Does
1. **`playbooks/01-prep.yml`**: Detects active SSH port (`22` or custom), installs `unattended-upgrades`, `vnstat`, and CLI diagnostics (`htop`, `ncdu`, `mtr-tiny`), enables automatic security updates, and deploys authorized SSH public keys.
2. **`playbooks/02-hardening.yml`**: Disables `ssh.socket`, installs and configures `ufw` and `fail2ban` (`systemd` backend), sets masked hostname, disables ICMP echo replies, configures DNS-over-TLS via `systemd-resolved`, locks port `22`, and moves SSH to a custom port with key-only authentication.
3. **`scripts/run_prep.py`**: Self-bootstrapping Ansible runner with ephemeral `0600` inventory in `/tmp` and a `status` subcommand for instant CPU, RAM, disk, `vnstat` traffic, and Fail2Ban metrics.

## Structure
- `SKILL.md` — Agent execution protocol and post-hardening SSH rules
- `README.md` — Documentation and quick start
- `vars.example.yml` — Template variables (safe for Git)
- `vars.yml` — Local ports and public SSH keys (auto-generated, gitignored)
- `playbooks/01-prep.yml` — Security updates, `vnstat`, and SSH key deployment
- `playbooks/02-hardening.yml` — Firewall, Fail2Ban, sysctl, SSH hardening
- `scripts/run_prep.py` — Runner (`info`, `run`, `status`)

## Requirements

```bash
sudo apt update && sudo apt install -y ansible-core sshpass && ansible-galaxy collection install ansible.posix community.general
```

## Installation

```bash
git clone [https://github.com/polomeone-commits/Hermes-Agent.git](https://github.com/polomeone-commits/Hermes-Agent.git) /tmp/hermes-skills && \
mkdir -p ~/.hermes/skills && \
cp -r /tmp/hermes-skills/vds-prep ~/.hermes/skills/ && \
rm -rf /tmp/hermes-skills
```

## Quick Start
If `vars.yml` and `~/.ssh/hermes_deploy_ed25519` do not exist yet, `run_prep.py` generates them automatically on the first run with a random high SSH port:

```bash
python3 ~/.hermes/skills/vds-prep/scripts/run_prep.py run --host 203.0.113.10 --password "initial_root_pass"
```

Check server load, disk usage, traffic, and Fail2Ban status:

```bash
python3 ~/.hermes/skills/vds-prep/scripts/run_prep.py status --host 203.0.113.10
```

---

# vds-prep (Скилл для Hermes Agent)

Автоматическая базовая подготовка свежих серверов VDS на Ubuntu 24.04 / 26.04, настройка безопасности (hardening) и быстрый мониторинг состояния через `ansible-core`.

## Что делает скилл
1. **`playbooks/01-prep.yml`**: Определяет активный порт SSH (`22` или кастомный), устанавливает `unattended-upgrades`, `vnstat` и консольные утилиты диагностики (`htop`, `ncdu`, `mtr-tiny`), включает автоматические обновления безопасности и добавляет публичный SSH-ключ.
2. **`playbooks/02-hardening.yml`**: Отключает `ssh.socket`, устанавливает и настраивает `ufw` и `fail2ban` (`systemd` backend), задаёт маскированный hostname, отключает ответы на ICMP ping, настраивает DNS-over-TLS через `systemd-resolved`, блокирует порт `22` и переносит SSH на нестандартный порт со входом строго по ключу.
3. **`scripts/run_prep.py`**: Автономный раннер Ansible с временным инвентарём (права `0600`) в `/tmp` и подкомандой `status` для мгновенной проверки нагрузки CPU, RAM, диска, трафика `vnstat` и блокировок Fail2Ban.

## Структура файлов
- `SKILL.md` — Протокол запуска для агента и правила работы с SSH после харденинга
- `README.md` — Документация и быстрый старт
- `vars.example.yml` — Шаблон переменных (безопасен для публикации в Git)
- `vars.yml` — Локальный порт и путь к публичному SSH-ключу (создаётся автоматически, исключён из Git)
- `playbooks/01-prep.yml` — Обновления безопасности, `vnstat` и деплой SSH-ключа
- `playbooks/02-hardening.yml` — Фаервол UFW, Fail2Ban, sysctl и защита SSH
- `scripts/run_prep.py` — Управляющий скрипт (`info`, `run`, `status`)

## Зависимости

```bash
sudo apt update && sudo apt install -y ansible-core sshpass && ansible-galaxy collection install ansible.posix community.general
```

## Установка

```bash
git clone [https://github.com/polomeone-commits/Hermes-Agent.git](https://github.com/polomeone-commits/Hermes-Agent.git) /tmp/hermes-skills && \
mkdir -p ~/.hermes/skills && \
cp -r /tmp/hermes-skills/vds-prep ~/.hermes/skills/ && \
rm -rf /tmp/hermes-skills
```

## Быстрый старт
Если `vars.yml` и ключ `~/.ssh/hermes_deploy_ed25519` ещё не созданы, `run_prep.py` сгенерирует их автоматически при первом запуске со случайным высоким портом SSH:

```bash
python3 ~/.hermes/skills/vds-prep/scripts/run_prep.py run --host 203.0.113.10 --password "initial_root_pass"
```

Проверка нагрузки сервера, свободного места на диске, трафика и статуса Fail2Ban:

```bash
python3 ~/.hermes/skills/vds-prep/scripts/run_prep.py status --host 203.0.113.10
```
