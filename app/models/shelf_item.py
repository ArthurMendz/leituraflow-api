from datetime import date

from sqlalchemy import Enum, ForeignKey, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base
from app.models.book import Book
from app.models.enums import ShelfStatus

ONLY_READING = text("status = 'lendo'")


class ShelfItem(Base):
    """Minha relação com o livro: status, datas, prazo e avaliação."""

    __tablename__ = "shelf_items"
    __table_args__ = (
        # O próprio banco garante no máximo um livro em "lendo".
        Index(
            "uq_shelf_items_one_reading",
            "status",
            unique=True,
            sqlite_where=ONLY_READING,
            postgresql_where=ONLY_READING,
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id"), unique=True)
    status: Mapped[ShelfStatus] = mapped_column(
        Enum(
            ShelfStatus,
            native_enum=False,
            length=20,
            values_callable=lambda enum: [member.value for member in enum],
        )
    )
    priority: Mapped[int] = mapped_column(default=0)
    reason: Mapped[str | None] = mapped_column(String(500))
    started_at: Mapped[date | None]
    # Último dia em que o livro entrou em "lendo"; ignora o tempo em pausa.
    active_since: Mapped[date | None]
    target_date: Mapped[date | None]
    finished_at: Mapped[date | None]
    rating: Mapped[int | None]
    review: Mapped[str | None] = mapped_column(Text)

    book: Mapped[Book] = relationship()
