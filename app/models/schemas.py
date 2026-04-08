from pydantic import BaseModel, Field
from typing import Any, Optional
from datetime import datetime


# ── Request Models ──────────────────────────────────────────────
class StartSessionRequest(BaseModel):
    user_id: str = Field(..., description="Unique user identifier")


class QueryRequest(BaseModel):
    token: str = Field(..., description="Session token")
    question: str = Field(..., description="Natural language question about data")


# ── Response Models ─────────────────────────────────────────────
class SessionResponse(BaseModel):
    token: str
    user_id: str
    created_at: str
    message: str


class TableResponse(BaseModel):
    question: str
    sql: str                          # SQL that was executed (for transparency)
    columns: list[str]                # Column headers
    rows: list[list[Any]]             # Row data
    row_count: int
    note: str | None = None           # Any agent note or warning


class ErrorResponse(BaseModel):
    error: str
    detail: str | None = None


# ── Internal LLM Output Schema ──────────────────────────────────
# PydanticAI validates the LLM must return this exact structure
class AgentSQLOutput(BaseModel):
    sql: Optional[str] = Field(
        ...,
        description=(
            "A safe SELECT-only SQL query. "
            "Must NOT contain UPDATE, INSERT, DELETE, DROP, ALTER, TRUNCATE. "
            "Must include LIMIT clause, max 100 rows."
        )
    )
    explanation: Optional[str] = Field(
        ...,
        description="Brief plain-English explanation of what this query does"
    )

class SummaryOutput(BaseModel):
    summary: str