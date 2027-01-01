"""Start the complete local stack with one Python command."""

import os
import secrets
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

from backend.config.settings import FIRST_PORT, PORT, SERVERS
from database.store import init

ROOT = Path(__file__).resolve().parent


def main():
    os.chdir(ROOT)
    if not (ROOT / "frontend/dist/index.html").exists():
        raise SystemExit("Build frontend first. See README.md.")
    ports = [PORT] + list(range(FIRST_PORT, FIRST_PORT + len(SERVERS)))
    if len(set(ports)) != len(ports):
        raise SystemExit("APP_PORT overlaps the five MCP ports.")
    for port in ports:
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                raise SystemExit(
                    f"Port {port} unavailable. Change APP_PORT or MCP_FIRST_PORT in .env."
                )
    init()
    os.environ["MCP_TOKEN"] = secrets.token_urlsafe(32)
    os.environ.setdefault("JWT_SECRET", secrets.token_urlsafe(48))
    os.environ["BIND_HOST"] = "127.0.0.1"
    children = []
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        # Do not forward model credentials or the dashboard signing key to tool servers.
        excluded = {
            "JWT_SECRET",
            "DEMO_PASSWORD",
            "BUYER_PASSWORD",
            "MANAGER_PASSWORD",
            "OPENAI_API_KEY",
            "AWS_BEARER_TOKEN_BEDROCK",
            "LANGFUSE_SECRET_KEY",
        }
        child_env = {k: v for k, v in os.environ.items() if k not in excluded}
        child_env["MCP_CHILD"] = "1"
        for service in SERVERS:
            children.append(
                subprocess.Popen(
                    [sys.executable, "-m", "mcp_servers.server", service], env=child_env
                )
            )
        children.append(
            subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "backend.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(PORT),
                ]
            )
        )
        print(f"Starting ProcureAI at http://127.0.0.1:{PORT} ...", flush=True)
        while all(p.poll() is None for p in children):
            time.sleep(0.5)
        raise SystemExit("A service exited. Check the log above.")
    except KeyboardInterrupt:
        pass
    finally:
        for p in reversed(children):
            if p.poll() is None:
                p.terminate()
        for p in children:
            try:
                p.wait(6)
            except subprocess.TimeoutExpired:
                p.kill()


if __name__ == "__main__":
    main()
