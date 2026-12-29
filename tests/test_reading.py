from datetime import timedelta

import pytest

DAY = timedelta(days=1)


@pytest.fixture
def read(client):
    def _read(minutes, end_page, **data):
        payload = {"minutes": minutes, "end_page": end_page, **data}
        return client.post("/sessions", json=payload)

    return _read


def alert_types(client):
    return [alert["type"] for alert in client.get("/alerts").json()]


def test_routine_validation(client):
    assert client.get("/routine").status_code == 404
    base = {"daily_minutes": 20, "active_days": ["ter", "seg", "ter"]}
    assert client.put("/routine", json=base).status_code == 422
    both = {**base, "period": "noite", "fixed_time": "21:00"}
    assert client.put("/routine", json=both).status_code == 422
    saved = client.put("/routine", json={**base, "fixed_time": "21:00"}).json()
    assert saved["active_days"] == ["seg", "ter"]


def test_routine_is_replaced_not_duplicated(client, routine):
    client.put("/routine", json={**routine, "daily_minutes": 45})
    assert client.get("/routine").json()["daily_minutes"] == 45


def test_check_in_needs_a_current_book(read):
    assert read(10, 5).status_code == 409


def test_check_in_continues_from_current_page(add_book, start, read):
    start(add_book())
    assert read(20, 15).json()["start_page"] == 0
    assert read(20, 30).json()["start_page"] == 15


def test_check_in_validation(add_book, start, read):
    start(add_book(pages=100))
    read(20, 50)
    assert read(20, 40).status_code == 422
    assert read(20, 101).status_code == 422
    assert read(0, 60).status_code == 422
    assert read(20, 60, read_on="2026-06-02").status_code == 422
    assert read(20, 60, read_on="2026-05-31").status_code == 422


def test_day_status(client, add_book, start, read, routine, clock):
    start(add_book())
    status = lambda: client.get("/progress").json()["status"]  # noqa: E731
    assert status() == "pendente"
    read(10, 5)
    assert status() == "parcial"
    read(10, 10)
    assert status() == "cumprida"
    clock.today += 5 * DAY  # sábado
    assert status() == "folga"


def test_streak_skips_days_off_and_breaks_on_missed_day(
    client, add_book, start, read, routine, clock
):
    start(add_book())
    streak = lambda: client.get("/progress").json()["streak"]  # noqa: E731
    clock.today += 3 * DAY  # quinta
    read(20, 10)
    clock.today += DAY  # sexta
    read(20, 20)
    assert streak() == 2
    clock.today += 3 * DAY  # segunda: fim de semana não quebra, e hoje ainda não acabou
    assert streak() == 2
    read(20, 30)
    assert streak() == 3
    clock.today += 2 * DAY  # quarta: terça ficou sem leitura
    assert streak() == 0


def test_item_progress(client, add_book, start, read):
    item = start(add_book(pages=200))
    url = f"/shelf/{item['id']}/progress"
    assert client.get(url).json()["pages_per_hour"] is None
    read(60, 50)
    progress = client.get(url).json()
    assert progress["percent"] == 25.0
    assert progress["pages_per_hour"] == 50.0
    assert progress["estimated_minutes_left"] == 180


def test_deadline_alert(client, add_book, start, routine):
    # 300 páginas a 2 min cada = 600 min; até 12/06 há 10 dias úteis = 200 min.
    item = start(add_book(pages=300), target_date="2026-06-12")
    alert = client.get("/alerts").json()[0]
    assert alert["type"] == "prazo_apertado"
    assert "600 min" in alert["message"] and "60 min por dia" in alert["message"]

    client.patch(f"/shelf/{item['id']}", json={"target_date": "2026-12-31"})
    assert alert_types(client) == []


def test_overdue_alert(client, add_book, start, read, routine, clock):
    start(add_book(), target_days=1)
    clock.today += 2 * DAY
    read(20, 10)
    assert alert_types(client) == ["prazo_vencido"]


def test_pending_days_alert_ignores_pause(client, add_book, start, read, routine, clock):
    item = start(add_book())
    assert alert_types(client) == []
    clock.today += 3 * DAY
    alert = client.get("/alerts").json()[0]
    assert alert["type"] == "dias_pendentes"
    assert alert["message"].startswith("3 dia(s)")

    client.patch(f"/shelf/{item['id']}", json={"status": "pausado"})
    assert alert_types(client) == []
    clock.today += 7 * DAY
    start(item)
    assert alert_types(client) == []


def test_alert_without_routine(client, add_book, start):
    assert alert_types(client) == []
    start(add_book())
    assert alert_types(client) == ["sem_rotina"]


def test_sessions_can_be_filtered_and_deleted(client, add_book, start, read):
    start(add_book())
    session = read(20, 10).json()
    assert client.get("/sessions?read_on=2026-06-01").json() == [session]
    assert client.get("/sessions?read_on=2026-05-01").json() == []
    assert client.delete(f"/sessions/{session['id']}").status_code == 204
    assert client.delete(f"/sessions/{session['id']}").status_code == 404


def test_stats(client, add_book, start, read):
    empty = client.get("/stats").json()
    assert empty["average_rating"] is None and empty["total_minutes"] == 0

    item = start(add_book())
    read(30, 20)
    client.post(f"/shelf/{item['id']}/finish", json={"rating": 4})
    stats = client.get("/stats").json()
    assert stats["books_by_status"]["concluido"] == 1
    assert stats["total_minutes"] == 30
    assert stats["total_pages_read"] == 20
    assert stats["average_rating"] == 4.0
