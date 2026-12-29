from datetime import date

from fastapi import APIRouter, status

from app.routes.dependencies import DbSession, Today
from app.schemas.reading_session import SessionCreate, SessionRead
from app.services import sessions

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("", response_model=SessionRead, status_code=status.HTTP_201_CREATED)
def check_in(data: SessionCreate, db: DbSession, today: Today):
    """Registra uma leitura no livro atual."""
    return sessions.check_in(db, data, today)


@router.get("", response_model=list[SessionRead])
def list_sessions(db: DbSession, shelf_item_id: int | None = None, read_on: date | None = None):
    return sessions.list_sessions(db, shelf_item_id, read_on)


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(session_id: int, db: DbSession) -> None:
    sessions.delete_session(db, session_id)
