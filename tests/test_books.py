import httpx
import pytest

from app.main import app
from app.routes.dependencies import get_http_client

COSMOS = {"title": "Cosmos", "authors": "Carl Sagan", "total_pages": 396}


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_and_get_book(client):
    response = client.post("/books", json={**COSMOS, "isbn": "978-0-345-53943-4"})
    assert response.status_code == 201
    book = response.json()
    assert book["isbn"] == "9780345539434"
    assert client.get(f"/books/{book['id']}").json() == book


@pytest.mark.parametrize(
    "change", [{"title": "   "}, {"total_pages": 0}, {"isbn": "123"}, {"authors": None}]
)
def test_rejects_invalid_book(client, change):
    assert client.post("/books", json={**COSMOS, **change}).status_code == 422


def test_isbn_is_unique_but_optional(client):
    assert client.post("/books", json=COSMOS).status_code == 201
    assert client.post("/books", json=COSMOS).status_code == 201
    with_isbn = {**COSMOS, "isbn": "9780345539434"}
    assert client.post("/books", json=with_isbn).status_code == 201
    assert client.post("/books", json=with_isbn).status_code == 409


def test_search_by_title(client):
    client.post("/books", json=COSMOS)
    client.post("/books", json={**COSMOS, "title": "Duna"})
    assert [b["title"] for b in client.get("/books?title=cosm").json()] == ["Cosmos"]
    assert client.get("/books?title=%25").json() == []


def test_update_book(client):
    book = client.post("/books", json=COSMOS).json()
    url = f"/books/{book['id']}"
    updated = client.patch(url, json={"published_year": 1980}).json()
    assert updated == {**book, "published_year": 1980}
    assert client.patch(url, json={"title": None}).status_code == 422
    assert client.patch("/books/999", json={}).status_code == 404


def test_pages_cannot_be_less_than_already_read(client, add_book, start):
    item = start(add_book(pages=300))
    client.post("/sessions", json={"minutes": 30, "end_page": 100})
    url = f"/books/{item['book']['id']}"
    assert client.patch(url, json={"total_pages": 99}).status_code == 409
    assert client.patch(url, json={"total_pages": 100}).status_code == 200


def fake_open_library(handler):
    async def override():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as fake:
            yield fake

    app.dependency_overrides[get_http_client] = override


def test_external_search_uses_our_format(client):
    docs = [
        {
            "title": "Cosmos",
            "author_name": ["Carl Sagan"],
            "first_publish_year": 1980,
            "isbn": ["0345539435", "9780345539434"],
            "number_of_pages_median": 396,
            "cover_i": 42,
        },
        {"title": "Incompleto"},
    ]
    fake_open_library(lambda request: httpx.Response(200, json={"docs": docs}))

    complete, incomplete = client.get("/books/search?q=cosmos").json()
    assert complete["isbn"] == "9780345539434"
    assert complete["missing_fields"] == []
    assert incomplete["missing_fields"] == ["authors", "total_pages"]
    # O resultado completo pode ser salvo como veio.
    assert client.post("/books", json=complete).status_code == 201


def _timeout(request):
    raise httpx.ConnectTimeout("sem resposta", request=request)


@pytest.mark.parametrize(
    "handler",
    [
        _timeout,
        lambda request: httpx.Response(500),
        lambda request: httpx.Response(200, text="<html>"),
        lambda request: httpx.Response(200, json={"outro": "formato"}),
    ],
)
def test_external_failure_suggests_manual_registration(client, handler):
    fake_open_library(handler)
    response = client.get("/books/search?q=cosmos")
    assert response.status_code == 503
    assert "POST /books" in response.json()["detail"]
