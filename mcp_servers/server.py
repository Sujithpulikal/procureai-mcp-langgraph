"""One process per domain. HTTP endpoints require the backend's service token."""

import os
import secrets
import sys

import uvicorn
from mcp.server.fastmcp import FastMCP
from starlette.responses import PlainTextResponse

from backend.config.settings import FIRST_PORT, SERVERS
from mcp_servers.document_server.retrieval import search_policy
from mcp_servers.email_server.tools import save_email_draft
from mcp_servers.inventory_server.tools import check_stock
from mcp_servers.purchase_server.tools import create_order
from mcp_servers.supplier_server.tools import compare_prices, list_suppliers

TOOLS = dict(
    inventory=[check_stock],
    supplier=[compare_prices, list_suppliers],
    document=[search_policy],
    purchase=[create_order],
    email=[save_email_draft],
)


def build(name):
    host = os.getenv("BIND_HOST", "127.0.0.1")
    server = FastMCP(name, host=host, stateless_http=True, json_response=True, log_level="WARNING")
    for tool in TOOLS[name]:
        server.add_tool(tool)
    app = server.streamable_http_app()
    token = os.environ["MCP_TOKEN"]
    if not token:
        raise ValueError("Missing MCP_TOKEN")

    async def protected(scope, receive, send):
        if scope["type"] == "http":
            value = dict(scope["headers"]).get(b"authorization", b"")
            if not secrets.compare_digest(value, ("Bearer " + token).encode()):
                return await PlainTextResponse("Unauthorized", 401)(scope, receive, send)
        await app(scope, receive, send)

    return protected


if __name__ == "__main__":
    name = sys.argv[1]
    uvicorn.run(
        build(name),
        host=os.getenv("BIND_HOST", "127.0.0.1"),
        port=FIRST_PORT + SERVERS.index(name),
        log_level="warning",
    )
