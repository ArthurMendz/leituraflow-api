"""Erros de negócio. Os services não conhecem HTTP: o main.py faz a tradução."""


class DomainError(Exception):
    status_code = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFoundError(DomainError):
    status_code = 404


class ConflictError(DomainError):
    status_code = 409


class InvalidDataError(DomainError):
    status_code = 422


class ExternalServiceError(DomainError):
    status_code = 503
