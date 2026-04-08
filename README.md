# 🤖 Local SQL Agent

A fully local AI agent that converts natural language questions into SQL queries
and returns structured JSON for tabular display.

No cloud. No API keys. Runs entirely on your laptop.

---

## Stack

| Layer        | Tool                        |
|--------------|-----------------------------|
| LLM          | Ollama (`qwen2:0.5b`)       |
| Agent        | PydanticAI                  |
| API          | FastAPI                     |
| DB           | SQLite                      |
| Session      | In-memory (UUID token)      |

---

## Setup

### 1. Install Ollama & pull model
```bash
# Install from https://ollama.com
ollama pull qwen2:0.5b        # ~400MB, lightest
# or
ollama pull phi3-mini          # ~2GB, smarter
```

### 2. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the agent
```bash
python run.py
```

API is live at → http://localhost:8000
Docs UI at    → http://localhost:8000/docs

---

## API Usage

### Step 1 — Start a session
```bash
curl -X POST http://localhost:8000/session/start \
  -H "Content-Type: application/json" \
  -d '{"user_id": "alice"}'
```
Returns:
```json
{
  "token": "uuid-abc-123",
  "user_id": "alice",
  "created_at": "2025-01-01T10:00:00",
  "message": "Session started. Use this token in /query requests."
}
```

### Step 2 — Ask questions
```bash
curl -X POST http://localhost:8000/query/ \
  -H "Content-Type: application/json" \
  -d '{
    "token": "uuid-abc-123",
    "question": "Show me all my delivered orders"
  }'
```
Returns:
```json
{
  "question": "Show me all my delivered orders",
  "sql": "SELECT * FROM orders WHERE user_id = 'alice' AND status = 'delivered' LIMIT 20",
  "columns": ["id", "user_id", "product_id", "quantity", "total_price", "status", "created_at"],
  "rows": [[1, "alice", 1, 1, 1200.0, "delivered", "2024-11-01T10:00:00"]],
  "row_count": 1,
  "note": "Fetches all orders for alice with delivered status"
}
```

### Step 3 — End session
```bash
curl -X DELETE "http://localhost:8000/session/end?token=uuid-abc-123"
```

---

## Key Design Decisions

### ✅ Safety — SELECT only
Every SQL produced by the LLM is double-checked:
- PydanticAI schema rejects non-SELECT queries
- `execute_safe_query()` scans for forbidden keywords before execution
- Any `UPDATE/INSERT/DELETE/DROP/ALTER/TRUNCATE` = immediate rejection

### ✅ User scoping
The session token carries `user_id`. Every prompt injected to the LLM includes:
```
Filter orders by user_id = 'alice'
```
So users only see their own data.

### ✅ Query size limits
- LLM is instructed: default LIMIT 20, max LIMIT 100
- `execute_safe_query()` enforces LIMIT clause must be present

### ✅ Session memory limits
Configured in `session_store.py`:
```python
MAX_HISTORY      = 10   # max turns remembered per session
SESSION_TTL_MINS = 30   # session auto-expires after 30 min inactivity
```

### ✅ Structured output
PydanticAI enforces the LLM returns:
```python
class AgentSQLOutput(BaseModel):
    sql: str          # validated SQL
    explanation: str  # plain English explanation
```
If LLM doesn't conform → PydanticAI auto-retries.

---

## Configuration via ENV

| Variable         | Default                        | Description           |
|------------------|--------------------------------|-----------------------|
| `OLLAMA_MODEL`   | `qwen2:0.5b`                   | Ollama model to use   |
| `OLLAMA_BASE_URL`| `http://localhost:11434/v1`    | Ollama API base URL   |
| `DB_PATH`        | `agent.db`                     | SQLite file path      |

```bash
OLLAMA_MODEL=phi3-mini python run.py
```

---

## Project Structure

```
local-agent/
├── run.py                     # Startup: bootstrap DB + launch uvicorn
├── requirements.txt
└── app/
    ├── main.py                # FastAPI app + router registration
    ├── session_store.py       # Token-based session memory
    ├── models/
    │   └── schemas.py         # Pydantic request/response + LLM output models
    ├── db/
    │   └── database.py        # SQLite setup, schema context, safe executor
    ├── tools/
    │   └── agent.py           # PydanticAI agent + tools (get_schema, run_sql)
    └── routers/
        ├── session.py         # POST /session/start, DELETE /session/end
        └── query.py           # POST /query/
```

---

## Extending Later

- Add more tools to `app/tools/agent.py` (e.g. aggregation, chart data)
- Add Redis for persistent sessions across restarts
- Swap SQLite for PostgreSQL via SQLAlchemy
- Add more tables to `TABLE_CONTEXT` in `database.py`
- Upgrade model: `phi3-mini` → `llama3` as your hardware allows
