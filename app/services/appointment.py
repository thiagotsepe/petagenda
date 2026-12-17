from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from psycopg import errors
from sqlalchemy import Select, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.models.appointment import Appointment, AppointmentStatus
from app.models.appointment_service import AppointmentService
from app.models.pet import Pet
from app.models.service import Service
from app.models.service_price import ServicePrice
from app.models.user import User, UserRole
from app.schemas.appointment import AppointmentCreate
from app.services import pet as pet_service

NEXT_STATUS = {
    AppointmentStatus.SCHEDULED: AppointmentStatus.IN_PROGRESS,
    AppointmentStatus.IN_PROGRESS: AppointmentStatus.READY,
    AppointmentStatus.READY: AppointmentStatus.DELIVERED,
}


SLOT_STEP = timedelta(minutes=30)


class EmployeeNotFoundError(Exception):
    pass


class InvalidAppointmentTimeError(Exception):
    pass


class ServiceNotAvailableError(Exception):
    pass


class TimeSlotUnavailableError(Exception):
    pass


class AppointmentNotFoundError(Exception):
    pass


class OutsideBusinessHoursError(Exception):
    pass


class AppointmentNotCancelableError(Exception):
    pass


class InvalidStatusTransitionError(Exception):
    pass


class AppointmentNotEditableError(Exception):
    pass


class ServiceAlreadyAddedError(Exception):
    pass


def _customer_appointments(customer_id: int) -> Select[Appointment]:
    return (
        select(Appointment)
        .join(Pet, Pet.id == Appointment.pet_id)
        .where(Pet.owner_id == customer_id)
    )


def _is_within_business_hours(start_at: datetime, end_at: datetime) -> bool:
    business_tz = ZoneInfo(settings.business_timezone)
    local_start = start_at.astimezone(business_tz)
    local_end = end_at.astimezone(business_tz)
    if local_start.weekday() in settings.closed_weekdays:
        return False
    if local_start.date() != local_end.date():
        return False
    if local_start.time() < settings.opening_time:
        return False
    return local_end.time() <= settings.closing_time


def _has_conflict(
    db: Session,
    employee_id: int,
    start_at: datetime,
    end_at: datetime,
    exclude_id: int | None = None,
) -> bool:
    query = (
        select(Appointment.id)
        .where(
            Appointment.employee_id == employee_id,
            Appointment.start_at < end_at,
            Appointment.end_at > start_at,
        )
        .limit(1)
    )
    if exclude_id is not None:
        query = query.where(Appointment.id != exclude_id)
    return db.scalar(query) is not None


def _commit_or_raise_conflict(db: Session) -> None:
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


def _get_staff_appointment(db: Session, appointment_id: int, user: User) -> Appointment:
    appointment = db.get(Appointment, appointment_id)
    if appointment is None:
        raise AppointmentNotFoundError
    if appointment.employee_id != user.id and user.role != UserRole.MANAGER:
        raise AppointmentNotFoundError
    return appointment


def _get_service_prices(
    db: Session, pet: Pet, service_ids: list[int]
) -> list[ServicePrice]:
    prices = list(
        db.scalars(
            select(ServicePrice)
            .join(ServicePrice.service)
            .where(
                ServicePrice.species == pet.species,
                ServicePrice.size == pet.size,
                Service.is_active,
                ServicePrice.service_id.in_(service_ids),
            )
        )
    )
    if len(prices) != len(service_ids):
        raise ServiceNotAvailableError
    return prices


def _get_employee(db: Session, employee_id: int) -> User:
    employee = db.get(User, employee_id)
    if employee is None or employee.role != UserRole.EMPLOYEE:
        raise EmployeeNotFoundError
    return employee


def create_appointment(
    db: Session, data: AppointmentCreate, customer_id: int
) -> Appointment:
    pet = pet_service.get_pet(db, data.pet_id, customer_id)
    employee = _get_employee(db, data.employee_id)
    if data.start_at <= datetime.now(UTC):
        raise InvalidAppointmentTimeError
    prices = _get_service_prices(db, pet, data.service_ids)
    total_duration = sum(p.duration_minutes for p in prices)
    end_at = data.start_at + timedelta(minutes=total_duration)
    if not _is_within_business_hours(data.start_at, end_at):
        raise OutsideBusinessHoursError
    if _has_conflict(db, employee.id, data.start_at, end_at):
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
    _commit_or_raise_conflict(db)
    db.refresh(appointment)
    return appointment


