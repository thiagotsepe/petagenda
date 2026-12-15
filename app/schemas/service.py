from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.pet import PetSize, PetSpecies


def normalize_name(value: object) -> object:
    if isinstance(value, str):
        return value.title()
    return value


class ServicePriceCreate(BaseModel):
    species: PetSpecies
    size: PetSize
    price: Decimal = Field(max_digits=8, decimal_places=2, ge=0)
    duration_minutes: int = Field(ge=5, le=480)


class ServicePriceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    species: PetSpecies
    size: PetSize
    price: Decimal
    duration_minutes: int


class ServicePricesReplace(BaseModel):
    prices: list[ServicePriceCreate] = Field(min_length=1)

    @field_validator("prices", mode="after")
    @classmethod
    def reject_duplicate_prices(
        cls, value: list[ServicePriceCreate]
    ) -> list[ServicePriceCreate]:
        pairs = [(item.species, item.size) for item in value]
        if len(pairs) != len(set(pairs)):
            raise ValueError("Duplicate price for the same species and size")
        return value


class ServiceCreate(ServicePricesReplace):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=3, max_length=100)

    @field_validator("name", mode="before")
    @classmethod
    def _normalize_name(cls, value: object) -> object:
        return normalize_name(value)


class ServiceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    is_active: bool
    prices: list[ServicePriceRead]


class ServiceUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str | None = Field(min_length=3, max_length=100, default=None)
    is_active: bool | None = None

    @field_validator("name", "is_active", mode="before")
    @classmethod
    def reject_null(cls, value: object):
        if value is None:
            raise ValueError("cannot be null")
        return value

    @field_validator("name", mode="before")
    @classmethod
    def _normalize_name(cls, value: object) -> object:
        return normalize_name(value)


class AvailableServiceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price: Decimal
    duration_minutes: int
