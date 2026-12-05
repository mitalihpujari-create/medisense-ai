"""Geeni AI care & appointment assistant endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.geeni import GeeniChatRequest, GeeniChatResponse, GeeniMessageOut
from app.services.geeni_service import get_geeni_history, process_geeni_message

router = APIRouter(prefix="/ai/geeni", tags=["Geeni AI Assistant"])


@router.post("/chat", response_model=GeeniChatResponse)
def chat_with_geeni(
    payload: GeeniChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GeeniChatResponse:
    """Process a Geeni message with validated intent routing and booking workflow state."""
    return process_geeni_message(db, user=current_user, payload=payload)


@router.get("/history", response_model=list[GeeniMessageOut])
def geeni_chat_history(
    session_id: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[GeeniMessageOut]:
    """Retrieve persisted Geeni chat history for the authenticated user."""
    return get_geeni_history(db, user=current_user, session_id=session_id)
