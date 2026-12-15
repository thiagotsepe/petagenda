from sqlalchemy import Row, select
from sqlalchemy.orm import Session, selectinload

from app.models.pet import Pet
from app.models.service import Service
from app.models.service_price import ServicePrice
from app.schemas.service import ServiceCreate, ServicePriceCreate, ServiceUpdate


class ServiceNameAlreadyExistsError(Exception):
    pass


class ServiceNotFoundError(Exception):
    pass


def get_service_by_name(db: Session, service_name: str) -> Service | None:
    return db.scalar(select(Service).where(Service.name == service_name))


def get_service(db: Session, service_id: int) -> Service:
    service = db.get(Service, service_id)
    if service is None:
        raise ServiceNotFoundError
    return service


def list_services(db: Session, is_active: bool = True) -> list[Service]:
    return list(
        db.scalars(
            select(Service)
            .filter_by(is_active=is_active)
            .order_by(Service.name)
            .options(selectinload(Service.prices))
        ).all()
    )


def list_services_for_pet(db: Session, pet: Pet) -> list[Row]:
    return list(
        db.execute(
            select(
                Service.id,
                Service.name,
                ServicePrice.price,
                ServicePrice.duration_minutes,
            )
            .join(Service.prices)
            .where(
                Service.is_active,
                ServicePrice.species == pet.species,
                ServicePrice.size == pet.size,
            )
            .order_by(Service.name)
        ).all()
    )


def create_service(db: Session, service_data: ServiceCreate) -> Service:
    existing = get_service_by_name(db, service_data.name)
    if existing is not None:
        raise ServiceNameAlreadyExistsError

    service = Service(
        name=service_data.name,
        prices=[ServicePrice(**price.model_dump()) for price in service_data.prices],
    )
    db.add(service)
    db.commit()
    db.refresh(service)
    return service


def update_service(
    db: Session, service_id: int, service_data: ServiceUpdate
) -> Service:
    service = get_service(db, service_id)
    if service_data.name is not None:
        existing = get_service_by_name(db, service_data.name)
        if existing is not None and service.id != existing.id:
            raise ServiceNameAlreadyExistsError

    update_data = service_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(service, field, value)

    db.commit()
    db.refresh(service)
    return service


def deactivate_service(db: Session, service_id: int) -> None:
    service = get_service(db, service_id)
    service.is_active = False
    db.commit()


def replace_service_prices(
    db: Session, service_id: int, prices_data: list[ServicePriceCreate]
) -> Service:
    service = get_service(db, service_id)
    service.prices.clear()
    db.flush()
    service.prices.extend([ServicePrice(**price.model_dump()) for price in prices_data])
    db.commit()
    db.refresh(service)
    return service
