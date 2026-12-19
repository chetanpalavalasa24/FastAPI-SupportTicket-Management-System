import pytest

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from fastapi.testclient import TestClient

from database import Base, get_db
from main import app
from models import User
from auth import hash_password
from cache import clear_ticket_cache


TEST_DATABASE_URL = "sqlite://"


engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)


@event.listens_for(engine, "connect")
def enable_foreign_keys(connection, record):
    cursor = connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


@pytest.fixture
def db_session():

    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    yield db

    db.close()

    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client(db_session):

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    clear_ticket_cache()

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    clear_ticket_cache()


@pytest.fixture
def normal_user(client):

    response = client.post(
        "/register",
        json={
            "name": "Test User",
            "email": "test@example.com",
            "password": "Test@12345"
        }
    )

    assert response.status_code == 201

    return response.json()


@pytest.fixture
def logged_in_client(client, normal_user):

    response = client.post(
        "/login",
        json={
            "email": "test@example.com",
            "password": "Test@12345"
        }
    )

    assert response.status_code == 200

    return client


@pytest.fixture
def admin_user(db_session):

    admin = User(
        name="Test Administrator",
        email="admin-test@example.com",
        password=hash_password("Admin@12345"),
        role="admin",
        is_active=True
    )

    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)

    return admin


@pytest.fixture
def admin_client(client, admin_user):

    response = client.post(
        "/login",
        json={
            "email": "admin-test@example.com",
            "password": "Admin@12345"
        }
    )

    assert response.status_code == 200

    return client