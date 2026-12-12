from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.pet import Pet
from app.schemas.pet import PetCreate, PetUpdate


class PetNotFoundError(Exception):
    pass


def create_pet(db: Session, pet_data: PetCreate, owner_id: int) -> Pet:
    pet = Pet(**pet_data.model_dump(), owner_id=owner_id)
    db.add(pet)
    db.commit()
    db.refresh(pet)
    return pet


def list_pets(db: Session, owner_id: int) -> list[Pet]:
    return list(
        db.scalars(select(Pet).where(Pet.owner_id == owner_id).order_by(Pet.name, Pet.id)).all()
    )


def get_pet(db: Session, pet_id: int, owner_id: int) -> Pet:
    pet = db.get(Pet, pet_id)
    if pet is None or pet.owner_id != owner_id:
        raise PetNotFoundError
    return pet


def update_pet(db: Session, pet_id: int, owner_id: int, pet_data: PetUpdate) -> Pet:
    pet = get_pet(db, pet_id, owner_id)
    update_data = pet_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(pet, field, value)

    db.commit()
    db.refresh(pet)
    return pet


def delete_pet(db: Session, pet_id: int, owner_id: int) -> None:
    pet = get_pet(db, pet_id, owner_id)
    db.delete(pet)
    db.commit()
