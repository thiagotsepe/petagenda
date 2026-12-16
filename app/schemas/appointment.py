from datetime import datetime
from decimal import Decimal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator

from app.models.appointment import AppointmentStatus


class AppointmentCreate(BaseModel):
    pet_id: int
    employee_id: int
    start_at: AwareDatetime
    service_ids: list[int] = Field(min_length=1)
    observation: str | None = Field(max_length=400, default=None)

    @field_validator("service_ids", mode="after")
    @classmethod
    def reject_duplicate_service(cls, services: list[int]) -> list[int]:
        if len(services) != len(set(services)):
            raise ValueError("Duplicate service ids are not allowed")
        return services


class AppointmentServiceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    service_id: int
    price_charged: Decimal


class AppointmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    pet_id: int
    employee_id: int
    start_at: datetime
    end_at: datetime
    status: AppointmentStatus
    observation: str | None
    services: list[AppointmentServiceRead]


class AppointmentStatusUpdate(BaseModel):
    status: AppointmentStatus


class AppointmentServiceAdd(BaseModel):
    service_id: int
