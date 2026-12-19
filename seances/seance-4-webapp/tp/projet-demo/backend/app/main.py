from fastapi import FastAPI
from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.core.exceptions import (
    AccesRefuse,
    ConflitMetier,
    DomainError,
    EmailDejaUtilise,
    RessourceIntrouvable,
)
from app.routers import avis, auth, items, reservations

app = FastAPI(title="GearShare API", version="0.1.0")
app.include_router(auth.router)
app.include_router(items.router)
app.include_router(reservations.router)
app.include_router(avis.router)

STATUS_PAR_EXCEPTION: dict[type[DomainError], int] = {
    RessourceIntrouvable: 404,
    ConflitMetier: 409,
    EmailDejaUtilise: 409,
    AccesRefuse: 403,
}


@app.get("/health", tags=["monitoring"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.exception_handler(DomainError)
def handle_domain_error(request: Request, exc: DomainError) -> JSONResponse:
    return JSONResponse(
        status_code=STATUS_PAR_EXCEPTION[type(exc)],
        content={"detail": exc.message},
    )


@app.exception_handler(IntegrityError)
def handle_integrity_error(request: Request, exc: IntegrityError) -> JSONResponse:
    return JSONResponse(
        status_code=409,
        content={"detail": "La référence ou la contrainte de données est invalide."},
    )
