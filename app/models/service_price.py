from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Enum, ForeignKey, Numeric, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, enum_values
from app.models.pet import PetSize, PetSpecies

if TYPE_CHECKING:
    from app.models.service import Service


class ServicePrice(Base):
    __tablename__ = "service_prices"
    __table_args__ = (
        UniqueConstraint(
            "service_id",
            "species",
            "size",
            name="uq_service_prices_service_species_size",
        ),
        CheckConstraint("price >= 0", name="ck_service_prices_price_non_negative"),
        CheckConstraint(
            "duration_minutes > 0", name="ck_service_prices_duration_positive"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id", ondelete="RESTRICT")
    )
    species: Mapped[PetSpecies] = mapped_column(
        Enum(PetSpecies, values_callable=enum_values)
    )
    size: Mapped[PetSize] = mapped_column(Enum(PetSize, values_callable=enum_values))
    price: Mapped[Decimal] = mapped_column(Numeric(8, 2))
    duration_minutes: Mapped[int]
    service: Mapped["Service"] = relationship(back_populates="prices")
