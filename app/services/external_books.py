"""Busca na Open Library e conversão para o nosso formato."""

import httpx

from app.schemas.book import ExternalBook
from app.services.errors import ExternalServiceError

SEARCH_URL = "https://openlibrary.org/search.json"
COVER_URL = "https://covers.openlibrary.org/b/id/{cover_id}-L.jpg"
FIELDS = "title,author_name,first_publish_year,isbn,number_of_pages_median,cover_i"
REQUIRED = ("title", "authors", "total_pages")


async def search(client: httpx.AsyncClient, query: str, limit: int) -> list[ExternalBook]:
    try:
        response = await client.get(
            SEARCH_URL, params={"q": query, "fields": FIELDS, "limit": limit}
        )
        response.raise_for_status()
        return [to_external_book(doc) for doc in response.json()["docs"]]
    # ValueError cobre JSON inválido; os demais, um formato inesperado.
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise ExternalServiceError(
            "Busca externa indisponível. Cadastre o livro manualmente em POST /books"
        ) from error


def to_external_book(doc: dict) -> ExternalBook:
    cover_id = doc.get("cover_i")
    data = {
        "title": doc.get("title") or None,
        "authors": ", ".join(doc.get("author_name") or []) or None,
        "total_pages": doc.get("number_of_pages_median") or None,
        "published_year": doc.get("first_publish_year"),
        "isbn": _pick_isbn(doc.get("isbn") or []),
        "cover_url": COVER_URL.format(cover_id=cover_id) if cover_id else None,
    }
    missing = [field for field in REQUIRED if data[field] is None]
    return ExternalBook(**data, missing_fields=missing)


def _pick_isbn(isbns: list[str]) -> str | None:
    """Prefere o ISBN-13, que é o padrão atual."""
    return next((isbn for isbn in isbns if len(isbn) == 13), isbns[0] if isbns else None)
