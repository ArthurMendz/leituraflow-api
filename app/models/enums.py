from enum import StrEnum


class ShelfStatus(StrEnum):
    LISTA_DESEJO = "lista_desejo"
    QUERO_LER = "quero_ler"
    LENDO = "lendo"
    PAUSADO = "pausado"
    CONCLUIDO = "concluido"
    ABANDONADO = "abandonado"


class Period(StrEnum):
    MANHA = "manha"
    TARDE = "tarde"
    NOITE = "noite"


class Weekday(StrEnum):
    """Na mesma ordem de date.weekday(): segunda = 0."""

    SEG = "seg"
    TER = "ter"
    QUA = "qua"
    QUI = "qui"
    SEX = "sex"
    SAB = "sab"
    DOM = "dom"


class NoteKind(StrEnum):
    NOTA = "nota"
    CITACAO = "citacao"


class DayStatus(StrEnum):
    CUMPRIDA = "cumprida"
    PARCIAL = "parcial"
    PENDENTE = "pendente"
    FOLGA = "folga"


class AlertType(StrEnum):
    SEM_ROTINA = "sem_rotina"
    PRAZO_VENCIDO = "prazo_vencido"
    PRAZO_APERTADO = "prazo_apertado"
    DIAS_PENDENTES = "dias_pendentes"
