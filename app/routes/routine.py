from fastapi import APIRouter

from app.routes.dependencies import DbSession, Today
from app.schemas.routine import RoutineRead, RoutineWrite
from app.services import routine

router = APIRouter(prefix="/routine", tags=["routine"])


@router.get("", response_model=RoutineRead)
def get_routine(db: DbSession):
    return routine.get_routine(db)


@router.put("", response_model=RoutineRead)
def save_routine(data: RoutineWrite, db: DbSession, today: Today):
    """Cria ou substitui a rotina. Ela continua valendo quando o livro muda."""
    return routine.save_routine(db, data, today)
