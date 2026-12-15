from datetime import UTC, datetime, timedelta

from psycopg import errors
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.appointment import Appointment, AppointmentStatus
from app.models.appointment_service import AppointmentService
from app.models.service import Service
from app.models.service_price import ServicePrice
from app.models.user import User, UserRole
from app.schemas.appointment import AppointmentCreate
from app.services import pet as pet_service


class EmployeeNotFoundError(Exception):
    pass


class InvalidAppointmentTimeError(Exception):
    pass


class ServiceNotAvailableError(Exception):
    pass


class TimeSlotUnavailableError(Exception):
    pass


def create_appointment(
    db: Session, data: AppointmentCreate, customer_id: int
) -> Appointment:
    pet = pet_service.get_pet(db, data.pet_id, customer_id)
    employee = db.get(User, data.employee_id)
    if employee is None or employee.role != UserRole.EMPLOYEE:
        raise EmployeeNotFoundError
    if data.start_at <= datetime.now(UTC):
        raise InvalidAppointmentTimeError
    prices = list(
        db.scalars(
            select(ServicePrice)
            .join(ServicePrice.service)
            .where(
                ServicePrice.species == pet.species,
                ServicePrice.size == pet.size,
                Service.is_active,
                ServicePrice.service_id.in_(data.service_ids),
            )
        )
    )
    if len(prices) != len(data.service_ids):
        raise ServiceNotAvailableError
    total_duration = sum(p.duration_minutes for p in prices)
    end_at = data.start_at + timedelta(minutes=total_duration)
    conflict = db.scalar(
        select(Appointment.id)
        .where(
            Appointment.employee_id == employee.id,
            Appointment.start_at < end_at,
            Appointment.end_at > data.start_at,
        )
        .limit(1)
    )
    if conflict is not None:
        raise TimeSlotUnavailableError
    appointment = Appointment(
        pet_id=data.pet_id,
        employee_id=employee.id,
        start_at=data.start_at,
        end_at=end_at,
        status=AppointmentStatus.SCHEDULED,
        observation=data.observation,
        services=[
            AppointmentService(
                service_id=service_price.service_id, price_charged=service_price.price
            )
            for service_price in prices
        ],
    )
    db.add(appointment)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if (
            isinstance(error.orig, errors.ExclusionViolation)
            and error.orig.diag.constraint_name == "ex_appointments_employee_overlap"
        ):
            raise TimeSlotUnavailableError from None
        raise
    db.refresh(appointment)
    return appointment
