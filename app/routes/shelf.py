from fastapi import APIRouter, status

from app.models.enums import ShelfStatus
from app.routes.dependencies import DbSession, Today
from app.schemas.note import NoteCreate, NoteRead
from app.schemas.shelf import (
    FinishReading,
    FinishResult,
    ReadingPlan,
    ShelfCreate,
    ShelfProgress,
    ShelfRead,
    ShelfUpdate,
)
from app.services import notes, progress, shelf

router = APIRouter(prefix="/shelf", tags=["shelf"])


@router.post("", response_model=ShelfRead, status_code=status.HTTP_201_CREATED)
def add_to_shelf(data: ShelfCreate, db: DbSession):
    return shelf.add_item(db, data)


@router.get("", response_model=list[ShelfRead])
def list_shelf(db: DbSession, status: ShelfStatus | None = None):
    return shelf.list_items(db, status)


@router.get("/{item_id}", response_model=ShelfRead)
def get_shelf_item(item_id: int, db: DbSession):
    return shelf.get_item(db, item_id)


@router.patch("/{item_id}", response_model=ShelfRead)
def update_shelf_item(item_id: int, data: ShelfUpdate, db: DbSession, today: Today):
    return shelf.update_item(db, item_id, data, today)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_from_shelf(item_id: int, db: DbSession) -> None:
    shelf.delete_item(db, item_id)


@router.post("/{item_id}/start", response_model=ShelfRead)
def start_reading(item_id: int, plan: ReadingPlan, db: DbSession, today: Today):
    """Inicia ou retoma um livro, com prazo opcional."""
    return shelf.start_reading(db, item_id, plan, today)


@router.post("/{item_id}/finish", response_model=FinishResult)
def finish_reading(item_id: int, data: FinishReading, db: DbSession, today: Today):
    """Conclui o livro atual e, se pedido, inicia o próximo com a mesma rotina."""
    finished, next_item = shelf.finish_reading(db, item_id, data, today)
    return {"finished": finished, "next": next_item}


@router.get("/{item_id}/progress", response_model=ShelfProgress)
def get_reading_progress(item_id: int, db: DbSession):
    return progress.get_item_progress(db, item_id)


@router.get("/{item_id}/notes", response_model=list[NoteRead])
def list_notes(item_id: int, db: DbSession):
    return notes.list_notes(db, item_id)


@router.post(
    "/{item_id}/notes", response_model=NoteRead, status_code=status.HTTP_201_CREATED
)
def add_note(item_id: int, data: NoteCreate, db: DbSession):
    return notes.add_note(db, item_id, data)
