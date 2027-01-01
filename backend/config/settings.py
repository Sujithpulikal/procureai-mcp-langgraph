import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
if os.getenv("MCP_CHILD") != "1":
    load_dotenv(ROOT / ".env")
RUNTIME = ROOT / "runtime"
RUNTIME.mkdir(exist_ok=True)
SERVERS = ("inventory", "supplier", "document", "purchase", "email")
FIRST_PORT = int(os.getenv("MCP_FIRST_PORT", "8001"))
PORT = int(os.getenv("APP_PORT", "8000"))
PROVIDER = os.getenv("LLM_PROVIDER", "demo").lower()
DATABASE = os.getenv("DATABASE_URL", "")
WEAVIATE = os.getenv("WEAVIATE_HOST", "")
