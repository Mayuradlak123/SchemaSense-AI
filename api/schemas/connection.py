"""
Pydantic schemas for database connection requests and responses.
"""
from pydantic import BaseModel, Field
from typing import Optional, Any
from enum import Enum


class DBType(str, Enum):
    MONGODB = "mongodb"
    MYSQL = "mysql"
    POSTGRESQL = "postgresql"
    SQLSERVER = "sqlserver"
    SQLITE = "sqlite"


# ──────────────────────────────────────────────────────
# Connection Request Schemas — one per DB type
# ──────────────────────────────────────────────────────

class MongoDBCredentials(BaseModel):
    uri: str = Field(..., description="Full MongoDB connection URI")
    database: str = Field(..., description="Database name to analyze")


class MySQLCredentials(BaseModel):
    host: str = Field(default="localhost")
    port: int = Field(default=3306)
    database: str = Field(..., description="Database name")
    username: str = Field(..., description="MySQL username")
    password: str = Field(..., description="MySQL password")


class PostgreSQLCredentials(BaseModel):
    host: str = Field(default="localhost")
    port: int = Field(default=5432)
    database: str = Field(..., description="Database name")
    username: str = Field(..., description="PostgreSQL username")
    password: str = Field(..., description="PostgreSQL password")
    sslmode: str = Field(default="prefer")


class SQLServerCredentials(BaseModel):
    host: str = Field(default="localhost")
    port: int = Field(default=1433)
    database: str = Field(..., description="Database name")
    username: str = Field(..., description="SQL Server username")
    password: str = Field(..., description="SQL Server password")
    driver: str = Field(default="ODBC Driver 17 for SQL Server")


class SQLiteCredentials(BaseModel):
    filepath: str = Field(..., description="Path to .db file or ':memory:'")


# ──────────────────────────────────────────────────────
# Unified connect request
# ──────────────────────────────────────────────────────

class ConnectRequest(BaseModel):
    db_type: DBType
    credentials: dict[str, Any] = Field(
        ...,
        description="Credentials dict matching the selected db_type"
    )


# ──────────────────────────────────────────────────────
# Response Schemas
# ──────────────────────────────────────────────────────

class ColumnInfo(BaseModel):
    name: str
    type: str
    nullable: bool = True
    key: str = ""


class TableInfo(BaseModel):
    name: str
    columns: list[ColumnInfo] = []
    row_count: Optional[int] = None
    # MongoDB-specific
    fields: Optional[list[ColumnInfo]] = None
    document_count: Optional[int] = None


class SchemaResponse(BaseModel):
    db_type: str
    database: str
    tables: list[TableInfo]


class ConnectResponse(BaseModel):
    success: bool
    session_id: str
    message: str
    db_type: str
    database: str
    schema: SchemaResponse


class DisconnectRequest(BaseModel):
    session_id: str


class DisconnectResponse(BaseModel):
    success: bool
    message: str
