import asyncio
import json
import time

from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.config import get_stream_writer

from backend.config.mcp_config import connections


class Registry:
    def __init__(self):
        self.tools = {}
        self.servers = {}

    async def discover(self):
        config = connections()
        client = MultiServerMCPClient(config)
        results = await asyncio.gather(*(client.get_tools(server_name=k) for k in config))
        tools, servers = {}, {}
        for name, group in zip(config, results):
            servers[name] = [t.name for t in group]
            for tool in group:
                if tool.name in tools:
                    raise ValueError("Duplicate MCP tool name")
                tools[tool.name] = tool
        self.tools, self.servers = tools, servers

    async def invoke(self, name, args):
        emit = get_stream_writer()
        emit({"tool": name, "phase": "running"})
        start = time.perf_counter()
        response = await asyncio.wait_for(
            self.tools[name].ainvoke({"type": "tool_call", "name": name, "args": args, "id": name}),
            timeout=40,
        )
        ms = round((time.perf_counter() - start) * 1000)
        if response.status == "error":
            raise RuntimeError(f"{name} failed")
        emit({"tool": name, "phase": "done", "ms": ms})
        artifact = response.artifact
        if isinstance(artifact, dict) and artifact.get("structured_content") is not None:
            data = artifact["structured_content"]
        else:
            body = response.content
            data = json.loads(body if isinstance(body, str) else body[0]["text"])
        return data, {"tool": name, "ms": ms}


registry = Registry()