def list_appointments(db: Session, customer_id: int) -> list[Appointment]:
    return list(
        db.scalars(
            _customer_appointments(customer_id)
            .order_by(Appointment.start_at.desc(), Appointment.id)
            .options(selectinload(Appointment.services))
        ).all()
    )


def list_available_slots(
    db: Session,
    pet_id: int,
    employee_id: int,
    day: date,
    service_ids: list[int],
    customer_id: int,
) -> list[datetime]:
    pet = pet_service.get_pet(db, pet_id, customer_id)
    employee = _get_employee(db, employee_id)
    if day.weekday() in settings.closed_weekdays:
        return []

    opening = datetime.combine(
        day, settings.opening_time, tzinfo=ZoneInfo(settings.business_timezone)
    )
    closing = datetime.combine(
        day, settings.closing_time, tzinfo=ZoneInfo(settings.business_timezone)
    )

    prices = _get_service_prices(db, pet, service_ids)
    duration = timedelta(minutes=sum(price.duration_minutes for price in prices))

    appointments = list(
        db.scalars(
            select(Appointment).where(
                Appointment.employee_id == employee.id,
                Appointment.start_at < closing,
                Appointment.end_at > opening,
            )
        ).all()
    )

    now = datetime.now(UTC)
    slots = []
    candidate = opening
    while candidate + duration <= closing:
        candidate_end = candidate + duration
        is_busy = any(
            appointment.start_at < candidate_end and appointment.end_at > candidate
            for appointment in appointments
        )
        if candidate > now and not is_busy:
            slots.append(candidate)
        candidate += SLOT_STEP
    return slots


def get_appointment(db: Session, appointment_id: int, user: User) -> Appointment:
    if user.role == UserRole.CUSTOMER:
        appointment = db.scalar(
            _customer_appointments(user.id)
            .where(Appointment.id == appointment_id)
            .options(selectinload(Appointment.services))
        )
        if appointment is None:
            raise AppointmentNotFoundError
    else:
        appointment = _get_staff_appointment(db, appointment_id, user)
    return appointment


def delete_appointment(db: Session, appointment_id: int, user: User) -> None:
    appointment = get_appointment(db, appointment_id, user)
    if (
        appointment.status != AppointmentStatus.SCHEDULED
        or appointment.start_at <= datetime.now(UTC)
    ):
        raise AppointmentNotCancelableError
    db.delete(appointment)
    db.commit()


def list_agenda(db: Session, day: date, user: User) -> list[Appointment]:
    day_start = datetime.combine(
        day, time(0, 0), tzinfo=ZoneInfo(settings.business_timezone)
    )
    day_end = day_start + timedelta(days=1)
    query = (
        select(Appointment)
        .where(Appointment.start_at >= day_start, Appointment.start_at < day_end)
        .order_by(Appointment.start_at.asc(), Appointment.id)
        .options(selectinload(Appointment.services))
    )

    if user.role == UserRole.EMPLOYEE:
        query = query.where(Appointment.employee_id == user.id)

    return list(db.scalars(query).all())


def update_status(
    db: Session,
    appointment_id: int,
    new_status: AppointmentStatus,
    user: User,
) -> Appointment:
    appointment = _get_staff_appointment(db, appointment_id, user)
    if NEXT_STATUS.get(appointment.status) != new_status:
        raise InvalidStatusTransitionError
    appointment.status = new_status

    db.commit()
    db.refresh(appointment)
    return appointment


def add_service_to_appointment(
    db: Session, appointment_id: int, service_id: int, user: User
) -> Appointment:
    appointment = _get_staff_appointment(db, appointment_id, user)
    if appointment.status not in (
        AppointmentStatus.SCHEDULED,
        AppointmentStatus.IN_PROGRESS,
    ):
        raise AppointmentNotEditableError
    if any(item.service_id == service_id for item in appointment.services):
        raise ServiceAlreadyAddedError

    pet = db.get_one(Pet, appointment.pet_id)
    [service_price] = _get_service_prices(db, pet, service_ids=[service_id])

    new_end_at = appointment.end_at + timedelta(minutes=service_price.duration_minutes)
    if not _is_within_business_hours(appointment.start_at, new_end_at):
        raise OutsideBusinessHoursError
    if _has_conflict(
        db,
        appointment.employee_id,
        appointment.start_at,
        new_end_at,
        exclude_id=appointment.id,
    ):
        raise TimeSlotUnavailableError

    appointment.end_at = new_end_at
    appointment.services.append(
        AppointmentService(service_id=service_id, price_charged=service_price.price)
    )
    _commit_or_raise_conflict(db)
    db.refresh(appointment)
    return appointment
