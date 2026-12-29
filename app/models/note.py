from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base


class Note(Base):
    """Nota pessoal ou citação de um livro da estante."""

    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    shelf_item_id: Mapped[int] = mapped_column(ForeignKey("shelf_items.id"), index=True)
    kind: Mapped[str] = mapped_column(String(10))
    page: Mapped[int | None]
    content: Mapped[str] = mapped_column(Text)
