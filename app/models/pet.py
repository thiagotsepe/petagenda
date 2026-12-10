import enum

from sqlalchemy import Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, enum_values


class PetSize(enum.StrEnum):
    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"


class PetSpecies(enum.StrEnum):
    DOG = "dog"
    CAT = "cat"


class Pet(Base):
    __tablename__ = "pets"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    species: Mapped[PetSpecies] = mapped_column(
        Enum(PetSpecies, values_callable=enum_values)
    )
    breed: Mapped[str] = mapped_column(String(100))
    size: Mapped[PetSize] = mapped_column(Enum(PetSize, values_callable=enum_values))
    observation: Mapped[str | None] = mapped_column(Text)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
