from fastapi import APIRouter, HTTPException
from app.models.schemas import StartSessionRequest, SessionResponse
from app.session_store import create_session, delete_session
from datetime import datetime

router = APIRouter()


@router.post("/start", response_model=SessionResponse)
def start_session(body: StartSessionRequest):
    """Create a new session token for a user."""
    token = create_session(body.user_id)
    return SessionResponse(
        token=token,
        user_id=body.user_id,
        created_at=datetime.utcnow().isoformat(),
        message="Session started. Use this token in /query requests."
    )


@router.delete("/end")
def end_session(token: str):
    """End a session and clear its memory."""
    deleted = delete_session(token)
    if not deleted:
        raise HTTPException(status_code=404, detail="Session not found or already expired.")
    return {"message": "Session ended and memory cleared.", "token": token}
