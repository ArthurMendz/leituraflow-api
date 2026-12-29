from datetime import date

from pydantic import BaseModel, Field, model_validator

from app.models.enums import DayStatus
from app.schemas.common import ReadModel


class SessionCreate(BaseModel):
    """Check-in no livro atual."""

    minutes: int = Field(gt=0, le=1440)
    end_page: int = Field(ge=0, description="Página em que parei")
    start_page: int | None = Field(default=None, ge=0, description="Padrão: página atual")
    read_on: date | None = Field(default=None, description="Padrão: hoje")

    @model_validator(mode="after")
    def pages_in_order(self):
        if self.start_page is not None and self.end_page < self.start_page:
            raise ValueError("end_page não pode ser menor que start_page")
        return self


class SessionRead(ReadModel):
    id: int
    shelf_item_id: int
    read_on: date
    minutes: int
    start_page: int
    end_page: int


class DayProgress(BaseModel):
    day: date
    status: DayStatus
    minutes_read: int
    goal_minutes: int
    streak: int = Field(description="Dias ativos seguidos com a meta cumprida, até hoje")
