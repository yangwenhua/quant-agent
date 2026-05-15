"""Sina Finance MCP client — bridges MCP tools into CrewAI BaseTool format."""
import json
import asyncio
import threading
from typing import Optional

from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from loguru import logger

from config.settings import SINA_MCP_TOKEN

# Streamable HTTP endpoint (recommended by Sina docs)
SINA_MCP_HTTP_URL = "http://mcp.finance.sina.com.cn/mcp-http"
AUTH_HEADERS = {"X-Auth-Token": SINA_MCP_TOKEN}


class DynamicMCPInput(BaseModel):
    arguments: str = Field(
        default="{}",
        description="JSON string of named arguments to pass to the MCP tool"
    )


class SinaMCPTool(BaseTool):
    """A CrewAI-compatible tool that calls a Sina Finance MCP server function."""

    name: str = "sina_mcp_tool"
    description: str = "新浪财经MCP工具"
    args_schema: type = DynamicMCPInput

    _mcp_tool_name: str = ""

    def __init__(self, tool_name: str, tool_desc: str, input_schema: dict, **kwargs):
        super().__init__(**kwargs)
        self.name = tool_name
        self.description = tool_desc
        self._mcp_tool_name = tool_name

    def _run(self, arguments: str = "{}") -> str:
        try:
            params = json.loads(arguments) if isinstance(arguments, str) else arguments
        except json.JSONDecodeError:
            params = {}

        return asyncio.run(self._call_mcp_tool(params))

    async def _call_mcp_tool(self, params: dict) -> str:
        from mcp.client.session import ClientSession
        from mcp.client.streamable_http import streamablehttp_client

        try:
            async with streamablehttp_client(
                url=SINA_MCP_HTTP_URL,
                headers=AUTH_HEADERS,
                timeout=30,
                sse_read_timeout=30,
            ) as (read_stream, write_stream, _):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    result = await session.call_tool(self._mcp_tool_name, arguments=params)

                    if result.content:
                        texts = []
                        for item in result.content:
                            if hasattr(item, "text"):
                                texts.append(item.text)
                        return "\n".join(texts)

                    return str(result)

        except Exception as e:
            logger.error(f"MCP tool '{self._mcp_tool_name}' failed: {e}")
            return json.dumps({"error": str(e), "tool": self._mcp_tool_name}, ensure_ascii=False)


# ──────────────────────────────────────────────
# Tool discovery and factory
# ──────────────────────────────────────────────

_discovered_tools: Optional[list[dict]] = None
_discovery_lock = threading.Lock()


async def _discover_mcp_tools_async() -> list[dict]:
    """Connect to Sina MCP server and list available tools."""
    from mcp.client.session import ClientSession
    from mcp.client.streamable_http import streamablehttp_client

    async with streamablehttp_client(
        url=SINA_MCP_HTTP_URL,
        headers=AUTH_HEADERS,
        timeout=30,
        sse_read_timeout=30,
    ) as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.list_tools()

            tools = []
            for tool in result.tools:
                tools.append({
                    "name": tool.name,
                    "description": tool.description or "",
                    "input_schema": tool.inputSchema if hasattr(tool, "inputSchema") else {},
                })
            return tools


def discover_mcp_tools() -> list[dict]:
    """Synchronous wrapper to discover MCP tools from Sina server."""
    global _discovered_tools
    with _discovery_lock:
        if _discovered_tools is not None:
            return _discovered_tools

        try:
            _discovered_tools = asyncio.run(_discover_mcp_tools_async())
            logger.info(f"发现 {len(_discovered_tools)} 个新浪MCP工具: "
                        f"{[t['name'] for t in _discovered_tools]}")
        except Exception as e:
            logger.error(f"新浪MCP工具发现失败: {e}")
            _discovered_tools = []

        return _discovered_tools


def create_sina_mcp_tools() -> list[BaseTool]:
    """Create CrewAI BaseTool instances for all discovered Sina MCP tools."""
    tools_info = discover_mcp_tools()
    tools = []

    for info in tools_info:
        tool = SinaMCPTool(
            tool_name=info["name"],
            tool_desc=info["description"],
            input_schema=info["input_schema"],
        )
        tools.append(tool)

    return tools
