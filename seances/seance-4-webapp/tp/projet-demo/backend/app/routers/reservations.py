from fastapi import APIRouter, Path, Query
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, DbSession
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.reservation import (
    ReservationCreate,
    ReservationRead,
    ReservationUpdate,
)
from app.services.reservation import ReservationService

router = APIRouter(prefix="/reservations", tags=["reservations"])


def _service(db: Session) -> ReservationService:
    return ReservationService(
        ReservationRepository(db),
        ItemRepository(db),
    )


@router.get("", response_model=list[ReservationRead])
def list_reservations(
    db: DbSession,
    current_user: CurrentUser,
    item_id: int | None = Query(default=None, ge=1),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
) -> list[ReservationRead]:
    return _service(db).list_reservations(item_id=item_id, skip=skip, limit=limit)


@router.post("", response_model=ReservationRead, status_code=201)
def create_reservation(
    payload: ReservationCreate, current_user: CurrentUser, db: DbSession
) -> ReservationRead:
    return _service(db).create_reservation(
        payload, borrower_id=current_user.id
    )


@router.get("/{reservation_id}", response_model=ReservationRead)
def get_reservation(
    db: DbSession,
    current_user: CurrentUser,
    reservation_id: int = Path(ge=1),
) -> ReservationRead:
    return _service(db).get_reservation(reservation_id)


@router.patch("/{reservation_id}", response_model=ReservationRead)
def update_reservation(
    payload: ReservationUpdate,
    current_user: CurrentUser,
    db: DbSession,
    reservation_id: int = Path(ge=1),
) -> ReservationRead:
    return _service(db).update_reservation(
        reservation_id, payload, current_user_id=current_user.id
    )
