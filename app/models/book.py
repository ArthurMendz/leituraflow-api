from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base


class Book(Base):
    """Dados da obra em si, sem nada sobre a minha leitura."""

    __tablename__ = "books"
    __table_args__ = (CheckConstraint("total_pages > 0", name="ck_books_total_pages"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(300), index=True)
    authors: Mapped[str] = mapped_column(String(300))
    total_pages: Mapped[int]
    published_year: Mapped[int | None]
    isbn: Mapped[str | None] = mapped_column(String(13), unique=True)
    cover_url: Mapped[str | None] = mapped_column(String(500))
