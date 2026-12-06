"""Smoke tests: both Streamlit apps boot and serve their health endpoint."""
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PORT = 8765


def _wait_healthy(url: str, timeout_s: float = 60.0) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            # trust_env=False: localhost must bypass the Windows system proxy (Clash)
            response = httpx.get(url, timeout=2, trust_env=False)
            if response.status_code == 200:
                return True
        except httpx.HTTPError:
            pass
        time.sleep(0.5)
    return False


@pytest.fixture
def streamlit_process(request):
    app_file = request.param
    proc = subprocess.Popen(
        [
            sys.executable, "-m", "streamlit", "run", str(app_file),
            "--server.headless", "true",
            "--server.port", str(PORT),
            "--browser.gatherUsageStats", "false",
        ],
        cwd=str(PROJECT_ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    yield proc
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()


@pytest.mark.parametrize(
    "streamlit_process",
    [PROJECT_ROOT / "app" / "ui" / "student_app.py"],
    indirect=True,
)
def test_student_app_serves(streamlit_process):
    assert _wait_healthy(f"http://127.0.0.1:{PORT}/_stcore/health")


@pytest.mark.parametrize(
    "streamlit_process",
    [PROJECT_ROOT / "app" / "ui" / "teacher_app.py"],
    indirect=True,
)
def test_teacher_app_serves(streamlit_process):
    assert _wait_healthy(f"http://127.0.0.1:{PORT}/_stcore/health")
