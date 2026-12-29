from datetime import date

from fastapi import APIRouter

from app.routes.dependencies import DbSession, Today
from app.schemas.reading_session import DayProgress
from app.schemas.shelf import Alert
from app.schemas.stats import Stats
from app.services import progress

router = APIRouter(tags=["insights"])


@router.get("/progress", response_model=DayProgress)
def get_day_progress(db: DbSession, today: Today, day: date | None = None):
    """Status do dia (padrão: hoje) e sequência atual."""
    return progress.get_day_progress(db, day or today, today)


@router.get("/alerts", response_model=list[Alert])
def get_alerts(db: DbSession, today: Today):
    return progress.get_alerts(db, today)


@router.get("/stats", response_model=Stats)
def get_stats(db: DbSession):
    return progress.get_stats(db)
