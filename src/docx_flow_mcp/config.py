from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Backend (docx-flow-be)
    DOCX_FLOW_API_URL: str = "https://be.ilovedox.com/api/v1"
    # Default bearer token (tok_live_...). In HTTP mode a client's own
    # Authorization header takes precedence.
    DOCX_FLOW_API_TOKEN: str = ""
    REQUEST_TIMEOUT_SECONDS: float = 120.0

    # MCP server
    MCP_TRANSPORT: str = "stdio"  # stdio | http
    MCP_HOST: str = "0.0.0.0"
    # Render/Heroku-style hosts inject PORT; MCP_PORT overrides it locally.
    MCP_PORT: int = Field(8000, validation_alias=AliasChoices("MCP_PORT", "PORT"))
    MCP_PATH: str = "/mcp"

    # File IO. Input paths are resolved under FILES_DIR; outputs go to OUTPUT_DIR.
    FILES_DIR: Path = Path("/data/files")
    OUTPUT_DIR: Path = Path("/data/output")
    MAX_INLINE_BYTES: int = 5 * 1024 * 1024  # max size returned as base64


settings = Settings()
