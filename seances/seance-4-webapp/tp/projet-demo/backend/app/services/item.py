from app.core.exceptions import AccesRefuse, RessourceIntrouvable
from app.models.item import Item
from app.repositories.item import ItemRepository
from app.schemas.item import ItemCreate, ItemRead, ItemUpdate


class ItemService:
    def __init__(self, repository: ItemRepository) -> None:
        self.repository = repository

    def list_items(
        self,
        *,
        skip: int = 0,
        limit: int = 20,
        q: str | None = None,
        disponible: bool | None = None,
    ) -> list[ItemRead]:
        rows = self.repository.list(
            skip=skip, limit=limit, q=q, disponible=disponible
        )
        return [
            self._item_read(item, average_rating, review_count)
            for item, average_rating, review_count in rows
        ]

    def get_item(self, item_id: int) -> Item:
        item = self.repository.get(item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
        return item

    def get_item_read(self, item_id: int) -> ItemRead:
        row = self.repository.get_with_reputation(item_id)
        if row is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
        return self._item_read(*row)

    def create_item(self, payload: ItemCreate, *, owner_id: int) -> ItemRead:
        item = self.repository.add(
            Item(**payload.model_dump(), owner_id=owner_id)
        )
        return self.get_item_read(item.id)

    def replace_item(
        self, item_id: int, payload: ItemCreate, *, current_user_id: int
    ) -> ItemRead:
        item = self._get_owned_item(item_id, current_user_id)
        for field, value in payload.model_dump().items():
            setattr(item, field, value)
        self.repository.update(item)
        return self.get_item_read(item_id)

    def update_item(
        self, item_id: int, payload: ItemUpdate, *, current_user_id: int
    ) -> ItemRead:
        item = self._get_owned_item(item_id, current_user_id)
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(item, field, value)
        self.repository.update(item)
        return self.get_item_read(item_id)

    def delete_item(self, item_id: int, *, current_user_id: int) -> None:
        item = self._get_owned_item(item_id, current_user_id)
        self.repository.delete(item)

    def _get_owned_item(self, item_id: int, current_user_id: int) -> Item:
        item = self.get_item(item_id)
        if item.owner_id != current_user_id:
            raise AccesRefuse("Vous n'êtes pas le propriétaire de ce matériel")
        return item

    @staticmethod
    def _item_read(
        item: Item, average_rating: float | None, review_count: int
    ) -> ItemRead:
        return ItemRead.model_validate(
            {
                "id": item.id,
                "owner_id": item.owner_id,
                "titre": item.titre,
                "description": item.description,
                "tarif_jour": item.tarif_jour,
                "disponible": item.disponible,
                "owner": item.owner,
                "average_rating": average_rating,
                "review_count": review_count,
            }
        )
