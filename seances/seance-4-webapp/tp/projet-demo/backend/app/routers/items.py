from fastapi import APIRouter, Path, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, DbSession
from app.models.item import Item
from app.repositories.item import ItemRepository
from app.schemas.item import ItemCreate, ItemRead, ItemUpdate
from app.services.item import ItemService

router = APIRouter(prefix="/items", tags=["items"])


def _service(db: Session) -> ItemService:
    return ItemService(ItemRepository(db))


@router.get("", response_model=list[ItemRead])
def list_items(
    db: DbSession,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    q: str | None = None,
    disponible: bool | None = None,
) -> list[Item]:
    return _service(db).list_items(
        skip=skip, limit=limit, q=q, disponible=disponible
    )


@router.post("", response_model=ItemRead, status_code=201)
def create_item(
    payload: ItemCreate, current_user: CurrentUser, db: DbSession
) -> Item:
    return _service(db).create_item(payload, owner_id=current_user.id)


@router.get("/{item_id}", response_model=ItemRead)
def get_item(db: DbSession, item_id: int = Path(ge=1)) -> Item:
    return _service(db).get_item(item_id)


@router.put("/{item_id}", response_model=ItemRead)
def replace_item(
    item_id: int,
    payload: ItemCreate,
    current_user: CurrentUser,
    db: DbSession,
) -> Item:
    return _service(db).replace_item(
        item_id, payload, current_user_id=current_user.id
    )


@router.patch("/{item_id}", response_model=ItemRead)
def update_item(
    item_id: int,
    payload: ItemUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> Item:
    return _service(db).update_item(
        item_id, payload, current_user_id=current_user.id
    )


@router.delete("/{item_id}", status_code=204, response_class=Response)
def delete_item(
    current_user: CurrentUser, db: DbSession, item_id: int = Path(ge=1)
) -> None:
    _service(db).delete_item(item_id, current_user_id=current_user.id)
