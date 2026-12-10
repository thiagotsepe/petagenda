from fastapi import APIRouter, HTTPException, status

from app.core.database import DbSession
from app.schemas.user import UserCreate, UserRead
from app.services.user import EmailAlreadyRegisteredError, create_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(user_data: UserCreate, db: DbSession):
    try:
        return create_user(db, user_data)
    except EmailAlreadyRegisteredError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email already registered"
        ) from None
