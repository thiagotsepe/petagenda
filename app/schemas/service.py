from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


def normalize_name(value: object) -> object:
    if isinstance(value, str):
        return value.title()
    return value


class ServiceCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=3, max_length=100)
    price: Decimal = Field(max_digits=8, decimal_places=2, ge=0)
    duration_minutes: int = Field(ge=5, le=480)

    @field_validator("name", mode="before")
    @classmethod
    def _normalize_name(cls, value: object) -> object:
        return normalize_name(value)


class ServiceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price: Decimal
    duration_minutes: int
    is_active: bool


class ServiceUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str | None = Field(min_length=3, max_length=100, default=None)
    price: Decimal | None = Field(max_digits=8, decimal_places=2, ge=0, default=None)
    duration_minutes: int | None = Field(ge=5, le=480, default=None)
    is_active: bool | None = None

    @field_validator("name", "price", "duration_minutes", "is_active", mode="before")
    @classmethod
    def reject_null(cls, value: object):
        if value is None:
            raise ValueError("cannot be null")
        return value

    @field_validator("name", mode="before")
    @classmethod
    def _normalize_name(cls, value: object) -> object:
        return normalize_name(value)
