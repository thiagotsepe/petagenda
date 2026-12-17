from fastapi import APIRouter, HTTPException, status

from app.core.database import DbSession
from app.dependencies import (
    MANAGER_ONLY,
    UNAUTHORIZED,
    CurrentUser,
    ManagerUser,
    Responses,
)
from app.schemas.service import (
    ServiceCreate,
    ServicePricesReplace,
    ServiceRead,
    ServiceUpdate,
)
from app.services import service as service_crud

router = APIRouter(prefix="/services", tags=["services"], responses=UNAUTHORIZED)

SERVICE_NOT_FOUND: Responses = {404: {"description": "Service not found"}}
NAME_ALREADY_EXISTS: Responses = {409: {"description": "Service name already exists"}}


@router.get("", response_model=list[ServiceRead])
def list_services(current_user: CurrentUser, db: DbSession):
    return service_crud.list_services(db)


@router.get("/inactive", response_model=list[ServiceRead], responses=MANAGER_ONLY)
def list_services_inactive(manager: ManagerUser, db: DbSession):
    return service_crud.list_services(db, is_active=False)


@router.get("/{service_id}", response_model=ServiceRead, responses=SERVICE_NOT_FOUND)
def read_service(current_user: CurrentUser, db: DbSession, service_id: int):
    try:
        return service_crud.get_service(db, service_id)
    except service_crud.ServiceNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Service not found"
        ) from None


@router.post(
    "",
    response_model=ServiceRead,
    status_code=status.HTTP_201_CREATED,
    responses={**MANAGER_ONLY, **NAME_ALREADY_EXISTS},
)
def create_service(manager: ManagerUser, db: DbSession, service_data: ServiceCreate):
    try:
        return service_crud.create_service(db, service_data)
    except service_crud.ServiceNameAlreadyExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Service name already exists"
        ) from None


@router.patch(
    "/{service_id}",
    response_model=ServiceRead,
    responses={**MANAGER_ONLY, **SERVICE_NOT_FOUND, **NAME_ALREADY_EXISTS},
)
def update_service(
    manager: ManagerUser, db: DbSession, service_data: ServiceUpdate, service_id: int
):
    try:
        return service_crud.update_service(db, service_id, service_data)
    except service_crud.ServiceNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Service not found"
        ) from None
    except service_crud.ServiceNameAlreadyExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Service name already exists"
        ) from None


@router.put(
    "/{service_id}/prices",
    response_model=ServiceRead,
    responses={**MANAGER_ONLY, **SERVICE_NOT_FOUND},
)
def replace_service_prices(
    manager: ManagerUser,
    db: DbSession,
    service_id: int,
    prices_data: ServicePricesReplace,
):
    try:
        return service_crud.replace_service_prices(db, service_id, prices_data.prices)
    except service_crud.ServiceNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Service not found"
        ) from None


@router.delete(
    "/{service_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**MANAGER_ONLY, **SERVICE_NOT_FOUND},
)
def delete_service(manager: ManagerUser, db: DbSession, service_id: int):
    try:
        service_crud.deactivate_service(db, service_id)
    except service_crud.ServiceNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Service not found"
        ) from None
