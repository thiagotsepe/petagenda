from fastapi import APIRouter, HTTPException, status

from app.core.database import DbSession
from app.dependencies import UNAUTHORIZED, CurrentUser, Responses
from app.schemas.pet import PetCreate, PetRead, PetUpdate
from app.schemas.service import AvailableServiceRead
from app.services import pet as pet_service
from app.services import service as service_crud

router = APIRouter(prefix="/pets", tags=["pets"], responses=UNAUTHORIZED)

PET_NOT_FOUND: Responses = {404: {"description": "Pet not found"}}


@router.post("", response_model=PetRead, status_code=status.HTTP_201_CREATED)
def create_pet(current_user: CurrentUser, db: DbSession, pet_data: PetCreate):
    return pet_service.create_pet(db, pet_data, current_user.id)


@router.get("/{pet_id}", response_model=PetRead, responses=PET_NOT_FOUND)
def read_pet(current_user: CurrentUser, db: DbSession, pet_id: int):
    try:
        return pet_service.get_pet(db, pet_id, current_user.id)
    except pet_service.PetNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Pet not found"
        ) from None


@router.get("", response_model=list[PetRead])
def list_pets(current_user: CurrentUser, db: DbSession):
    return pet_service.list_pets(db, current_user.id)


@router.patch("/{pet_id}", response_model=PetRead, responses=PET_NOT_FOUND)
def update_pet(
    current_user: CurrentUser, db: DbSession, pet_id: int, pet_data: PetUpdate
):
    try:
        return pet_service.update_pet(db, pet_id, current_user.id, pet_data)
    except pet_service.PetNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Pet not found"
        ) from None


@router.delete(
    "/{pet_id}", status_code=status.HTTP_204_NO_CONTENT, responses=PET_NOT_FOUND
)
def delete_pet(current_user: CurrentUser, db: DbSession, pet_id: int):
    try:
        pet_service.delete_pet(db, pet_id, current_user.id)
    except pet_service.PetNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Pet not found"
        ) from None


@router.get(
    "/{pet_id}/services",
    response_model=list[AvailableServiceRead],
    responses=PET_NOT_FOUND,
)
def list_pet_services(current_user: CurrentUser, db: DbSession, pet_id: int):
    try:
        pet = pet_service.get_pet(db, pet_id, current_user.id)
    except pet_service.PetNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Pet not found"
        ) from None
    return service_crud.list_services_for_pet(db, pet)
