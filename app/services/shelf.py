from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Note, ReadingSession, ShelfItem
from app.models.enums import ShelfStatus as S
from app.schemas.shelf import FinishReading, ReadingPlan, ShelfCreate, ShelfUpdate
from app.services.books import get_book
from app.services.errors import ConflictError, InvalidDataError, NotFoundError

# Para onde cada status pode ir. "concluido" é final: o histórico não muda.
TRANSITIONS: dict[S, set[S]] = {
    S.LISTA_DESEJO: {S.QUERO_LER, S.LENDO},
    S.QUERO_LER: {S.LISTA_DESEJO, S.LENDO},
    S.LENDO: {S.PAUSADO, S.CONCLUIDO, S.ABANDONADO},
    S.PAUSADO: {S.LENDO, S.ABANDONADO},
    S.ABANDONADO: {S.QUERO_LER, S.LENDO},
    S.CONCLUIDO: set(),
}


def get_item(db: Session, item_id: int) -> ShelfItem:
    item = db.get(ShelfItem, item_id)
    if item is None:
        raise NotFoundError("Item da estante não encontrado")
    return item


def get_current(db: Session) -> ShelfItem | None:
    return db.scalar(select(ShelfItem).where(ShelfItem.status == S.LENDO))


def list_items(db: Session, status: S | None) -> list[ShelfItem]:
    query = select(ShelfItem).order_by(ShelfItem.priority.desc(), ShelfItem.id)
    if status:
        query = query.where(ShelfItem.status == status)
    return list(db.scalars(query))


def add_item(db: Session, data: ShelfCreate) -> ShelfItem:
    get_book(db, data.book_id)
    item = ShelfItem(**data.model_dump())
    db.add(item)
    _commit(db, "Esse livro já está na estante")
    return item


def update_item(db: Session, item_id: int, data: ShelfUpdate, today: date) -> ShelfItem:
    item = get_item(db, item_id)
    changes = data.model_dump(exclude_unset=True)
    new_status = changes.pop("status", None)

    if new_status and new_status != item.status:
        _change_status(db, item, new_status, today)
    for field, value in changes.items():
        setattr(item, field, value)
    _check_target(item)
    _commit(db, "Já existe um livro em leitura")
    return item


def start_reading(db: Session, item_id: int, plan: ReadingPlan, today: date) -> ShelfItem:
    item = get_item(db, item_id)
    if plan.started_at and plan.started_at > today:
        raise InvalidDataError("started_at não pode estar no futuro")
    if plan.started_at and item.started_at:
        raise ConflictError(f"A leitura já foi iniciada em {item.started_at:%d/%m/%Y}")

    _change_status(db, item, S.LENDO, plan.started_at or today)
    if plan.target_days:
        item.target_date = today + timedelta(days=plan.target_days)
    elif plan.target_date:
        item.target_date = plan.target_date
    _check_target(item)
    _commit(db, "Já existe um livro em leitura")
    return item


def finish_reading(
    db: Session, item_id: int, data: FinishReading, today: date
) -> tuple[ShelfItem, ShelfItem | None]:
    """Fecha o ciclo e, se pedido, inicia o próximo. A rotina não é tocada."""
    item = get_item(db, item_id)
    _change_status(db, item, S.CONCLUIDO, today)
    item.rating = data.rating
    item.review = data.review
    # Libera a vaga de "lendo" antes de o próximo livro ocupá-la.
    db.flush()

    next_item = None
    if data.start_next:
        queue = list_items(db, S.QUERO_LER)
        if queue:
            next_item = queue[0]
            _change_status(db, next_item, S.LENDO, today)
    _commit(db, "Já existe um livro em leitura")
    return item, next_item


def delete_item(db: Session, item_id: int) -> None:
    item = get_item(db, item_id)
    for model in (ReadingSession, Note):
        if db.scalar(select(model.id).where(model.shelf_item_id == item.id).limit(1)):
            raise ConflictError("O item tem sessões ou notas; use o status 'abandonado'")
    db.delete(item)
    db.commit()


def _change_status(db: Session, item: ShelfItem, new: S, day: date) -> None:
    if new not in TRANSITIONS[item.status]:
        raise ConflictError(f"Não é possível ir de '{item.status}' para '{new}'")

    if new == S.LENDO:
        current = get_current(db)
        if current:
            raise ConflictError(f"Você já está lendo '{current.book.title}'")
        item.started_at = item.started_at or day
        item.active_since = day
        item.finished_at = None
    elif new in (S.CONCLUIDO, S.ABANDONADO):
        item.finished_at = day
    elif new == S.QUERO_LER:
        item.finished_at = None
    item.status = new


def _check_target(item: ShelfItem) -> None:
    if item.target_date and item.started_at and item.target_date < item.started_at:
        raise InvalidDataError("O prazo não pode ser anterior ao início da leitura")


def _commit(db: Session, conflict_message: str) -> None:
    # Rede de segurança para duas requisições simultâneas.
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise ConflictError(conflict_message) from error
