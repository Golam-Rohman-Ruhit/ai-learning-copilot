"""Self-healing watchdog: keeps the AI Learning Copilot alive.

Checks the API + both UIs + the tunnel every 2 minutes; restarts anything
dead. Runs detached; registered in the Windows Run key (launches at logon).

Usage: python scripts/watchdog.py
"""
import subprocess
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
CHECK_INTERVAL_S = 120
TARGETS = [
    ("api", "http://127.0.0.1:8000/health"),
    ("student-ui", "http://127.0.0.1:8501/_stcore/health"),
    ("teacher-ui", "http://127.0.0.1:8502/_stcore/health"),
]


def health_status() -> dict[str, bool]:
    status = {}
    for name, url in TARGETS:
        try:
            status[name] = httpx.get(url, timeout=6, trust_env=False).status_code == 200
        except httpx.HTTPError:
            status[name] = False
    return status


def restart_stack() -> None:
    subprocess.Popen(
        ["cmd", "/c", str(ROOT / "start_services.bat")],
        cwd=str(ROOT),
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


def tunnel_process_running() -> bool:
    result = subprocess.run(
        ["tasklist", "/FI", "IMAGENAME eq cloudflared.exe"],
        capture_output=True, text=True,
    )
    return "cloudflared.exe" in result.stdout


def main() -> None:
    print("watchdog started")
    while True:
        status = health_status()
        if not all(status.values()):
            print(f"degraded: {status} — restarting stack")
            restart_stack()
        if not tunnel_process_running():
            print("tunnel missing — restarting tunnel")
            restart_stack()
        time.sleep(CHECK_INTERVAL_S)


if __name__ == "__main__":
    main()
