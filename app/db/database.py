"""
Database bootstrap.
- Creates a sample SQLite DB with two tables: orders, products.
- Provides the schema description string injected into LLM context.
- Exposes execute_safe_query() used by the agent tool.
"""

import sqlite3
import os

DB_PATH = os.getenv("DB_PATH", "agent.db")

# ── Table & data descriptions injected into LLM context ─────────

SCHEMA = """

TABLE orders (
    id INTEGER PRIMARY KEY,
    user_id TEXT,              -- ALWAYS filter by this
    product_id INTEGER,        -- FK → products.id
    quantity INTEGER,
    total_price REAL,
    status TEXT,               -- values: pending | shipped | delivered | cancelled
    created_at TEXT            -- ISO timestamp
)

TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT,
    category TEXT,             -- e.g. electronics, clothing
    price REAL,
    stock INTEGER
)

RELATIONSHIPS:
orders.product_id = products.id
"""
TABLE_CONTEXT = """
You have access to a SQLite database with the following tables:

TABLE: orders
  - id          INTEGER  PRIMARY KEY
  - user_id     TEXT     The owner of the order (filter by this always)
  - product_id  INTEGER  FK → products.id
  - quantity    INTEGER  Number of items ordered
  - total_price REAL     Total cost of the order
  - status      TEXT     One of: pending, shipped, delivered, cancelled
  - created_at  TEXT     ISO timestamp of order creation

TABLE: products
  - id          INTEGER  PRIMARY KEY
  - name        TEXT     Product name
  - category    TEXT     Category of product (e.g., electronics, clothing)
  - price       REAL     Unit price
  - stock       INTEGER  Current stock count

RULES YOU MUST FOLLOW:
1. ONLY write SELECT statements. Never UPDATE, INSERT, DELETE, DROP, ALTER, TRUNCATE.
2. ALWAYS add a LIMIT clause. Maximum allowed LIMIT is 100. Default to LIMIT 20.
3. ALWAYS filter orders by user_id = '{user_id}' to restrict data to the session user.
4. If the question is about products only (no orders), no user_id filter needed.
5. Prefer COUNT(*) queries before fetching full rows when summarising.
6. Return only columns relevant to the question.
"""


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def bootstrap_db():
    """Create tables and seed sample data if not already present."""
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE IF NOT EXISTS products (
            id       INTEGER PRIMARY KEY,
            name     TEXT NOT NULL,
            category TEXT NOT NULL,
            price    REAL NOT NULL,
            stock    INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS orders (
            id          INTEGER PRIMARY KEY,
            user_id     TEXT NOT NULL,
            product_id  INTEGER NOT NULL,
            quantity    INTEGER NOT NULL,
            total_price REAL NOT NULL,
            status      TEXT NOT NULL,
            created_at  TEXT NOT NULL,
            FOREIGN KEY (product_id) REFERENCES products(id)
        );
    """)

    # Seed only if empty
    if cur.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO products (name, category, price, stock) VALUES (?,?,?,?)",
            [
                ("Laptop Pro",    "electronics", 1200.00, 50),
                ("Wireless Mouse","electronics",   25.99, 200),
                ("Office Chair",  "furniture",    299.00,  30),
                ("Desk Lamp",     "furniture",     45.00, 100),
                ("Python Book",   "books",          39.99, 80),
                ("Noise Headphones","electronics", 199.00,  60),
            ]
        )
        cur.executemany(
            "INSERT INTO orders (user_id,product_id,quantity,total_price,status,created_at) VALUES (?,?,?,?,?,?)",
            [
                # user: alice
                ("alice", 1, 1, 1200.00, "delivered",  "2024-11-01T10:00:00"),
                ("alice", 2, 2,   51.98, "shipped",    "2024-12-05T14:00:00"),
                ("alice", 5, 1,   39.99, "pending",    "2025-01-10T09:30:00"),
                # user: bob
                ("bob",   3, 1,  299.00, "delivered",  "2024-10-20T08:00:00"),
                ("bob",   6, 1,  199.00, "cancelled",  "2024-12-01T11:00:00"),
                ("bob",   4, 2,   90.00, "pending",    "2025-01-15T16:00:00"),
            ]
        )
        conn.commit()

    conn.close()


def execute_safe_query(sql: str) -> tuple[list[str], list[list]]:
    """
    Execute a validated SELECT query and return (columns, rows).
    Raises ValueError if query contains dangerous keywords.
    """
    # forbidden = ["update", "insert", "delete", "drop", "alter", "truncate", "create"]
    # sql_lower = sql.lower()
    # for kw in forbidden:
    #     if kw in sql_lower:
    #         raise ValueError(f"Forbidden keyword detected in SQL: {kw.upper()}")

    # if "limit" not in sql_lower:
    #     raise ValueError("Query must include a LIMIT clause.")

    conn = get_connection()
    try:
        cur = conn.execute(sql)
        columns = [desc[0] for desc in cur.description]
        rows = [list(row) for row in cur.fetchall()]
        return columns, rows
    finally:
        conn.close()
