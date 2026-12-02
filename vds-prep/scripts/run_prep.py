#!/usr/bin/env python3
import argparse
import json
import os
import random
import re
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
VARS_PATH = SKILL_DIR / "vars.yml"
PLAYBOOKS_DIR = SKILL_DIR / "playbooks"
KEY_PATH = Path.home() / ".ssh" / "hermes_deploy_ed25519"

REMOTE_STATUS_CODE = r"""
import json, os, re, subprocess

os.environ["ANSIBLE_SSH_RETRIES"] = "3"

def run(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
        return p.returncode, p.stdout.strip()
    except Exception:
        return 1, ""

with open("/proc/uptime") as f:
    up_sec = int(float(f.read().split()[0]))
days, rem = divmod(up_sec, 86400)
hours, rem = divmod(rem, 3600)
mins, _ = divmod(rem, 60)
load1, load5, load15 = os.getloadavg()

mem = {}
with open("/proc/meminfo") as f:
    for line in f:
        k, v = line.split(":", 1)
        mem[k] = int(v.strip().split()[0])
ram_total = round(mem.get("MemTotal", 0) / 1024, 1)
ram_avail = round(mem.get("MemAvailable", 0) / 1024, 1)
ram_used = round(ram_total - ram_avail, 1)
swap_total = round(mem.get("SwapTotal", 0) / 1024, 1)
swap_used = round((mem.get("SwapTotal", 0) - mem.get("SwapFree", 0)) / 1024, 1)

st = os.statvfs("/")
d_total = round((st.f_blocks * st.f_frsize) / (1024**3), 2)
d_free = round((st.f_bavail * st.f_frsize) / (1024**3), 2)
d_used = round(d_total - d_free, 2)

_, ss_out = run(["ss", "-s"])
ss_lines = [line.strip() for line in ss_out.splitlines()[:2]]

traffic = {"status": "initializing"}
rc_vn, vn_out = run(["vnstat", "--json"])
if rc_vn == 0 and vn_out:
    try:
        vdata = json.loads(vn_out)
        ifaces = vdata.get("interfaces", [])
        if ifaces:
            iface = ifaces[0]
            tr = iface.get("traffic", {})
            day_list = tr.get("day", [])
            month_list = tr.get("month", [])
            today = day_list[-1] if day_list else {}
            month = month_list[-1] if month_list else {}
            traffic = {
                "interface": iface.get("name"),
                "today_rx_mb": round(today.get("rx", 0) / (1024**2), 2),
                "today_tx_mb": round(today.get("tx", 0) / (1024**2), 2),
                "month_rx_gb": round(month.get("rx", 0) / (1024**3), 2),
                "month_tx_gb": round(month.get("tx", 0) / (1024**3), 2),
                "total_rx_gb": round(tr.get("total", {}).get("rx", 0) / (1024**3), 2),
                "total_tx_gb": round(tr.get("total", {}).get("tx", 0) / (1024**3), 2),
            }
    except Exception:
        pass

f2b_banned = None
rc_f2b, f2b_out = run(["fail2ban-client", "status", "sshd"])
if rc_f2b == 0:
    m = re.search(r"Currently banned:\s+(\d+)", f2b_out)
    if m:
        f2b_banned = int(m.group(1))

print(json.dumps({
    "hostname": os.uname().nodename,
    "uptime": f"{days}d {hours}h {mins}m",
    "cpu": {
        "cores": os.cpu_count(),
        "load_1m": round(load1, 2),
        "load_5m": round(load5, 2),
        "load_15m": round(load15, 2),
    },
    "ram_mb": {
        "used": ram_used,
        "available": ram_avail,
        "total": ram_total,
        "used_pct": round((ram_used / ram_total * 100), 1) if ram_total else 0,
    },
    "swap_mb": {
        "used": swap_used,
        "total": swap_total,
    },
    "disk_root_gb": {
        "used": d_used,
        "free": d_free,
        "total": d_total,
        "used_pct": round((d_used / d_total * 100), 1) if d_total else 0,
    },
    "sockets": ss_lines,
    "traffic": traffic,
    "fail2ban_sshd_banned": f2b_banned,
}, ensure_ascii=False, indent=2))
"""


