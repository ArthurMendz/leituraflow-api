from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Book, ReadingSession, ShelfItem
from app.schemas.book import BookCreate, BookUpdate
from app.services.errors import ConflictError, NotFoundError

ISBN_CONFLICT = "Já existe um livro com esse ISBN"


def get_book(db: Session, book_id: int) -> Book:
    book = db.get(Book, book_id)
    if book is None:
        raise NotFoundError("Livro não encontrado")
    return book


def list_books(db: Session, title: str | None, limit: int, offset: int) -> list[Book]:
    query = select(Book).order_by(Book.title, Book.id).limit(limit).offset(offset)
    if title:
        query = query.where(Book.title.icontains(title, autoescape=True))
    return list(db.scalars(query))


def create_book(db: Session, data: BookCreate) -> Book:
    book = Book(**data.model_dump())
    db.add(book)
    _commit(db)
    return book


def update_book(db: Session, book_id: int, data: BookUpdate) -> Book:
    book = get_book(db, book_id)
    changes = data.model_dump(exclude_unset=True)

    if "total_pages" in changes:
        last_page = db.scalar(
            select(func.max(ReadingSession.end_page))
            .join(ShelfItem, ShelfItem.id == ReadingSession.shelf_item_id)
            .where(ShelfItem.book_id == book_id)
        )
        if last_page and changes["total_pages"] < last_page:
            raise ConflictError(f"Já há leitura registrada até a página {last_page}")

    for field, value in changes.items():
        setattr(book, field, value)
    _commit(db)
    return book


def _commit(db: Session) -> None:
    # A única restrição que chega até aqui sem validação prévia é a do ISBN.
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise ConflictError(ISBN_CONFLICT) from error
