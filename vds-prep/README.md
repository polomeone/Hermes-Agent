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

sudo apt update && sudo apt install -y ansible-core sshpass && ansible-galaxy collection install ansible.posix community.general

## Quick Start
If `vars.yml` and `~/.ssh/hermes_deploy_ed25519` do not exist yet, `run_prep.py` generates them automatically on the first run with a random high SSH port:

    python3 ~/.hermes/skills/vds-prep/scripts/run_prep.py run --host 203.0.113.10 --password "initial_root_pass"

Check server load, disk usage, traffic, and Fail2Ban status:

    python3 ~/.hermes/skills/vds-prep/scripts/run_prep.py status --host 203.0.113.10