def ensure_bootstrap() -> None:
    ssh_dir = KEY_PATH.parent
    ssh_dir.mkdir(mode=0o700, parents=True, exist_ok=True)

    if not KEY_PATH.exists():
        subprocess.run(
            ["ssh-keygen", "-t", "ed25519", "-N", "", "-f", str(KEY_PATH), "-C", "hermes-deploy"],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    if not VARS_PATH.exists():
        pub_keys = [
            p.read_text(encoding="utf-8").strip()
            for p in sorted(ssh_dir.glob("*.pub"))
            if p.read_text(encoding="utf-8").strip()
        ]
        port = random.randint(41000, 64000)
        lines = [
            f"new_ssh_port: {port}",
            'host_suffix: "srv.local"',
            "extra_tcp_ports: []",
            "extra_udp_ports: []",
            "ssh_pub_keys:",
        ]
        for k in pub_keys:
            lines.append(f'  - "{k}"')
        VARS_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def get_configured_port() -> int:
    if VARS_PATH.exists():
        m = re.search(r"^new_ssh_port:\s*(\d+)", VARS_PATH.read_text(encoding="utf-8"), re.M)
        if m:
            return int(m.group(1))
    return 22


def is_port_open(host: str, port: int, timeout: float = 2.0) -> bool:
    try:
        with socket.create_connection((host, int(port)), timeout=timeout):
            return True
    except OSError:
        return False


def detect_ssh_port(host: str, configured_port: int, explicit_port: int | None) -> int:
    if explicit_port:
        return explicit_port
    if is_port_open(host, configured_port):
        return configured_port
    if configured_port != 22 and is_port_open(host, 22):
        return 22
    return configured_port


def make_temp_file(prefix: str, suffix: str) -> Path:
    fd, raw_path = tempfile.mkstemp(prefix=prefix, suffix=suffix, dir="/tmp")
    os.close(fd)
    os.chmod(raw_path, 0o600)
    return Path(raw_path)


def cmd_info(_args) -> None:
    ensure_bootstrap()
    port = get_configured_port()
    pub_file = Path(f"{KEY_PATH}.pub")
    pub_key = pub_file.read_text(encoding="utf-8").strip() if pub_file.exists() else "missing"
    print(json.dumps({
        "status": "ok",
        "vars_file": str(VARS_PATH),
        "private_key": str(KEY_PATH),
        "public_key": pub_key,
        "configured_ssh_port": port,
        "ssh_command_template": f"ssh -i {KEY_PATH} -p {port} root@<SERVER_IP>",
    }, ensure_ascii=False, indent=2))


def cmd_status(args) -> None:
    ensure_bootstrap()
    port = detect_ssh_port(args.host, get_configured_port(), args.port)
    ssh_cmd = [
        "ssh",
        "-i", str(KEY_PATH),
        "-p", str(port),
        "-o", "BatchMode=yes",
        "-o", "ConnectTimeout=8",
        "-o", "StrictHostKeyChecking=no",
        "-o", "UserKnownHostsFile=/dev/null",
        "-o", "LogLevel=ERROR",
        f"root@{args.host}",
        "python3", "-",
    ]
    res = subprocess.run(ssh_cmd, input=REMOTE_STATUS_CODE, text=True, capture_output=True)
    if res.returncode != 0:
        print(f"ERROR: failed to query {args.host}:{port}: {res.stderr.strip()}", file=sys.stderr)
        sys.exit(res.returncode)
    print(res.stdout.strip())


def cmd_run(args) -> None:
    if not shutil.which("ansible-playbook"):
        print("ERROR: ansible-playbook not found. Install ansible-core first.", file=sys.stderr)
        sys.exit(1)
    if args.password and not shutil.which("sshpass"):
        print("ERROR: sshpass not found. Install sshpass for initial password authentication.", file=sys.stderr)
        sys.exit(1)

    ensure_bootstrap()
    port = get_configured_port()

    extra_vars = {}
    if args.extra_tcp:
        extra_vars["extra_tcp_ports"] = [int(p.strip()) for p in args.extra_tcp.split(",") if p.strip()]
    if args.extra_udp:
        extra_vars["extra_udp_ports"] = [int(p.strip()) for p in args.extra_udp.split(",") if p.strip()]

    playbooks = []
    if args.stage in ("all", "prep"):
        playbooks.append(PLAYBOOKS_DIR / "01-prep.yml")
    if args.stage in ("all", "hardening"):
        playbooks.append(PLAYBOOKS_DIR / "02-hardening.yml")

    inv_path = make_temp_file("vds_inv_", ".ini")
    secret_path = make_temp_file("vds_sec_", ".json") if args.password else None

    try:
        host_vars = [
            f"ansible_host={args.host}",
            "ansible_user=root",
            "ansible_python_interpreter=/usr/bin/python3",
            f"ansible_ssh_private_key_file={KEY_PATH}",
            "ansible_ssh_common_args='-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null'",
        ]
        inv_lines = ["[target]", f"vds1 {' '.join(host_vars)}"]
        inv_path.write_text("\n".join(inv_lines) + "\n", encoding="utf-8")

        if secret_path and args.password:
            secret_path.write_text(json.dumps({"ansible_ssh_pass": args.password}), encoding="utf-8")

        env = os.environ.copy()
        env["ANSIBLE_HOST_KEY_CHECKING"] = "False"
        env["ANSIBLE_PYTHON_INTERPRETER"] = "auto_silent"

        for pb in playbooks:
            cmd = [
                "ansible-playbook",
                "-i", str(inv_path),
                "-e", f"@{VARS_PATH}",
                str(pb),
            ]
            if secret_path:
                cmd.extend(["-e", f"@{secret_path}"])
            if extra_vars:
                cmd.extend(["-e", json.dumps(extra_vars)])
            if args.check:
                cmd.append("--check")

            print(f"\n=== Running {pb.name} on {args.host} ===")
            res = subprocess.run(cmd, env=env)
            if res.returncode != 0:
                print(f"\nFAILED at {pb.name} (exit code {res.returncode})", file=sys.stderr)
                sys.exit(res.returncode)

        print("\n=== DONE ===")
        print(f"Host: {args.host}")
        print(f"SSH Port: {port}")
        print(f"Private Key: {KEY_PATH}")
        print(f"Connect: ssh -i {KEY_PATH} -p {port} root@{args.host}")

    finally:
        inv_path.unlink(missing_ok=True)
        if secret_path:
            secret_path.unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description="VDS preparation, hardening, and status runner")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_info = sub.add_parser("info", help="Show active SSH port, key path, and bootstrap config")
    p_info.set_defaults(func=cmd_info)

    p_status = sub.add_parser("status", help="Show lightweight CPU/RAM/Disk/Traffic/Fail2Ban metrics")
    p_status.add_argument("--host", required=True, help="Target server IP or hostname")
    p_status.add_argument("--port", type=int, default=None, help="Override SSH port")
    p_status.set_defaults(func=cmd_status)

    p_run = sub.add_parser("run", help="Run preparation and hardening playbooks")
    p_run.add_argument("--host", required=True, help="Target server IP or hostname")
    p_run.add_argument("--password", default=None, help="Initial root password (deleted immediately after run)")
    p_run.add_argument("--stage", choices=["all", "prep", "hardening"], default="all")
    p_run.add_argument("--extra-tcp", default="", help="Comma-separated extra TCP ports to allow in UFW")
    p_run.add_argument("--extra-udp", default="", help="Comma-separated extra UDP ports to allow in UFW")
    p_run.add_argument("--check", action="store_true", help="Ansible dry-run (--check)")
    p_run.set_defaults(func=cmd_run)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
