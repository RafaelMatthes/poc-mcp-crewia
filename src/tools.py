import json
from typing import Type

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field, PrivateAttr

from .mcp_client import TicketMCPClient


class QueryTicketInput(BaseModel):
    ticket_id: str = Field(..., description="Ticket ID to query.")


class QueryTicketMCPTool(BaseTool):
    name: str = "query_ticket_via_mcp"
    description: str = "Queries ticket status and details using the configured MCP server."
    args_schema: Type[BaseModel] = QueryTicketInput
    _client: TicketMCPClient = PrivateAttr()

    def __init__(self, client: TicketMCPClient) -> None:
        super().__init__()
        self._client = client

    def _run(self, ticket_id: str) -> str:
        ticket = self._client.get_ticket(ticket_id)
        return json.dumps(ticket, ensure_ascii=False)
