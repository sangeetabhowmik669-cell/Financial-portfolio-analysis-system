"""
boot.py
-------
Self-healing launcher for the Financial Portfolio Analysis System Streamlit app.
Ensures Python dependencies exist in `/app/applet/.pydeps` (bootstrapping pip
if needed on cold container starts) and then launches Streamlit on port 3000.
"""

from __future__ import annotations

import importlib
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
PYDEPS_DIR = ROOT_DIR / ".pydeps"
REQ_FILE = Path(__file__).resolve().parent / "requirements.txt"
APP_FILE = Path(__file__).resolve().parent / "app.py"

REQUIRED_MODULES = (
    "streamlit",
    "pandas",
    "numpy",
    "yfinance",
    "plotly",
    "matplotlib",
)


def _deps_ready() -> bool:
    if str(PYDEPS_DIR) not in sys.path:
        sys.path.insert(0, str(PYDEPS_DIR))
    for mod in REQUIRED_MODULES:
        try:
            importlib.import_module(mod)
        except Exception:
            return False
    return True


def _ensure_pip() -> None:
    check = subprocess.run(
        [sys.executable, "-m", "pip", "--version"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if check.returncode == 0:
        return

    get_pip_path = Path("/tmp/get-pip.py")
    urllib.request.urlretrieve("https://bootstrap.pypa.io/get-pip.py", get_pip_path)
    res = subprocess.run(
        [sys.executable, str(get_pip_path), "--user", "--break-system-packages", "-q"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if res.returncode != 0:
        subprocess.run(
            [sys.executable, str(get_pip_path), "--user", "-q"],
            check=True,
        )


def ensure_dependencies() -> None:
    if _deps_ready():
        return
    PYDEPS_DIR.mkdir(parents=True, exist_ok=True)
    _ensure_pip()
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--root-user-action=ignore",
            "-q",
            "--target",
            str(PYDEPS_DIR),
            "-r",
            str(REQ_FILE),
        ],
        check=True,
    )


def main() -> None:
    ensure_dependencies()
    if "--install-only" in sys.argv[1:]:
        return

    env = os.environ.copy()
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{PYDEPS_DIR}:{existing_pp}" if existing_pp else str(PYDEPS_DIR)
    env["PATH"] = f"{PYDEPS_DIR / 'bin'}:{env.get('PATH', '')}"

    cmd = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(APP_FILE),
        "--global.developmentMode=false",
        "--server.port=3000",
        "--server.address=0.0.0.0",
        "--server.headless=true",
        "--server.enableCORS=false",
        "--server.enableXsrfProtection=false",
    ]
    os.execvpe(sys.executable, cmd, env)


if __name__ == "__main__":
    main()
