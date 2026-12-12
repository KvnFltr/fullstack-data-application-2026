from app.core.exceptions import RessourceIntrouvable
from app.models.item import Item
from app.repositories.item import ItemRepository
from app.schemas.item import ItemCreate, ItemUpdate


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
    ) -> list[Item]:
        return self.repository.list(
            skip=skip, limit=limit, q=q, disponible=disponible
        )

    def get_item(self, item_id: int) -> Item:
        item = self.repository.get(item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
        return item

    def create_item(self, payload: ItemCreate) -> Item:
        return self.repository.add(Item(**payload.model_dump()))

    def replace_item(self, item_id: int, payload: ItemCreate) -> Item:
        item = self.get_item(item_id)
        for field, value in payload.model_dump().items():
            setattr(item, field, value)
        return self.repository.update(item)

    def update_item(self, item_id: int, payload: ItemUpdate) -> Item:
        item = self.get_item(item_id)
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(item, field, value)
        return self.repository.update(item)

    def delete_item(self, item_id: int) -> None:
        item = self.get_item(item_id)
        self.repository.delete(item)
