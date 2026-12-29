from fastapi import APIRouter, status

from app.routes.dependencies import DbSession
from app.services import notes

router = APIRouter(prefix="/notes", tags=["notes"])


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: int, db: DbSession) -> None:
    notes.delete_note(db, note_id)
