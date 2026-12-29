from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator

from app.models.enums import AlertType, ShelfStatus
from app.schemas.book import BookRead
from app.schemas.common import LongText, PatchModel, ReadModel, Text500

Priority = Annotated[int, Field(ge=0, le=10, description="Maior número = lido primeiro")]


class ShelfCreate(BaseModel):
    book_id: int
    status: Literal[ShelfStatus.LISTA_DESEJO, ShelfStatus.QUERO_LER] = ShelfStatus.QUERO_LER
    priority: Priority = 0
    reason: Text500 | None = None


class ShelfUpdate(PatchModel):
    not_null = ("status", "priority")

    status: ShelfStatus | None = None
    priority: Priority | None = None
    reason: Text500 | None = None
    target_date: date | None = None


class ReadingPlan(BaseModel):
    """Prazo opcional: em dias ou em data, nunca os dois."""

    started_at: date | None = Field(default=None, description="Padrão: hoje. Só na primeira vez")
    target_days: int | None = Field(default=None, gt=0, le=3650)
    target_date: date | None = None

    @model_validator(mode="after")
    def only_one_target(self):
        if self.target_days is not None and self.target_date is not None:
            raise ValueError("informe target_days ou target_date, não os dois")
        return self


class FinishReading(BaseModel):
    rating: int | None = Field(default=None, ge=1, le=5)
    review: LongText | None = None
    start_next: bool = Field(
        default=False, description="Inicia o próximo livro da fila 'quero_ler'"
    )


class ShelfRead(ReadModel):
    id: int
    status: ShelfStatus
    priority: int
    reason: str | None
    started_at: date | None
    target_date: date | None
    finished_at: date | None
    rating: int | None
    review: str | None
    book: BookRead


class FinishResult(BaseModel):
    finished: ShelfRead
    next: ShelfRead | None


class ShelfProgress(BaseModel):
    shelf_item_id: int
    current_page: int
    total_pages: int
    percent: float
    total_minutes: int
    pages_per_hour: float | None
    estimated_minutes_left: int


class Alert(BaseModel):
    type: AlertType
    message: str
