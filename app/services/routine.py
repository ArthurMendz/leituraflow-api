from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Routine
from app.models.enums import Weekday
from app.schemas.routine import RoutineWrite
from app.services.errors import NotFoundError

WEEKDAYS = list(Weekday)


def find_routine(db: Session) -> Routine | None:
    return db.scalar(select(Routine).order_by(Routine.id).limit(1))


def get_routine(db: Session) -> Routine:
    routine = find_routine(db)
    if routine is None:
        raise NotFoundError("Rotina não configurada. Use PUT /routine")
    return routine


def save_routine(db: Session, data: RoutineWrite, today: date) -> Routine:
    """Cria na primeira vez e substitui nas seguintes."""
    routine = find_routine(db)
    if routine is None:
        routine = Routine(created_on=today)
        db.add(routine)
    for field, value in data.model_dump().items():
        setattr(routine, field, value)
    db.commit()
    return routine


def is_active_day(routine: Routine, day: date) -> bool:
    return WEEKDAYS[day.weekday()] in routine.active_days
