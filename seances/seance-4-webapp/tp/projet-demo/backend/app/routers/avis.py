from fastapi import APIRouter, Path
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, DbSession
from app.repositories.avis import AvisRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.avis import AvisCreate, AvisRead
from app.services.avis import AvisService

router = APIRouter(prefix="/reservations", tags=["avis"])


def _service(db: Session) -> AvisService:
    return AvisService(
        AvisRepository(db),
        ReservationRepository(db),
    )


@router.post("/{reservation_id}/avis", response_model=AvisRead, status_code=201)
def create_avis(
    payload: AvisCreate,
    current_user: CurrentUser,
    db: DbSession,
    reservation_id: int = Path(ge=1),
) -> AvisRead:
    return _service(db).create_avis(
        reservation_id,
        payload,
        current_user_id=current_user.id,
    )
