"""Create the first manager from the FIRST_MANAGER_* variables in .env.

Run from the project root: python -m app.scripts.create_manager
"""

import sys

from pydantic import ValidationError

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.user import UserRole
from app.schemas.user import UserCreate
from app.services.user import EmailAlreadyRegisteredError, create_user


def main() -> None:
    if not (
        settings.first_manager_name
        and settings.first_manager_email
        and settings.first_manager_password
    ):
        sys.exit(
            "Set FIRST_MANAGER_NAME, FIRST_MANAGER_EMAIL and FIRST_MANAGER_PASSWORD in .env"
        )

    try:
        user_data = UserCreate(
            name=settings.first_manager_name,
            email=settings.first_manager_email,
            password=settings.first_manager_password,
        )
    except ValidationError as error:
        sys.exit(f"Invalid manager data:\n{error}")

    with SessionLocal() as db:
        try:
            manager = create_user(db, user_data, role=UserRole.MANAGER)
        except EmailAlreadyRegisteredError:
            print(f"User {user_data.email} already exists. Nothing to do.")
            return

        print(f"Manager {manager.email} created with id {manager.id}.")


if __name__ == "__main__":
    main()
