from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.service import Service
from app.schemas.service import ServiceCreate, ServiceUpdate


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
            select(Service).filter_by(is_active=is_active).order_by(Service.name)
        ).all()
    )


def create_service(db: Session, service_data: ServiceCreate) -> Service:
    existing = get_service_by_name(db, service_data.name)
    if existing is not None:
        raise ServiceNameAlreadyExistsError

    service = Service(
        name=service_data.name,
        price=service_data.price,
        duration_minutes=service_data.duration_minutes,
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
