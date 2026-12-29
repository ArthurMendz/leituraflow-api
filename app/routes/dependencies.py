from collections.abc import AsyncGenerator
from datetime import date
from typing import Annotated

import httpx
from fastapi import Depends
from sqlalchemy.orm import Session

from app.database.connection import get_db


def get_today() -> date:
    """Isolado para os testes poderem escolher que dia é hoje."""
    return date.today()


async def get_http_client() -> AsyncGenerator[httpx.AsyncClient]:
    async with httpx.AsyncClient(timeout=10) as client:
        yield client


DbSession = Annotated[Session, Depends(get_db)]
Today = Annotated[date, Depends(get_today)]
HttpClient = Annotated[httpx.AsyncClient, Depends(get_http_client)]
