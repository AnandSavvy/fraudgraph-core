"""Shared helpers: read credentials from environment / .env and open a TigerGraph connection.

Credentials NEVER go in code or git. Copy .env.example to .env and fill it in
(.env is listed in .gitignore).
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GRAPH = "FraudGraph"

try:
    import pyTigerGraph as tg
except ImportError:
    sys.exit("pyTigerGraph is missing. Run:  pip install -r requirements.txt")


def load_env():
    """Tiny .env reader so you do not need another dependency."""
    env_file = ROOT / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def connect(graph=""):
    """Open a connection to your TigerGraph workspace.

    Pass graph="" before the graph exists (schema creation), GRAPH afterwards.
    """
    load_env()
    host = os.environ.get("TG_HOST")
    if not host:
        sys.exit("TG_HOST is not set. Copy .env.example to .env and fill it in.")
    kwargs = dict(
        host=host,
        graphname=graph,
        username=os.environ.get("TG_USERNAME", "tigergraph"),
        password=os.environ.get("TG_PASSWORD", ""),
    )
    if os.environ.get("TG_CLOUD", "1") != "0":
        kwargs["tgCloud"] = True              # cloud workspaces serve everything on port 443
    conn = tg.TigerGraphConnection(**kwargs)
    secret = os.environ.get("TG_SECRET")
    if secret:
        conn.getToken(secret)                 # token-based auth for REST calls
    return conn


def run_gsql(conn, text, label):
    """Run GSQL text and stop loudly if the server reports an error."""
    print(f"  -> {label}")
    result = conn.gsql(text)
    lowered = str(result).lower()
    if "error" in lowered or "failed" in lowered or "semantic check fail" in lowered:
        print(result)
        sys.exit(f"GSQL reported a problem while running: {label}")
    return result
