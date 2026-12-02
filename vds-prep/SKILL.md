---
name: vds-prep
description: Automated Ubuntu 24.04/26.04 VDS baseline setup (unattended-upgrades, vnstat, SSH key deployment), security hardening (custom SSH port, UFW, Fail2Ban, sysctl) via Ansible, and lightweight server status monitoring.
category: devops
---

# VDS Preparation, Hardening & Monitoring Protocol

CRITICAL RULE: Never modify, patch, or overwrite any files inside ~/.hermes/skills/vds-prep/. If run_prep.py fails, STOP immediately, do NOT run manual SSH/Ansible commands, and return the exact error log verbatim.

- When calling the `terminal` tool to execute `run_prep.py run`, ALWAYS set `timeout=600` (10 minutes) because `apt upgrade` on fresh VDS instances often exceeds the default 180s limit.
- If `run_prep.py` exits with code `0`, immediately run `status --host <IP>` and return the SSH connection details. Do NOT read or audit playbook/script files after a successful run.

## 1. SECURITY & SECRET HANDLING RULES
- **NEVER read or print private keys:** Never run `cat` on `~/.ssh/hermes_deploy_ed25519` or echo user passwords back into the chat.
- **NO RAW INVENTORY FILES:** Always execute playbooks through `scripts/run_prep.py` so temporary inventory files containing passwords are created with `0600` permissions in `/tmp` and deleted immediately after execution.
- **First-Time Auto-Bootstrap:** If `vars.yml` or `~/.ssh/hermes_deploy_ed25519` does not exist yet, `run_prep.py` generates them automatically on first run with a randomized high SSH port.

## 2. EXECUTION WORKFLOW
1. **Check Prerequisites (if unsure):** Verify `ansible-core` and `sshpass` exist (`which ansible-playbook sshpass`). If missing, tell the user to install `ansible-core` and `sshpass`.
2. **Gather Inputs from User:**
   - Target server IP (`--host`).
   - Initial `root` password (`--password`) if this is a fresh server where SSH keys are not yet deployed.
   - Optional extra firewall ports (`--extra-tcp`, `--extra-udp`) if requested.
3. **Run Preparation:**

    python3 ~/.hermes/skills/vds-prep/scripts/run_prep.py run --host <IP> [--password "<PASS>"] [--extra-tcp 8443]

   - Omit `--password` when re-running on a server that already has `hermes_deploy_ed25519.pub` installed.
4. **Check Server Status & Traffic (Monitoring):**
   - When the user asks for server health, load, free disk/RAM, network traffic, or Fail2Ban bans, run:

    python3 ~/.hermes/skills/vds-prep/scripts/run_prep.py status --host <IP>

   - Summarize the returned JSON cleanly (uptime, CPU cores & load average, RAM/Swap, `/` disk usage, `vnstat` RX/TX traffic, and Fail2Ban banned IPs).
5. **Post-Hardening Follow-Up Tasks (e.g., installing proxy/services):**
   - Once hardening completes, password login and port `22` are closed.
   - To inspect the active SSH port and key path, run:

    python3 ~/.hermes/skills/vds-prep/scripts/run_prep.py info

   - Connect to the hardened server using:

    ssh -i ~/.ssh/hermes_deploy_ed25519 -p <PORT> -o StrictHostKeyChecking=accept-new root@<IP> "<COMMAND>"

   - The random SSH port is persisted in `vars.yml`; always re-read it via `run_prep.py info` (or report it to the user in the result) — never guess or hardcode it in later sessions.

## 3. USER RESPONSE FORMAT
Respond concisely in the user's language with:
1. **Result:** Status of `01-prep.yml` (unattended-upgrades, vnstat, SSH keys) and `02-hardening.yml` (UFW, Fail2Ban, SSH port).
2. **Access Details:**
   - Custom SSH port (`<PORT>`).
   - Ready-to-copy command: `ssh -i ~/.ssh/hermes_deploy_ed25519 -p <PORT> root@<IP>`
   - Reminder to back up `~/.ssh/hermes_deploy_ed25519` (private key) if accessing from another machine, or add the user's personal `.pub` key to `vars.yml`.
