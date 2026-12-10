from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.models.user import User, UserRole
from app.schemas.user import UserCreate


class EmailAlreadyRegisteredError(Exception):
    pass


def create_user(db: Session, user_data: UserCreate) -> User:
    existing = db.scalar(select(User).where(User.email == user_data.email))
    if existing is not None:
        raise EmailAlreadyRegisteredError

    user = User(
        name=user_data.name,
        email=user_data.email,
        phone_number=user_data.phone_number,
        password_hash=get_password_hash(user_data.password),
        role=UserRole.CUSTOMER,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
