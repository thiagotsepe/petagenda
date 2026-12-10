import enum

from sqlalchemy import Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, enum_values


class UserRole(enum.StrEnum):
    MANAGER = "manager"
    EMPLOYEE = "employee"
    CUSTOMER = "customer"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    phone_number: Mapped[str | None] = mapped_column(String(15))
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, values_callable=enum_values)
    )
    address_id: Mapped[int | None] = mapped_column(ForeignKey("addresses.id"))
