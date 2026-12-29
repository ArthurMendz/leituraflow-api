from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.routes import books, health, insights, notes, routine, sessions, shelf
from app.services.errors import DomainError

app = FastAPI(
    title="LeituraFlow API",
    description="Organiza livros e hábitos contínuos de leitura.",
    version="1.0.0",
)

for module in (health, books, shelf, routine, sessions, insights, notes):
    app.include_router(module.router)


@app.exception_handler(DomainError)
async def handle_domain_error(_request: Request, error: DomainError) -> JSONResponse:
    return JSONResponse(status_code=error.status_code, content={"detail": error.message})
