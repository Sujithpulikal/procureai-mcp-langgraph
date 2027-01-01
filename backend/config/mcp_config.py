import os

from backend.config.settings import FIRST_PORT, SERVERS


def connections():
    configs = {}
    for i, name in enumerate(SERVERS):
        host = name if os.getenv("COMPOSE_MODE") == "1" else "127.0.0.1"
        url = os.getenv(f"{name.upper()}_MCP_URL") or f"http://{host}:{FIRST_PORT + i}/mcp"
        configs[name] = dict(
            transport="streamable_http",
            url=url,
            headers={"Authorization": "Bearer " + os.environ["MCP_TOKEN"]},
        )
    return configs
