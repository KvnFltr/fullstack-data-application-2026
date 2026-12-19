from sqlalchemy import Float, cast, func, select
from sqlalchemy.orm import Session, selectinload

from app.models.avis import Avis
from app.models.item import Item
from app.models.reservation import Reservation


class ItemRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, item_id: int) -> Item | None:
        return self.db.get(Item, item_id)

    def get_with_reputation(
        self, item_id: int
    ) -> tuple[Item, float | None, int] | None:
        stmt = (
            select(
                Item,
                cast(func.avg(Avis.note), Float),
                func.count(Avis.id),
            )
            .outerjoin(Reservation, Reservation.item_id == Item.id)
            .outerjoin(Avis, Avis.reservation_id == Reservation.id)
            .where(Item.id == item_id)
            .group_by(Item.id)
            .options(selectinload(Item.owner))
        )
        row = self.db.execute(stmt).one_or_none()
        if row is None:
            return None
        item, average_rating, review_count = row
        return item, average_rating, review_count

    def list(
        self,
        *,
        skip: int = 0,
        limit: int = 20,
        q: str | None = None,
        disponible: bool | None = None,
    ) -> list[tuple[Item, float | None, int]]:
        stmt = (
            select(
                Item,
                cast(func.avg(Avis.note), Float),
                func.count(Avis.id),
            )
            .outerjoin(Reservation, Reservation.item_id == Item.id)
            .outerjoin(Avis, Avis.reservation_id == Reservation.id)
        )
        if q:
            stmt = stmt.where(Item.titre.ilike(f"%{q}%"))
        if disponible is not None:
            stmt = stmt.where(Item.disponible == disponible)
        stmt = (
            stmt.options(selectinload(Item.owner))
            .order_by(Item.created_at.desc(), Item.id.desc())
            .group_by(Item.id)
            .offset(skip)
            .limit(limit)
        )
        return [
            (item, average_rating, review_count)
            for item, average_rating, review_count in self.db.execute(stmt)
        ]

    def add(self, item: Item) -> Item:
        self.db.add(item)
        self.db.flush()
        self.db.refresh(item)
        return item

    def update(self, item: Item) -> Item:
        self.db.flush()
        self.db.refresh(item)
        return item

    def delete(self, item: Item) -> None:
        self.db.delete(item)
        self.db.flush()
