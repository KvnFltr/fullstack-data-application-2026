from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Identity,
    Integer,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Avis(Base):
    __tablename__ = "avis"
    __table_args__ = (
        CheckConstraint("note BETWEEN 1 AND 5", name="avis_note_check"),
        UniqueConstraint("reservation_id", name="avis_reservation_key"),
    )

    id: Mapped[int] = mapped_column(
        BigInteger, Identity(always=True), primary_key=True
    )
    reservation_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey(
            "reservations.id",
            ondelete="CASCADE",
            name="avis_reservation_id_fkey",
        ),
        nullable=False,
    )
    note: Mapped[int] = mapped_column(Integer, nullable=False)
    commentaire: Mapped[str | None] = mapped_column(Text)

    reservation: Mapped["Reservation"] = relationship(back_populates="avis")
