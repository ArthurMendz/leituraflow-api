from datetime import date

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base


class ReadingSession(Base):
    """Um check-in de leitura."""

    __tablename__ = "reading_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    shelf_item_id: Mapped[int] = mapped_column(ForeignKey("shelf_items.id"), index=True)
    read_on: Mapped[date] = mapped_column(index=True)
    minutes: Mapped[int]
    start_page: Mapped[int]
    end_page: Mapped[int]
