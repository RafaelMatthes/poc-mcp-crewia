import json
import os
from typing import Any

import anyio
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


DEFAULT_TOOL_CANDIDATES = (
    "query_ticket",
    "fetch_ticket",
    "get_ticket",
    "ticket_status",
    "get_ticket_status",
)

DEFAULT_ARGUMENT_CANDIDATES = (
    "id",
    "ticket_id",
)


class TicketMCPClient:
    def __init__(self, server_url: str, ticket_tool: str | None = None) -> None:
        self.server_url = server_url
        self.ticket_tool = ticket_tool or os.getenv("MCP_TICKET_TOOL")

    def get_ticket(self, ticket_id: str) -> dict[str, Any]:
        return anyio.run(self._get_ticket, ticket_id)

    async def _get_ticket(self, ticket_id: str) -> dict[str, Any]:
        async with streamable_http_client(self.server_url) as (read_stream, write_stream, _):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                tool_names = await self._list_tool_names(session)

                candidate_tools = [self.ticket_tool] if self.ticket_tool else []
                candidate_tools.extend(name for name in DEFAULT_TOOL_CANDIDATES if name in tool_names)

                if not candidate_tools:
                    raise RuntimeError(
                        "No MCP ticket tool was found. "
                        f"Set MCP_TICKET_TOOL. Available tools: {tool_names}"
                    )

                last_error: Exception | None = None
                for tool_name in candidate_tools:
                    if not tool_name:
                        continue
                    for arg_name in DEFAULT_ARGUMENT_CANDIDATES:
                        try:
                            result = await session.call_tool(tool_name, {arg_name: ticket_id})
                            if getattr(result, "isError", False):
                                last_error = RuntimeError(str(self._normalize_tool_result(result)))
                                continue
                            return self._normalize_tool_result(result)
                        except Exception as exc:
                            last_error = exc

                raise RuntimeError(f"Failed to query ticket through MCP: {last_error}") from last_error

    @staticmethod
    async def _list_tool_names(session: ClientSession) -> list[str]:
        tools_result = await session.list_tools()
        return [tool.name for tool in tools_result.tools]

    @staticmethod
    def _normalize_tool_result(result: Any) -> dict[str, Any]:
        content = getattr(result, "content", result)

        if isinstance(content, dict):
            return content

        if isinstance(content, list):
            texts: list[str] = []
            for item in content:
                text = getattr(item, "text", None)
                if text:
                    texts.append(text)
            raw = "\n".join(texts).strip()
        else:
            raw = str(content).strip()

        if not raw:
            return {}

        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return {"raw": raw}

        if isinstance(parsed, dict):
            return parsed
        return {"value": parsed}
