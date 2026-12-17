from fastapi import APIRouter, HTTPException, status

from app.core.database import DbSession
from app.dependencies import MANAGER_ONLY, UNAUTHORIZED, CurrentUser, ManagerUser
from app.models.user import UserRole
from app.schemas.user import EmployeeRead, UserCreate, UserRead
from app.services import user as user_crud

router = APIRouter(prefix="/users", tags=["users"], responses=UNAUTHORIZED)


@router.get("/me", response_model=UserRead)
def read_me(current_user: CurrentUser):
    return current_user


@router.get("/employees", response_model=list[EmployeeRead])
def list_employees(current_user: CurrentUser, db: DbSession):
    return user_crud.list_employees(db)


@router.post(
    "/employees",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    responses={**MANAGER_ONLY, 409: {"description": "Email already registered"}},
)
def create_employee(manager: ManagerUser, db: DbSession, user_data: UserCreate):
    try:
        return user_crud.create_user(db, user_data, UserRole.EMPLOYEE)
    except user_crud.EmailAlreadyRegisteredError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email already registered"
        ) from None
