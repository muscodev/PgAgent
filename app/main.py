from fastapi import FastAPI
from app.routers import session, query

app = FastAPI(title="Local SQL Agent", version="1.0.0")

app.include_router(session.router, prefix="/session", tags=["Session"])
app.include_router(query.router, prefix="/query", tags=["Query"])

@app.get("/")
def root():
    return {"status": "running", "docs": "/docs"}
