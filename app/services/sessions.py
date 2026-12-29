from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import ReadingSession
from app.schemas.reading_session import SessionCreate
from app.services import shelf
from app.services.errors import ConflictError, InvalidDataError, NotFoundError


def current_page(db: Session, item_id: int) -> int:
    last = db.scalar(
        select(func.max(ReadingSession.end_page)).where(ReadingSession.shelf_item_id == item_id)
    )
    return last or 0


def list_sessions(db: Session, item_id: int | None, day: date | None) -> list[ReadingSession]:
    query = select(ReadingSession).order_by(
        ReadingSession.read_on.desc(), ReadingSession.id.desc()
    )
    if item_id is not None:
        query = query.where(ReadingSession.shelf_item_id == item_id)
    if day is not None:
        query = query.where(ReadingSession.read_on == day)
    return list(db.scalars(query))


def check_in(db: Session, data: SessionCreate, today: date) -> ReadingSession:
    item = shelf.get_current(db)
    if item is None:
        raise ConflictError("Nenhum livro em leitura. Inicie um em POST /shelf/{id}/start")

    read_on = data.read_on or today
    if read_on > today:
        raise InvalidDataError("read_on não pode estar no futuro")
    if read_on < item.started_at:
        raise InvalidDataError("read_on é anterior ao início da leitura")

    start_page = data.start_page
    if start_page is None:
        start_page = current_page(db, item.id)
    if data.end_page < start_page:
        raise InvalidDataError(f"end_page não pode ser menor que a página inicial ({start_page})")
    if data.end_page > item.book.total_pages:
        raise InvalidDataError(f"O livro tem só {item.book.total_pages} páginas")

    session = ReadingSession(
        shelf_item_id=item.id,
        read_on=read_on,
        minutes=data.minutes,
        start_page=start_page,
        end_page=data.end_page,
    )
    db.add(session)
    db.commit()
    return session


def delete_session(db: Session, session_id: int) -> None:
    session = db.get(ReadingSession, session_id)
    if session is None:
        raise NotFoundError("Sessão não encontrada")
    db.delete(session)
    db.commit()
