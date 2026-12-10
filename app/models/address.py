from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Address(Base):
    __tablename__ = "addresses"

    id: Mapped[int] = mapped_column(primary_key=True)
    street_name: Mapped[str] = mapped_column(String(200))
    number: Mapped[str] = mapped_column(String(20))
    postal_code: Mapped[str | None] = mapped_column(String(8))