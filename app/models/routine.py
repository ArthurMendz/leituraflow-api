from datetime import date, time

from sqlalchemy import JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base


class Routine(Base):
    """Hábito contínuo. Não depende do livro atual: existe só uma na V1."""

    __tablename__ = "routines"

    id: Mapped[int] = mapped_column(primary_key=True)
    daily_minutes: Mapped[int]
    period: Mapped[str | None] = mapped_column(String(10))
    fixed_time: Mapped[time | None]
    active_days: Mapped[list[str]] = mapped_column(JSON)
    created_on: Mapped[date]
