"""One-command installer and launcher. Never modifies global packages."""

import os
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
os.chdir(root)
if not (3, 12) <= sys.version_info[:2] <= (3, 13):
    sys.exit("Use Python 3.12 (recommended) or 3.13 to run start.py.")
python = root / (".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python")
lock = root / "requirements.lock"
stamp = root / ".venv/installed.lock"
if not python.exists():
    subprocess.run([sys.executable, "-m", "venv", ".venv"], check=True)
if not stamp.exists() or stamp.read_bytes() != lock.read_bytes():
    print("Installing ProcureAI dependencies into .venv ...", flush=True)
    subprocess.run([str(python), "-m", "pip", "install", "-r", str(lock)], check=True)
    stamp.write_bytes(lock.read_bytes())
os.execv(str(python), [str(python), "run.py"])
