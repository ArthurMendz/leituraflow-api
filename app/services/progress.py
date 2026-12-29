"""Cálculos sobre as sessões: status do dia, streak, ritmo, alertas e estatísticas."""

from datetime import date, timedelta
from math import ceil

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import ReadingSession, Routine, ShelfItem
from app.models.enums import AlertType, DayStatus, ShelfStatus
from app.schemas.reading_session import DayProgress
from app.schemas.shelf import Alert, ShelfProgress
from app.schemas.stats import Stats
from app.services import shelf
from app.services.routine import find_routine, get_routine, is_active_day
from app.services.sessions import current_page

# Usado só enquanto ainda não há sessões para medir o ritmo real.
DEFAULT_MINUTES_PER_PAGE = 2.0
ONE_DAY = timedelta(days=1)


def minutes_by_day(db: Session) -> dict[date, int]:
    rows = db.execute(
        select(ReadingSession.read_on, func.sum(ReadingSession.minutes)).group_by(
            ReadingSession.read_on
        )
    )
    return {day: minutes for day, minutes in rows}


def day_status(routine: Routine, day: date, minutes: int) -> DayStatus:
    if minutes >= routine.daily_minutes:
        return DayStatus.CUMPRIDA
    if minutes > 0:
        return DayStatus.PARCIAL
    return DayStatus.PENDENTE if is_active_day(routine, day) else DayStatus.FOLGA


def calculate_streak(routine: Routine, minutes: dict[date, int], today: date) -> int:
    """Volta no tempo a partir de hoje. Dia de folga não conta nem quebra a sequência."""
    if not minutes:
        return 0
    streak = 0
    day = today
    first_day = min(minutes)
    while day >= first_day:
        if is_active_day(routine, day):
            if minutes.get(day, 0) >= routine.daily_minutes:
                streak += 1
            elif day != today:  # hoje ainda dá tempo de cumprir
                break
        day -= ONE_DAY
    return streak


def get_day_progress(db: Session, day: date, today: date) -> DayProgress:
    routine = get_routine(db)
    minutes = minutes_by_day(db)
    read = minutes.get(day, 0)
    return DayProgress(
        day=day,
        status=day_status(routine, day, read),
        minutes_read=read,
        goal_minutes=routine.daily_minutes,
        streak=calculate_streak(routine, minutes, today),
    )


def get_item_progress(db: Session, item_id: int) -> ShelfProgress:
    item = shelf.get_item(db, item_id)
    minutes, pages = db.execute(
        select(
            func.coalesce(func.sum(ReadingSession.minutes), 0),
            func.coalesce(func.sum(ReadingSession.end_page - ReadingSession.start_page), 0),
        ).where(ReadingSession.shelf_item_id == item.id)
    ).one()
    page = current_page(db, item.id)
    total = item.book.total_pages
    minutes_per_page = minutes / pages if pages else DEFAULT_MINUTES_PER_PAGE
    return ShelfProgress(
        shelf_item_id=item.id,
        current_page=page,
        total_pages=total,
        percent=round(page / total * 100, 1),
        total_minutes=minutes,
        pages_per_hour=round(pages / minutes * 60, 1) if pages else None,
        estimated_minutes_left=ceil((total - page) * minutes_per_page),
    )


def get_alerts(db: Session, today: date) -> list[Alert]:
    """Alertas do livro atual. Livro em pausa não gera alerta."""
    item = shelf.get_current(db)
    if item is None:
        return []
    routine = find_routine(db)
    if routine is None:
        return [Alert(type=AlertType.SEM_ROTINA, message="Configure sua rotina em PUT /routine")]

    minutes = minutes_by_day(db)
    alerts = [
        _deadline_alert(db, item, routine, minutes.get(today, 0), today),
        _pending_days_alert(item, routine, minutes, today),
    ]
    return [alert for alert in alerts if alert]


def _deadline_alert(
    db: Session, item: ShelfItem, routine: Routine, read_today: int, today: date
) -> Alert | None:
    if item.target_date is None:
        return None
    needed = get_item_progress(db, item.id).estimated_minutes_left
    if needed == 0:
        return None
    if item.target_date < today:
        return Alert(
            type=AlertType.PRAZO_VENCIDO,
            message=f"O prazo venceu em {item.target_date:%d/%m/%Y}. Defina uma nova data",
        )

    span = (item.target_date - today).days + 1
    active_days = sum(is_active_day(routine, today + timedelta(days=i)) for i in range(span))
    available = active_days * routine.daily_minutes
    if is_active_day(routine, today):
        available -= min(read_today, routine.daily_minutes)
    if needed <= available:
        return None

    message = f"Faltam cerca de {needed} min de leitura, mas a rotina só prevê {available} até o prazo"
    if active_days:
        message += f". Seriam necessários {ceil(needed / active_days)} min por dia ativo"
    return Alert(type=AlertType.PRAZO_APERTADO, message=message)


def _pending_days_alert(
    item: ShelfItem, routine: Routine, minutes: dict[date, int], today: date
) -> Alert | None:
    if minutes.get(today):
        return None
    # Não cobra dias de antes da rotina nem do período em pausa.
    first_day = max(item.active_since, routine.created_on)
    pending = 0
    day = today - ONE_DAY
    while day >= first_day and not minutes.get(day):
        pending += is_active_day(routine, day)
        day -= ONE_DAY
    if pending == 0:
        return None
    return Alert(
        type=AlertType.DIAS_PENDENTES,
        message=f"{pending} dia(s) da rotina sem leitura. Retome hoje ou pause o livro",
    )


def get_stats(db: Session) -> Stats:
    by_status = {status.value: 0 for status in ShelfStatus}
    for status, count in db.execute(
        select(ShelfItem.status, func.count()).group_by(ShelfItem.status)
    ):
        by_status[status.value] = count

    minutes, pages, days = db.execute(
        select(
            func.coalesce(func.sum(ReadingSession.minutes), 0),
            func.coalesce(func.sum(ReadingSession.end_page - ReadingSession.start_page), 0),
            func.count(func.distinct(ReadingSession.read_on)),
        )
    ).one()
    rating = db.scalar(select(func.avg(ShelfItem.rating)))
    return Stats(
        books_by_status=by_status,
        total_minutes=minutes,
        total_pages_read=pages,
        days_with_reading=days,
        average_rating=round(float(rating), 2) if rating is not None else None,
    )
