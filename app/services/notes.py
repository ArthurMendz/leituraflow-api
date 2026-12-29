from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Note
from app.schemas.note import NoteCreate
from app.services import shelf
from app.services.errors import InvalidDataError, NotFoundError


def list_notes(db: Session, item_id: int) -> list[Note]:
    shelf.get_item(db, item_id)
    query = select(Note).where(Note.shelf_item_id == item_id).order_by(Note.page, Note.id)
    return list(db.scalars(query))


def add_note(db: Session, item_id: int, data: NoteCreate) -> Note:
    item = shelf.get_item(db, item_id)
    if data.page and data.page > item.book.total_pages:
        raise InvalidDataError(f"O livro tem só {item.book.total_pages} páginas")
    note = Note(shelf_item_id=item.id, **data.model_dump())
    db.add(note)
    db.commit()
    return note


def delete_note(db: Session, note_id: int) -> None:
    note = db.get(Note, note_id)
    if note is None:
        raise NotFoundError("Nota não encontrada")
    db.delete(note)
    db.commit()
