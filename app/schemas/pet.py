from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.pet import PetSize, PetSpecies


class PetCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    species: PetSpecies
    breed: str = Field(min_length=2, max_length=100)
    size: PetSize
    observation: str | None = Field(max_length=400, default=None)


class PetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    species: PetSpecies
    breed: str
    size: PetSize
    observation: str | None
    owner_id: int


class PetUpdate(BaseModel):
    name: str | None = Field(min_length=2, max_length=100, default=None)
    species: PetSpecies | None = None
    breed: str | None = Field(min_length=2, max_length=100, default=None)
    size: PetSize | None = None
    observation: str | None = Field(max_length=400, default=None)

    @field_validator("name", "species", "size", "breed", mode="before")
    @classmethod
    def reject_null(cls, value: object):
        if value is None:
            raise ValueError("cannot be null")
        return value
