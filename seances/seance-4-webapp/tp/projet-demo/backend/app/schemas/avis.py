from pydantic import BaseModel, ConfigDict, Field


class AvisCreate(BaseModel):
    note: int = Field(strict=True, ge=1, le=5)
    commentaire: str | None = None


class AvisRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    reservation_id: int
    note: int
    commentaire: str | None
