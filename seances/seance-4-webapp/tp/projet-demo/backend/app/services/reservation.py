from sqlalchemy.orm import Session

from app.core.exceptions import AccesRefuse, ConflitMetier, RessourceIntrouvable
from app.models.reservation import Reservation
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.reservation import ReservationCreate, ReservationUpdate


class ReservationService:
    def __init__(
        self,
        repository: ReservationRepository,
        item_repository: ItemRepository,
    ) -> None:
        self.repository = repository
        self.item_repository = item_repository

    def list_reservations(
        self, *, item_id: int | None = None, skip: int = 0, limit: int = 20
    ) -> list[Reservation]:
        return self.repository.list(item_id=item_id, skip=skip, limit=limit)

    def get_reservation(self, reservation_id: int) -> Reservation:
        reservation = self.repository.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(
                f"Reservation {reservation_id} introuvable"
            )
        return reservation

    def create_reservation(
        self, payload: ReservationCreate, *, borrower_id: int
    ) -> Reservation:
        item = self.item_repository.get(payload.item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {payload.item_id} introuvable")
        if not item.disponible:
            raise ConflitMetier("Cet item n'est pas disponible")
        if item.owner_id == borrower_id:
            raise ConflitMetier("Le propriétaire ne peut pas réserver son matériel")
        if self.repository.has_active_overlap(
            item_id=payload.item_id,
            date_debut=payload.date_debut,
            date_fin=payload.date_fin,
        ):
            raise ConflitMetier("Une réservation active existe déjà sur ce créneau")
        return self.repository.add(
            Reservation(**payload.model_dump(), borrower_id=borrower_id)
        )

    def update_reservation(
        self,
        reservation_id: int,
        payload: ReservationUpdate,
        *,
        current_user_id: int,
    ) -> Reservation:
        reservation = self.get_reservation(reservation_id)
        item = self.item_repository.get(reservation.item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {reservation.item_id} introuvable")
        if payload.statut == "annulee":
            if (
                reservation.borrower_id != current_user_id
                and item.owner_id != current_user_id
            ):
                raise AccesRefuse("Vous ne pouvez pas annuler cette réservation")
            message = "Seule une réservation active peut être annulée"
        else:
            if item.owner_id != current_user_id:
                raise AccesRefuse("Seul le propriétaire peut clôturer ce prêt")
            message = "Seule une réservation active peut être clôturée"
        if reservation.statut != "active":
            raise ConflitMetier(message)
        reservation.statut = payload.statut
        return self.repository.update(reservation)
