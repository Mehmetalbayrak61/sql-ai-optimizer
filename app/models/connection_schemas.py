from typing import Any

from pydantic import BaseModel, Field


class ConnectionSettings(BaseModel):
    server: str = Field(..., examples=["localhost", "myserver\\SQLEXPRESS", "192.168.1.10,1433"])
    database: str = Field(..., examples=["MyDatabase"])
    username: str | None = Field(default=None, examples=["sa"])
    password: str | None = Field(default=None, repr=False)
    windows_auth: bool = Field(default=False)
    port: int = Field(default=1433, ge=1, le=65535)
    timeout: int = Field(default=8, ge=1, le=30)


class ConnectionTestResponse(BaseModel):
    success: bool
    message: str
    server_version: str | None = None
    database: str | None = None


class ExecuteQueryRequest(ConnectionSettings):
    sql: str = Field(..., min_length=1)
    max_rows: int = Field(default=500, ge=1, le=5000)


class ExecuteQueryResponse(BaseModel):
    columns: list[str]
    rows: list[list[Any]]
    row_count: int
    truncated: bool
    elapsed_ms: float
