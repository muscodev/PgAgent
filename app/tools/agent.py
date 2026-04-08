"""
PydanticAI agent wired to a local Ollama model.

Tools registered on the agent:
  - get_table_schema  : returns DB table descriptions (read-only info)
  - run_sql_query     : executes validated SELECT and returns rows

The agent MUST return AgentSQLOutput (pydantic-validated).
"""

from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from app.models.schemas import AgentSQLOutput
from pydantic_ai.providers.ollama import OllamaProvider
from app.db.database import TABLE_CONTEXT, execute_safe_query, SCHEMA
import os

# ── Model config ─────────────────────────────────────────────────
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")   # swap to phi3-mini etc.
OLLAMA_BASE  = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")

_model = OpenAIChatModel(
    OLLAMA_MODEL, 
    provider=OllamaProvider(OLLAMA_BASE)    
    )

# # ── Agent definition ─────────────────────────────────────────────
# agent = Agent(
#     model=_model,
#     # output_type=AgentSQLOutput,    # LLM MUST return this structure
#     retries=3,
#     system_prompt=(
#         "You are a data query assistant.Return ONLY valid JSON. No explanation outside JSON. "
#         "Your ONLY job is to convert the user's question into a safe SQL SELECT query "
#         """Format:
#         {
#         "sql": "SQL QUERY",
#         "explanation": "SHORT EXPLANATION"
#         }
#         . """
#         "Never produce UPDATE, INSERT, DELETE, DROP, ALTER or TRUNCATE. "
#     ),
# )


# # ── Tool: schema info ─────────────────────────────────────────────
# @agent.tool_plain
# def get_table_schema() -> str:
#     """Returns the database table descriptions. Call this when unsure about columns."""
#     print("tool called")
#     return SCHEMA


# # ── Tool: execute SQL ─────────────────────────────────────────────
# @agent.tool_plain
# def run_sql_query(sql: str) -> dict:
#     """
#     Execute a SELECT SQL query and return columns and rows.
#     Only safe SELECT queries are allowed.
#     Args:
#         sql: A valid SELECT SQL query with a LIMIT clause.
#     """
#     try:
#         columns, rows = execute_safe_query(sql)
#         return {"columns": columns, "rows": rows, "row_count": len(rows)}
#     except ValueError as e:
#         return {"error": str(e)}


# # ── Main entry called by the query router ─────────────────────────
# async def run_agent(question: str, user_id: str, history_context: str) -> AgentSQLOutput:
#     """
#     Build full prompt with context + history, run agent, return validated output.
#     """
#     # Inject user_id and history into the prompt so LLM knows the scope
#     full_prompt = f"""
#     {TABLE_CONTEXT.replace('{user_id}', user_id)}

#     {history_context}

#     Current question: {question}

#     Remember:
#     - Only SELECT queries
#     """
#     result = await agent.run(full_prompt)
#     print(result)
#     return result
