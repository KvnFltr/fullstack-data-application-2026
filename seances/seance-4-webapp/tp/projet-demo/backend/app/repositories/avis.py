from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.avis import Avis


class AvisRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_reservation_id(self, reservation_id: int) -> Avis | None:
        stmt = select(Avis).where(Avis.reservation_id == reservation_id)
        return self.db.scalar(stmt)

    def add(self, avis: Avis) -> Avis:
        self.db.add(avis)
        self.db.flush()
        self.db.refresh(avis)
        return avis
