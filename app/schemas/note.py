from pydantic import BaseModel, Field

from app.models.enums import NoteKind
from app.schemas.common import LongText, ReadModel


class NoteCreate(BaseModel):
    kind: NoteKind = NoteKind.NOTA
    page: int | None = Field(default=None, gt=0)
    content: LongText


class NoteRead(ReadModel):
    id: int
    shelf_item_id: int
    kind: NoteKind
    page: int | None
    content: str
