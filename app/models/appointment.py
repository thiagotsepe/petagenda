import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, enum_values

if TYPE_CHECKING:
    from app.models.appointment_service import AppointmentService


class AppointmentStatus(enum.StrEnum):
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    READY = "ready"
    DELIVERED = "delivered"


class Appointment(Base):
    __tablename__ = "appointments"
    __table_args__ = (
        CheckConstraint("start_at < end_at", name="ck_appointments_start_before_end"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    pet_id: Mapped[int] = mapped_column(ForeignKey("pets.id"))
    is_taxi: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    observation: Mapped[str | None] = mapped_column(Text)
    status: Mapped[AppointmentStatus] = mapped_column(
        Enum(AppointmentStatus, values_callable=enum_values),
        default=AppointmentStatus.SCHEDULED,
    )
    employee_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    services: Mapped[list["AppointmentService"]] = relationship(
        back_populates="appointment", cascade="all, delete-orphan"
    )
