from datetime import date

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    ForeignKey,
    Identity,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Reservation(Base):
    __tablename__ = "reservations"
    __table_args__ = (
        CheckConstraint(
            "date_fin > date_debut", name="reservations_dates_check"
        ),
        CheckConstraint(
            "statut IN ('active', 'annulee', 'terminee')",
            name="reservations_statut_check",
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger, Identity(always=True), primary_key=True
    )
    item_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("items.id", ondelete="CASCADE", name="reservations_item_id_fkey"),
        nullable=False,
        index=True,
    )
    borrower_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", name="reservations_borrower_id_fkey"),
        nullable=False,
        index=True,
    )
    date_debut: Mapped[date] = mapped_column(Date, nullable=False)
    date_fin: Mapped[date] = mapped_column(Date, nullable=False)
    statut: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="active",
        server_default=text("'active'"),
    )

    item: Mapped["Item"] = relationship(back_populates="reservations")
    borrower: Mapped["User"] = relationship(back_populates="reservations")
    avis: Mapped["Avis | None"] = relationship(
        back_populates="reservation",
        cascade="all, delete-orphan",
        uselist=False,
    )

    @property
    def avis_depose(self) -> bool:
        return self.avis is not None
