from datetime import UTC, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from app.core.config import settings
from app.models.pet import PetSize, PetSpecies
from app.models.user import User, UserRole
from app.schemas.pet import PetCreate
from app.schemas.service import ServiceCreate, ServicePriceCreate
from app.services import appointment as appointment_service
from app.services import pet as pet_service
from app.services import service as service_crud

BUSINESS_TZ = ZoneInfo(settings.business_timezone)
SERVICE_NOT_AVAILABLE = "One or more services are not available for this pet"


# --- Dates ---------------------------------------------------------------


@pytest.fixture
def open_day():
    day = datetime.now(BUSINESS_TZ).date() + timedelta(days=1)
    while day.weekday() in settings.closed_weekdays:
        day += timedelta(days=1)
    return day


@pytest.fixture
def opening(open_day):
    return datetime.combine(open_day, settings.opening_time, tzinfo=BUSINESS_TZ)


@pytest.fixture
def closing(open_day):
    return datetime.combine(open_day, settings.closing_time, tzinfo=BUSINESS_TZ)


# --- People, pets and services -------------------------------------------


@pytest.fixture
def make_pet(db):
    def _make_pet(owner: User):
        pet_data = PetCreate(
            name="Thor", species=PetSpecies.DOG, breed="Shih-tzu", size=PetSize.SMALL
        )
        return pet_service.create_pet(db, pet_data, owner.id)

    return _make_pet


@pytest.fixture
def make_service(db):
    def _make_service(name: str, species: PetSpecies = PetSpecies.DOG):
        price = ServicePriceCreate(
            species=species,
            size=PetSize.SMALL,
            price=Decimal("50.00"),
            duration_minutes=60,
        )
        return service_crud.create_service(db, ServiceCreate(name=name, prices=[price]))

    return _make_service


@pytest.fixture
def ana(make_user):
    return make_user("ana@example.com")


@pytest.fixture
def ana_headers(make_headers, ana):
    return make_headers(ana)


@pytest.fixture
def bruno(make_user):
    return make_user("bruno@example.com")


@pytest.fixture
def bruno_headers(make_headers, bruno):
    return make_headers(bruno)


@pytest.fixture
def employee(make_user):
    return make_user("maria@example.com", UserRole.EMPLOYEE)


@pytest.fixture
def bath(make_service):
    return make_service("Banho")


@pytest.fixture
def appointment_data(make_pet, ana, employee, bath, opening):
    return {
        "pet_id": make_pet(ana).id,
        "employee_id": employee.id,
        "start_at": (opening + timedelta(hours=1)).isoformat(),
        "service_ids": [bath.id],
    }


@pytest.fixture
def booked(client, ana_headers, appointment_data):
    response = client.post("/appointments", json=appointment_data, headers=ana_headers)
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def bruno_data(make_pet, bruno, appointment_data):
    return {**appointment_data, "pet_id": make_pet(bruno).id}


# --- Creating an appointment ---------------------------------------------


def test_create_appointment_calculates_end_and_price(
    client, ana_headers, appointment_data, bath
):
    response = client.post("/appointments", json=appointment_data, headers=ana_headers)

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "scheduled"
    duration = datetime.fromisoformat(body["end_at"]) - datetime.fromisoformat(
        body["start_at"]
    )
    assert duration == timedelta(minutes=60)
    assert body["services"] == [{"service_id": bath.id, "price_charged": "50.00"}]


def test_create_appointment_without_token_returns_401(client, appointment_data):
    response = client.post("/appointments", json=appointment_data)

    assert response.status_code == 401


def test_create_appointment_for_other_customer_pet_returns_404(
    client, bruno_headers, appointment_data
):
    response = client.post(
        "/appointments", json=appointment_data, headers=bruno_headers
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Pet not found"


@pytest.mark.parametrize("role", [UserRole.CUSTOMER, UserRole.MANAGER])
def test_create_appointment_with_non_employee_returns_404(
    client, make_user, ana_headers, appointment_data, role
):
    not_employee = make_user("not.employee@example.com", role)
    appointment_data["employee_id"] = not_employee.id

    response = client.post("/appointments", json=appointment_data, headers=ana_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Employee not found"


def test_create_appointment_in_the_past_returns_422(
    client, ana_headers, appointment_data
):
    appointment_data["start_at"] = (datetime.now(UTC) - timedelta(hours=1)).isoformat()

    response = client.post("/appointments", json=appointment_data, headers=ana_headers)

    assert response.status_code == 422
    assert response.json()["detail"] == "Appointment must be in the future"


def test_create_appointment_ending_after_closing_returns_422(
    client, ana_headers, appointment_data, closing
):
    appointment_data["start_at"] = (closing - timedelta(minutes=30)).isoformat()

    response = client.post("/appointments", json=appointment_data, headers=ana_headers)

    assert response.status_code == 422
    assert response.json()["detail"] == "Appointment is outside business hours"


def test_create_appointment_with_service_not_offered_for_pet_returns_422(
    client, ana_headers, appointment_data, make_service
):
    cat_only = make_service("Banho Felino", species=PetSpecies.CAT)
    appointment_data["service_ids"] = [cat_only.id]

    response = client.post("/appointments", json=appointment_data, headers=ana_headers)

    assert response.status_code == 422
    assert response.json()["detail"] == SERVICE_NOT_AVAILABLE


def test_create_appointment_with_inactive_service_returns_422(
    client, db, ana_headers, appointment_data, bath
):
    service_crud.deactivate_service(db, bath.id)

    response = client.post("/appointments", json=appointment_data, headers=ana_headers)

    assert response.status_code == 422
    assert response.json()["detail"] == SERVICE_NOT_AVAILABLE


# --- Double booking (the main rule) --------------------------------------


@pytest.mark.parametrize("minutes_later", [0, 30, -30])
def test_overlapping_appointment_for_same_employee_returns_409(
    client, bruno_headers, booked, bruno_data, minutes_later
):
    start_at = datetime.fromisoformat(booked["start_at"])
    bruno_data["start_at"] = (start_at + timedelta(minutes=minutes_later)).isoformat()

    response = client.post("/appointments", json=bruno_data, headers=bruno_headers)

    assert response.status_code == 409


def test_appointment_starting_when_previous_ends_is_allowed(
    client, bruno_headers, booked, bruno_data
):
    bruno_data["start_at"] = booked["end_at"]

    response = client.post("/appointments", json=bruno_data, headers=bruno_headers)

    assert response.status_code == 201


@pytest.mark.usefixtures("booked")
def test_same_time_with_other_employee_is_allowed(
    client, make_user, bruno_headers, bruno_data
):
    other_employee = make_user("joao@example.com", UserRole.EMPLOYEE)
    bruno_data["employee_id"] = other_employee.id

    response = client.post("/appointments", json=bruno_data, headers=bruno_headers)

    assert response.status_code == 201


@pytest.mark.usefixtures("booked")
def test_database_blocks_double_booking_when_service_check_is_skipped(
    client, bruno_headers, bruno_data, monkeypatch
):
    monkeypatch.setattr(appointment_service, "_has_conflict", lambda *_: False)

    response = client.post("/appointments", json=bruno_data, headers=bruno_headers)

    assert response.status_code == 409


# --- Reading appointments ------------------------------------------------


def test_list_appointments_returns_only_own(client, bruno_headers, booked, bruno_data):
    bruno_data["start_at"] = booked["end_at"]
    client.post("/appointments", json=bruno_data, headers=bruno_headers)

    response = client.get("/appointments", headers=bruno_headers)

    assert response.status_code == 200
    assert [item["pet_id"] for item in response.json()] == [bruno_data["pet_id"]]
