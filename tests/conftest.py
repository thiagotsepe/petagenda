import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from alembic import command
from app.core.config import settings
from app.core.database import get_db
from app.core.security import create_access_token
from app.main import app
from app.models.user import User, UserRole
from app.schemas.user import UserCreate
from app.services import user as user_service


@pytest.fixture(scope="session")
def engine():
    if settings.test_database_url is None:
        raise RuntimeError("TEST_DATABASE_URL is not set")
    alembic_config = Config("alembic.ini")
    alembic_config.attributes["database_url"] = settings.test_database_url
    command.upgrade(alembic_config, "head")

    engine = create_engine(settings.test_database_url)
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine):
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db):
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def user_data():
    return {
        "name": "Ana Souza",
        "email": "ana@example.com",
        "password": "secret123",
    }


@pytest.fixture
def registered_user(client, user_data):
    response = client.post("/auth/register", json=user_data)
    assert response.status_code == 201
    return user_data


@pytest.fixture
def auth_headers(client, registered_user):
    form = {
        "username": registered_user["email"],
        "password": registered_user["password"],
    }
    response = client.post("/auth/login", data=form)
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def make_user(db):
    def _make_user(email: str, role: UserRole = UserRole.CUSTOMER) -> User:
        user_data = UserCreate(name="Test User", email=email, password="secret123")
        return user_service.create_user(db, user_data, role)

    return _make_user


@pytest.fixture
def make_headers():
    def _make_headers(user: User) -> dict[str, str]:
        token = create_access_token(str(user.id))
        return {"Authorization": f"Bearer {token}"}

    return _make_headers