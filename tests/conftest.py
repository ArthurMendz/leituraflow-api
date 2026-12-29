from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401  (registra as tabelas na Base)
from app.database.connection import Base, enable_sqlite_foreign_keys, get_db
from app.main import app as api
from app.routes.dependencies import get_today

# Uma segunda-feira: facilita raciocinar sobre dias ativos.
MONDAY = date(2026, 6, 1)


class Clock:
    """Permite que o teste escolha que dia é hoje."""

    def __init__(self) -> None:
        self.today = MONDAY


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def client(clock):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    enable_sqlite_foreign_keys(engine)
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)

    def override_db():
        with session_factory() as db:
            yield db

    api.dependency_overrides[get_db] = override_db
    api.dependency_overrides[get_today] = lambda: clock.today
    with TestClient(api) as test_client:
        yield test_client
    api.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture
def add_book(client):
    """Cadastra um livro, põe na estante e devolve o item."""

    def _add(title="Cosmos", pages=300, **shelf_data) -> dict:
        book = client.post(
            "/books", json={"title": title, "authors": "Autor", "total_pages": pages}
        ).json()
        response = client.post("/shelf", json={"book_id": book["id"], **shelf_data})
        assert response.status_code == 201
        return response.json()

    return _add


@pytest.fixture
def start(client):
    def _start(item: dict, **plan) -> dict:
        response = client.post(f"/shelf/{item['id']}/start", json=plan)
        assert response.status_code == 200, response.text
        return response.json()

    return _start


@pytest.fixture
def routine(client):
    """20 minutos à noite, de segunda a sexta."""
    data = {
        "daily_minutes": 20,
        "period": "noite",
        "active_days": ["seg", "ter", "qua", "qui", "sex"],
    }
    response = client.put("/routine", json=data)
    assert response.status_code == 200
    return response.json()
