"""
Startup script — bootstraps DB then launches uvicorn.
Run: python run.py
"""
from app.db.database import bootstrap_db
import uvicorn

if __name__ == "__main__":
    print("🗄  Bootstrapping database...")
    bootstrap_db()
    print("✅  DB ready.")
    print("🚀  Starting Local SQL Agent on http://localhost:8000")
    print("📖  API docs at http://localhost:8000/docs\n")
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
