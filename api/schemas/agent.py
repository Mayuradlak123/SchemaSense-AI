"""
Pydantic schemas for AI agent chat requests and responses.
"""
from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime


class ChatRequest(BaseModel):
    session_id: str = Field(..., description="Active DB session ID")
    message: str = Field(..., description="Natural language query from user")


class QueryResult(BaseModel):
    columns: list[str] = []
    rows: list[list[Any]] = []
    row_count: int = 0


class ChatResponse(BaseModel):
    success: bool
    session_id: str
    user_message: str
    generated_query: Optional[str] = None
    query_type: str = ""           # "sql", "mongodb", "general"
    explanation: Optional[str] = None
    result: Optional[QueryResult] = None
    ai_response: str = ""
    error: Optional[str] = None
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class HistoryMessage(BaseModel):
    role: str      # "user" | "assistant"
    content: str
    timestamp: str


class HistoryResponse(BaseModel):
    session_id: str
    messages: list[HistoryMessage]
