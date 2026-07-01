from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    mcp_server_url: str = Field(default="http://0.0.0.0:8000/mcp", alias="MCP_SERVER_URL")
    mcp_ticket_tool: str | None = Field(default=None, alias="MCP_TICKET_TOOL")


settings = Settings()
