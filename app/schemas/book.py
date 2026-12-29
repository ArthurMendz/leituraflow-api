import re
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field

from app.schemas.common import PatchModel, ReadModel, Text300, Text500


def normalize_isbn(value: str | None) -> str | None:
    if value is None:
        return None
    isbn = re.sub(r"[\s-]", "", value).upper()
    if not re.fullmatch(r"\d{9}[\dX]|\d{13}", isbn, flags=re.ASCII):
        raise ValueError("ISBN deve ter 10 ou 13 dígitos")
    return isbn


Isbn = Annotated[str | None, AfterValidator(normalize_isbn)]
Year = Annotated[int, Field(ge=-3000, le=2100)]
Pages = Annotated[int, Field(gt=0, le=50_000)]


class BookCreate(BaseModel):
    title: Text300
    authors: Text300
    total_pages: Pages
    published_year: Year | None = None
    isbn: Isbn = None
    cover_url: Text500 | None = None


class BookUpdate(PatchModel):
    not_null = ("title", "authors", "total_pages")

    title: Text300 | None = None
    authors: Text300 | None = None
    total_pages: Pages | None = None
    published_year: Year | None = None
    isbn: Isbn = None
    cover_url: Text500 | None = None


class BookRead(ReadModel):
    id: int
    title: str
    authors: str
    total_pages: int
    published_year: int | None
    isbn: str | None
    cover_url: str | None


class ExternalBook(BaseModel):
    """Resultado da busca externa, no formato aceito por POST /books."""

    title: str | None
    authors: str | None
    total_pages: int | None
    published_year: int | None
    isbn: str | None
    cover_url: str | None
    missing_fields: list[str] = Field(
        description="Campos obrigatórios que devem ser preenchidos à mão antes de salvar"
    )
