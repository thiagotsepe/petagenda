import enum

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings

engine = create_engine(settings.database_url, echo=True)
SessionLocal = sessionmaker(engine)


class Base(DeclarativeBase):
    pass


def enum_values(enum_class: type[enum.Enum]) -> list[str]:
    """Store the enum value ("scheduled") in the database, not the name ("SCHEDULED")."""
    return [member.value for member in enum_class]

