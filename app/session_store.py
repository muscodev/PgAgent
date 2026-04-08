"""
In-memory session store keyed by UUID token.

Each session holds:
  - user_id          : restricts data to this user in every query
  - history          : list of past (question, sql, explanation) dicts
  - created_at       : datetime of session start

Limits:
  - MAX_HISTORY      : max conversation turns remembered per session
  - SESSION_TTL_MINS : sessions expire after this many minutes of inactivity
"""

import uuid
from datetime import datetime, timedelta
from threading import Lock

# ── Tuneable limits ──────────────────────────────────────────────
MAX_HISTORY      = int(10)   # max turns kept in memory per session
SESSION_TTL_MINS = int(30)   # session expires after 30 min inactivity

# ── Store & lock ─────────────────────────────────────────────────
_store: dict[str, dict] = {}
_lock  = Lock()


def create_session(user_id: str) -> str:
    token = str(uuid.uuid4())
    with _lock:
        _store[token] = {
            "user_id"    : user_id,
            "history"    : [],          # list[dict{question, sql, explanation}]
            "created_at" : datetime.utcnow(),
            "last_active": datetime.utcnow(),
        }
    return token


def get_session(token: str) -> dict | None:
    with _lock:
        session = _store.get(token)
        if session is None:
            return None
        # TTL check
        if datetime.utcnow() - session["last_active"] > timedelta(minutes=SESSION_TTL_MINS):
            del _store[token]
            return None
        session["last_active"] = datetime.utcnow()
        return session


def add_to_history(token: str, question: str, sql: str, explanation: str):
    with _lock:
        session = _store.get(token)
        if session is None:
            return
        session["history"].append({
            "question"   : question,
            "sql"        : sql,
            "explanation": explanation,
        })
        # Trim oldest turns if over limit
        if len(session["history"]) > MAX_HISTORY:
            session["history"] = session["history"][-MAX_HISTORY:]


def delete_session(token: str) -> bool:
    with _lock:
        if token in _store:
            del _store[token]
            return True
        return False


def build_history_context(history: list[dict]) -> str:
    """Format past turns into a readable context string for the LLM."""
    if not history:
        return ""
    lines = ["Previous questions in this session:"]
    for i, turn in enumerate(history, 1):
        lines.append(f"  Q{i}: {turn['question']}")
        lines.append(f"  SQL{i}: {turn['sql']}")
    return "\n".join(lines)
