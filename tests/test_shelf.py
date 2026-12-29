import pytest


def test_same_book_twice_is_conflict(client, add_book):
    item = add_book()
    response = client.post("/shelf", json={"book_id": item["book"]["id"]})
    assert response.status_code == 409


def test_unknown_book_is_not_found(client):
    assert client.post("/shelf", json={"book_id": 999}).status_code == 404


def test_filter_by_status_ordered_by_priority(client, add_book):
    add_book("Baixa", priority=1)
    add_book("Alta", priority=9)
    add_book("Desejo", status="lista_desejo")
    items = client.get("/shelf?status=quero_ler").json()
    assert [i["book"]["title"] for i in items] == ["Alta", "Baixa"]
    assert client.get("/shelf?status=invalido").status_code == 422


def test_only_one_book_being_read(client, add_book, start):
    start(add_book("Cosmos"))
    other = add_book("Duna")
    response = client.post(f"/shelf/{other['id']}/start", json={})
    assert response.status_code == 409
    assert "Cosmos" in response.json()["detail"]
    patch = client.patch(f"/shelf/{other['id']}", json={"status": "lendo"})
    assert patch.status_code == 409


def test_start_with_target_in_days_or_date(client, add_book, start):
    item = start(add_book(), target_days=30)
    assert item["started_at"] == "2026-06-01"
    assert item["target_date"] == "2026-07-01"

    other = add_book("Duna")
    both = {"target_days": 5, "target_date": "2026-07-01"}
    assert client.post(f"/shelf/{other['id']}/start", json=both).status_code == 422


def test_dates_must_make_sense(client, add_book):
    url = f"/shelf/{add_book()['id']}/start"
    assert client.post(url, json={"started_at": "2026-06-02"}).status_code == 422
    assert client.post(url, json={"target_date": "2026-05-01"}).status_code == 422
    # As tentativas inválidas não podem ter iniciado o livro.
    assert client.get("/shelf?status=lendo").json() == []


def test_pause_and_resume_keeps_start_date(client, add_book, start, clock):
    item = start(add_book())
    url = f"/shelf/{item['id']}"
    assert client.patch(url, json={"status": "pausado"}).json()["status"] == "pausado"
    clock.today = clock.today.replace(day=10)
    assert start(item)["started_at"] == "2026-06-01"


@pytest.mark.parametrize("status", ["pausado", "concluido", "abandonado"])
def test_cannot_skip_reading(client, add_book, status):
    response = client.patch(f"/shelf/{add_book()['id']}", json={"status": status})
    assert response.status_code == 409


def test_finish_starts_next_and_keeps_routine(client, add_book, start, routine, clock):
    current = start(add_book("Cosmos"))
    add_book("Depois", priority=1)
    add_book("Próximo", priority=5)
    clock.today = clock.today.replace(day=20)

    result = client.post(
        f"/shelf/{current['id']}/finish",
        json={"rating": 5, "review": "Ótimo", "start_next": True},
    ).json()

    assert result["finished"]["status"] == "concluido"
    assert result["finished"]["finished_at"] == "2026-06-20"
    assert result["finished"]["rating"] == 5
    assert result["next"]["book"]["title"] == "Próximo"
    assert result["next"]["status"] == "lendo"
    assert client.get("/routine").json() == routine
    assert len(client.get("/shelf?status=concluido").json()) == 1


def test_finish_with_empty_queue(client, add_book, start):
    item = start(add_book())
    result = client.post(f"/shelf/{item['id']}/finish", json={"start_next": True}).json()
    assert result["next"] is None


def test_finished_book_is_final(client, add_book, start):
    item = start(add_book())
    client.post(f"/shelf/{item['id']}/finish", json={})
    response = client.patch(f"/shelf/{item['id']}", json={"status": "lendo"})
    assert response.status_code == 409


def test_delete_only_without_history(client, add_book, start):
    empty = add_book("Vazio")
    assert client.delete(f"/shelf/{empty['id']}").status_code == 204
    assert client.get(f"/shelf/{empty['id']}").status_code == 404

    item = start(add_book())
    client.post("/sessions", json={"minutes": 10, "end_page": 5})
    assert client.delete(f"/shelf/{item['id']}").status_code == 409


def test_notes(client, add_book):
    url = f"/shelf/{add_book(pages=100)['id']}/notes"
    quote = {"kind": "citacao", "page": 10, "content": "Trecho marcado"}
    note = client.post(url, json=quote)
    assert note.status_code == 201
    assert client.post(url, json={**quote, "page": 101}).status_code == 422
    assert client.get(url).json() == [note.json()]
    assert client.delete(f"/notes/{note.json()['id']}").status_code == 204
    assert client.get(url).json() == []
