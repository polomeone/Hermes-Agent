[English](#vds-prep-hermes-agent-skill) | [Русский](#vds-prep-скилл-для-hermes-agent)

# vds-prep (Hermes Agent Skill)

Automated Ubuntu 24.04 / 26.04 VDS baseline provisioning, security hardening, and lightweight status monitoring using `ansible-core` for [Hermes Agent](https://github.com/NousResearch/hermes-agent).

## Features
- **Baseline Provisioning (`playbooks/01-prep.yml`):** Detects active SSH port (`22` or custom), installs `unattended-upgrades`, `vnstat`, and CLI diagnostics (`htop`, `ncdu`, `mtr-tiny`), enables automatic security updates, and deploys authorized SSH public keys.
- **Security Hardening (`playbooks/02-hardening.yml`):** Disables `ssh.socket`, installs and configures `ufw` and `fail2ban` (`systemd` backend), sets masked hostname, disables ICMP echo replies, configures DNS-over-TLS via `systemd-resolved`, locks port `22`, and moves SSH to a custom port with key-only authentication.
- **Runner & Monitoring (`scripts/run_prep.py`):** Self-bootstrapping Ansible runner with ephemeral `0600` inventory in `/tmp` and a `status` subcommand for instant CPU, RAM, disk, `vnstat` traffic, and Fail2Ban metrics.

## Structure
```text
vds-prep/
├── SKILL.md                 # Agent execution protocol and post-hardening SSH rules
├── README.md                # Documentation and quick start
├── vars.example.yml         # Template variables (safe for Git)
├── vars.yml                 # Local ports and public SSH keys (auto-generated, gitignored)
├── playbooks/
│   ├── 01-prep.yml          # Security updates, vnstat, and SSH key deployment
│   └── 02-hardening.yml     # Firewall, Fail2Ban, sysctl, SSH hardening
└── scripts/
    └── run_prep.py          # Runner (info, run, status)
```

## Installation & Setup
1. Clone the repository and copy the skill into `~/.hermes/skills/`:
   ```bash
   git clone [https://github.com/polomeone-commits/Hermes-Agent.git](https://github.com/polomeone-commits/Hermes-Agent.git) /tmp/hermes-skills && \
   mkdir -p ~/.hermes/skills && \
   cp -r /tmp/hermes-skills/vds-prep ~/.hermes/skills/ && \
   rm -rf /tmp/hermes-skills
   ```
2. Install required packages and Ansible collections:
   ```bash
   sudo apt update && sudo apt install -y ansible-core sshpass && \
   ansible-galaxy collection install ansible.posix community.general
   ```
3. Run provisioning (if `vars.yml` and `~/.ssh/hermes_deploy_ed25519` do not exist yet, `run_prep.py` generates them automatically on the first run with a random high SSH port):
   ```bash
   python3 ~/.hermes/skills/vds-prep/scripts/run_prep.py run --host 203.0.113.10 --password "initial_root_pass"
   ```
4. Check server load, disk usage, traffic, and Fail2Ban status:
   ```bash
   python3 ~/.hermes/skills/vds-prep/scripts/run_prep.py status --host 203.0.113.10
   ```
5. Optional: lock skill protocol and playbooks from accidental edits by the agent:
   ```bash
   chmod 444 ~/.hermes/skills/vds-prep/SKILL.md ~/.hermes/skills/vds-prep/vars.example.yml ~/.hermes/skills/vds-prep/playbooks/*.yml
   chmod 555 ~/.hermes/skills/vds-prep/scripts/run_prep.py
   ```

---

# vds-prep (Скилл для Hermes Agent)

Автоматическая базовая подготовка, харденинг и лёгкий мониторинг VDS на Ubuntu 24.04 / 26.04 с использованием `ansible-core` для [Hermes Agent](https://github.com/NousResearch/hermes-agent).

## Возможности
- **Базовая подготовка (`playbooks/01-prep.yml`):** определяет активный SSH-порт (`22` или нестандартный), устанавливает `unattended-upgrades`, `vnstat` и CLI-утилиты диагностики (`htop`, `ncdu`, `mtr-tiny`), включает автоматические обновления безопасности и добавляет публичные SSH-ключи.
- **Харденинг и защита (`playbooks/02-hardening.yml`):** отключает `ssh.socket`, устанавливает и настраивает `ufw` и `fail2ban` (`systemd` backend), задаёт замаскированный hostname, отключает ICMP echo-запросы, настраивает DNS-over-TLS через `systemd-resolved`, закрывает `22` порт и переносит SSH на нестандартный порт с входом только по ключу.
- **Раннер и мониторинг (`scripts/run_prep.py`):** автономный Ansible-раннер с временным inventory (`0600`) в `/tmp` и подкомандой `status` для быстрой проверки CPU, RAM, диска, трафика `vnstat` и статуса Fail2Ban.

## Структура файлов
```text
vds-prep/
├── SKILL.md                 # Протокол работы агента и правила SSH после харденинга
├── README.md                # Документация и быстрый старт
├── vars.example.yml         # Шаблон переменных (безопасен для Git)
├── vars.yml                 # Локальные порты и публичные SSH-ключи (создаётся автоматически, в gitignore)
├── playbooks/
│   ├── 01-prep.yml          # Обновления безопасности, vnstat и деплой SSH-ключей
│   └── 02-hardening.yml     # Фаервол, Fail2Ban, sysctl, харденинг SSH
└── scripts/
    └── run_prep.py          # Раннер (info, run, status)
```

## Установка и настройка
1. Склонируйте репозиторий и скопируйте скилл в `~/.hermes/skills/`:
   ```bash
   git clone [https://github.com/polomeone-commits/Hermes-Agent.git](https://github.com/polomeone-commits/Hermes-Agent.git) /tmp/hermes-skills && \
   mkdir -p ~/.hermes/skills && \
   cp -r /tmp/hermes-skills/vds-prep ~/.hermes/skills/ && \
   rm -rf /tmp/hermes-skills
   ```
2. Установите необходимые пакеты и коллекции Ansible:
   ```bash
   sudo apt update && sudo apt install -y ansible-core sshpass && \
   ansible-galaxy collection install ansible.posix community.general
   ```
3. Запустите подготовку сервера (если `vars.yml` и `~/.ssh/hermes_deploy_ed25519` ещё не созданы, `run_prep.py` сгенерирует их автоматически при первом запуске со случайным высоким SSH-портом):
   ```bash
   python3 ~/.hermes/skills/vds-prep/scripts/run_prep.py run --host 203.0.113.10 --password "initial_root_pass"
   ```
4. Проверьте нагрузку на сервер, занятое место на диске, трафик и статус Fail2Ban:
   ```bash
   python3 ~/.hermes/skills/vds-prep/scripts/run_prep.py status --host 203.0.113.10
   ```
5. Опционально: закройте инструкции и плейбуки от случайного изменения агентом:
   ```bash
   chmod 444 ~/.hermes/skills/vds-prep/SKILL.md ~/.hermes/skills/vds-prep/vars.example.yml ~/.hermes/skills/vds-prep/playbooks/*.yml
   chmod 555 ~/.hermes/skills/vds-prep/scripts/run_prep.py
   ```
