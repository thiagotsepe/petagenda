from datetime import date, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.core.database import DbSession
from app.dependencies import (
    STAFF_ONLY,
    UNAUTHORIZED,
    CurrentUser,
    Responses,
    StaffUser,
)
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentRead,
    AppointmentServiceAdd,
    AppointmentStatusUpdate,
)
from app.services import appointment as appointment_service
from app.services.pet import PetNotFoundError

router = APIRouter(
    prefix="/appointments", tags=["appointments"], responses=UNAUTHORIZED
)

APPOINTMENT_NOT_FOUND: Responses = {404: {"description": "Appointment not found"}}
PET_OR_EMPLOYEE_NOT_FOUND: Responses = {
    404: {"description": "Pet or employee not found"}
}


@router.post(
    "",
    response_model=AppointmentRead,
    status_code=status.HTTP_201_CREATED,
    responses={
        **PET_OR_EMPLOYEE_NOT_FOUND,
        409: {"description": "Employee is not available at this time"},
    },
)
def create_appointment(
    current_user: CurrentUser, db: DbSession, data: AppointmentCreate
):
    try:
        return appointment_service.create_appointment(db, data, current_user.id)
    except PetNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Pet not found"
        ) from None
    except appointment_service.EmployeeNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found"
        ) from None
    except appointment_service.InvalidAppointmentTimeError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Appointment must be in the future",
        ) from None
    except appointment_service.ServiceNotAvailableError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="One or more services are not available for this pet",
        ) from None
    except appointment_service.OutsideBusinessHoursError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Appointment is outside business hours",
        ) from None
    except appointment_service.TimeSlotUnavailableError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Employee is not available at this time",
        ) from None


@router.get("", response_model=list[AppointmentRead])
def list_appointments(current_user: CurrentUser, db: DbSession):
    return appointment_service.list_appointments(db, current_user.id)


@router.get("/agenda", response_model=list[AppointmentRead], responses=STAFF_ONLY)
def list_agenda(staff: StaffUser, db: DbSession, day: date):
    return appointment_service.list_agenda(db, day, staff)


@router.get(
    "/available-slots",
    response_model=list[datetime],
    responses=PET_OR_EMPLOYEE_NOT_FOUND,
)
def list_available_slots(
    current_user: CurrentUser,
    db: DbSession,
    pet_id: int,
    employee_id: int,
    day: date,
    service_ids: Annotated[list[int], Query(min_length=1)],
):
    if len(service_ids) != len(set(service_ids)):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Duplicate service ids are not allowed",
        )
    try:
        return appointment_service.list_available_slots(
            db, pet_id, employee_id, day, service_ids, current_user.id
        )
    except PetNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Pet not found"
        ) from None
    except appointment_service.EmployeeNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found"
        ) from None
    except appointment_service.ServiceNotAvailableError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="One or more services are not available for this pet",
        ) from None


@router.get(
    "/{appointment_id}",
    response_model=AppointmentRead,
    responses=APPOINTMENT_NOT_FOUND,
)
def get_appointment(current_user: CurrentUser, db: DbSession, appointment_id: int):
    try:
        return appointment_service.get_appointment(db, appointment_id, current_user)
    except appointment_service.AppointmentNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found"
        ) from None


@router.delete(
    "/{appointment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **APPOINTMENT_NOT_FOUND,
        409: {
            "description": "Only scheduled appointments that have not started "
            "can be canceled"
        },
    },
)
def delete_appointment(current_user: CurrentUser, db: DbSession, appointment_id: int):
    try:
        appointment_service.delete_appointment(db, appointment_id, current_user)
    except appointment_service.AppointmentNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found"
        ) from None
    except appointment_service.AppointmentNotCancelableError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only scheduled appointments that have not started can be canceled",
        ) from None


@router.patch(
    "/{appointment_id}/status",
    response_model=AppointmentRead,
    responses={
        **STAFF_ONLY,
        **APPOINTMENT_NOT_FOUND,
        409: {"description": "Status can only move to the next step"},
    },
)
def update_status(
    staff: StaffUser, db: DbSession, appointment_id: int, data: AppointmentStatusUpdate
):
    try:
        return appointment_service.update_status(db, appointment_id, data.status, staff)
    except appointment_service.AppointmentNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found"
        ) from None
    except appointment_service.InvalidStatusTransitionError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Status can only move to the next step",
        ) from None


@router.post(
    "/{appointment_id}/services",
    response_model=AppointmentRead,
    status_code=status.HTTP_201_CREATED,
    responses={
        **STAFF_ONLY,
        **APPOINTMENT_NOT_FOUND,
        409: {
            "description": "Pet is already ready, service already added, "
            "or employee is not available until the new end time"
        },
    },
)
def add_service_to_appointment(
    staff: StaffUser, db: DbSession, appointment_id: int, data: AppointmentServiceAdd
):
    try:
        return appointment_service.add_service_to_appointment(
            db, appointment_id, data.service_id, staff
        )
    except appointment_service.AppointmentNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found"
        ) from None
    except appointment_service.AppointmentNotEditableError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Services can only be added before the pet is ready",
        ) from None
    except appointment_service.ServiceAlreadyAddedError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Service already added to this appointment",
        ) from None
    except appointment_service.ServiceNotAvailableError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Service is not available for this pet",
        ) from None
    except appointment_service.OutsideBusinessHoursError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Appointment would end outside business hours",
        ) from None
    except appointment_service.TimeSlotUnavailableError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Employee is not available until the new end time",
        ) from None
