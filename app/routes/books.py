from typing import Annotated

from fastapi import APIRouter, Query, status

from app.routes.dependencies import DbSession, HttpClient
from app.schemas.book import BookCreate, BookRead, BookUpdate, ExternalBook
from app.services import books, external_books

router = APIRouter(prefix="/books", tags=["books"])


@router.post("", response_model=BookRead, status_code=status.HTTP_201_CREATED)
def create_book(data: BookCreate, db: DbSession):
    return books.create_book(db, data)


@router.get("", response_model=list[BookRead])
def list_books(
    db: DbSession,
    title: str | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return books.list_books(db, title, limit, offset)


# Precisa vir antes de /{book_id}, senão "search" seria lido como um id.
@router.get("/search", response_model=list[ExternalBook])
async def search_external_books(
    client: HttpClient,
    q: Annotated[str, Query(min_length=3)],
    limit: Annotated[int, Query(ge=1, le=20)] = 5,
):
    """Busca na Open Library. Complete `missing_fields` e envie para `POST /books`."""
    return await external_books.search(client, q, limit)


@router.get("/{book_id}", response_model=BookRead)
def get_book(book_id: int, db: DbSession):
    return books.get_book(db, book_id)


@router.patch("/{book_id}", response_model=BookRead)
def update_book(book_id: int, data: BookUpdate, db: DbSession):
    return books.update_book(db, book_id, data)
