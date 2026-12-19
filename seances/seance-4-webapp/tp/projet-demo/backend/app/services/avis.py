from app.core.exceptions import AccesRefuse, ConflitMetier, RessourceIntrouvable
from app.models.avis import Avis
from app.repositories.avis import AvisRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.avis import AvisCreate


class AvisService:
    def __init__(
        self,
        repository: AvisRepository,
        reservation_repository: ReservationRepository,
    ) -> None:
        self.repository = repository
        self.reservation_repository = reservation_repository

    def create_avis(
        self,
        reservation_id: int,
        payload: AvisCreate,
        *,
        current_user_id: int,
    ) -> Avis:
        reservation = self.reservation_repository.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(
                f"Reservation {reservation_id} introuvable"
            )
        if reservation.borrower_id != current_user_id:
            raise AccesRefuse("Seul l'emprunteur peut déposer un avis")
        if reservation.statut != "terminee":
            raise ConflitMetier("Seule une réservation terminée peut être évaluée")
        if self.repository.get_by_reservation_id(reservation_id) is not None:
            raise ConflitMetier("Un avis existe déjà pour cette réservation")

        avis = Avis(
            reservation_id=reservation_id,
            **payload.model_dump(),
        )
        return self.repository.add(avis)
