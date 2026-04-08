from pydantic import BaseModel
from pydantic_ai import Agent
from .agent import _model
from app.db.database import execute_safe_query

# ── Output Models ────────────────────────────────────────────────
class SQLQuery(BaseModel):
    sql: str


class SummaryOutput(BaseModel):
    summary: str


# ── Pipeline Class ───────────────────────────────────────────────
class SQLPipeline:

    def __init__(self, model, table_context: str):
        self.model = model
        self.table_context = table_context

        # SQL Generator Agent
        self.sql_agent = Agent(
            model=self.model,
            output_type=SQLQuery,
            retries=3,
            system_prompt=("""
You are a strict SQL generator.
strinctly Return  result in below format of json only :
{
  "sql": <query>,
}

Rules:
- Only SELECT queries
""")
        )

        # Summary Agent
        self.summary_agent = Agent(
            model=self.model,
            output_type=SummaryOutput,
            retries=3,
            system_prompt=( """

You are a data summarization assistant.

Return ONLY valid JSON.

Schema:
{
  "summary": "string"
}

Example:

Input:
User Question: How many orders?
SQL Query: SELECT COUNT(*) FROM orders;
Database Result: [{"count": 5}]

Output:
{"summary": "There are 5 orders in total."}
"""),
        )

        
    # ── Step 1: Generate SQL ─────────────────────────────────────
    async def generate_sql(self, question: str, user_id: str, history: str) -> SQLQuery:
        prompt = f"""
Schema:
{self.table_context}


Question:
{question}
"""
        print(prompt)
        result = await self.sql_agent.run(prompt)
        return result.output

    # ── Step 2: Validate SQL ─────────────────────────────────────
    def validate_sql(self, sql: str):
        banned = ["UPDATE", "DELETE", "INSERT", "DROP", "ALTER", "TRUNCATE"]
        if any(word in sql.upper() for word in banned):
            raise ValueError(f"Unsafe SQL detected: {sql}")

        if "SELECT" not in sql.upper():
            raise ValueError("Only SELECT queries are allowed")

    # ── Step 3: Execute Query ────────────────────────────────────
    def execute_query(self, sql: str):
        """
        Replace this with your real DB logic
        """
        print(f"[DB] Executing: {sql}")

        """
        Execute a SELECT SQL query and return columns and rows.
        Only safe SELECT queries are allowed.
        Args:
            sql: A valid SELECT SQL query with a LIMIT clause.
        """
        try:
            columns, rows = execute_safe_query(sql)
            return {"columns": columns, "rows": rows, "row_count": len(rows)}
        except ValueError as e:
            return {"error": str(e)}

    # ── Step 4: Summarize Result ─────────────────────────────────
    async def summarize(self, question: str, sql: str, db_result) -> SummaryOutput:
        prompt = f"""
User Question:
{question}

SQL Query:
{sql}

Database Result:
{db_result}

Return JSON only.
"""

        result = await self.summary_agent.run(prompt)
        return result.output

    # ── Optional: Self-correct SQL if DB fails ───────────────────
    async def fix_sql(self, question: str, bad_sql: str, error: str) -> str:
        prompt = f"""
The following SQL failed:

SQL:
{bad_sql}

Error:
{error}

User Question:
{question}

Fix the SQL. Return ONLY SQL.
"""
        result = await self.sql_agent.run(prompt)
        return result.output.sql

    # ── Main Pipeline Runner ─────────────────────────────────────
    async def run(self, question: str, user_id: str, history: str = ""):

        # 1. Generate SQL
        sql_data = await self.generate_sql(question, user_id, history)
        print(sql_data)
        sql = sql_data.sql

        # 2. Validate
        self.validate_sql(sql)
        print("validation success")
        # 3. Execute (with retry fix loop)
        try:
            db_result = self.execute_query(sql)
        except Exception as e:
            print("[ERROR] SQL failed, trying to fix...")
            fixed_sql = await self.fix_sql(question, sql, str(e))
            self.validate_sql(fixed_sql)
            db_result = self.execute_query(fixed_sql)
            sql = fixed_sql  # update

        print(db_result)
        # 4. Summarize
        summary = await self.summarize(question, sql, db_result)
        print(summary)

        # 5. Final response
        return {
            "sql": sql,
            "data": db_result,
            "summary": summary.summary
        }