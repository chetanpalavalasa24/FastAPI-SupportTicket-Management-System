from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from main import app
from database import get_db
from auth import get_current_user
from models import User
from cache import clear_ticket_cache


# ==========================================
# MOCK USER
# ==========================================

def create_mock_user():

    user = MagicMock(spec=User)

    user.id = 1
    user.name = "Mock User"
    user.email = "mock@example.com"
    user.role = "user"
    user.is_active = True

    return user


# ==========================================
# MOCK TICKET
# ==========================================

def create_mock_ticket():

    ticket = MagicMock()

    ticket.id = 10
    ticket.title = "Mock Ticket"
    ticket.description = "Mock description"
    ticket.category = "Technical"
    ticket.priority = "Medium"
    ticket.status = "Open"
    ticket.user_id = 1

    ticket.created_at = datetime.now(timezone.utc)
    ticket.updated_at = datetime.now(timezone.utc)

    return ticket


# ==========================================
# TEST FIXTURE
# ==========================================

@pytest.fixture
def mock_client():

    mock_db = MagicMock()

    app.dependency_overrides[get_db] = lambda: mock_db
    app.dependency_overrides[get_current_user] = create_mock_user

    clear_ticket_cache()

    try:

        with TestClient(app) as client:
            yield client, mock_db

    finally:

        app.dependency_overrides.clear()
        clear_ticket_cache()


# ==========================================
# TEST 1: MOCK GET SUCCESS
# ==========================================

def test_mock_get_success(mock_client):

    client, mock_db = mock_client

    ticket = create_mock_ticket()

    mock_db.query.return_value.filter.return_value.first.return_value = ticket

    response = client.get("/tickets/10")

    assert response.status_code == 200

    assert response.json()["id"] == 10

    assert response.json()["title"] == "Mock Ticket"

    mock_db.query.assert_called()


# ==========================================
# TEST 2: MOCK GET NOT FOUND
# ==========================================

def test_mock_get_not_found(mock_client):

    client, mock_db = mock_client

    mock_db.query.return_value.filter.return_value.first.return_value = None

    response = client.get("/tickets/999")

    assert response.status_code == 404

    assert response.json()["detail"] == "Ticket not found"


# ==========================================
# TEST 3: MOCK POST SUCCESS
# ==========================================

def test_mock_post_success(mock_client):

    client, mock_db = mock_client

    def mock_refresh(ticket):

        ticket.id = 10
        ticket.status = "Open"
        ticket.user_id = 1

        ticket.created_at = datetime.now(timezone.utc)
        ticket.updated_at = datetime.now(timezone.utc)

    mock_db.refresh.side_effect = mock_refresh

    response = client.post(
        "/tickets",
        json={
            "title": "Mock Ticket",
            "description": "Mock description",
            "category": "Technical",
            "priority": "Medium"
        }
    )

    assert response.status_code == 201

    assert response.json()["id"] == 10

    assert response.json()["title"] == "Mock Ticket"

    mock_db.add.assert_called_once()

    mock_db.commit.assert_called_once()


# ==========================================
# TEST 4: MOCK DATABASE EXCEPTION
# ==========================================

def test_mock_database_exception(mock_client):

    client, mock_db = mock_client

    mock_db.query.side_effect = OperationalError(
        "SELECT * FROM support_tickets",
        {},
        Exception("Controlled database failure")
    )

    response = client.get("/tickets/10")

    assert response.status_code == 500

    assert response.json()["detail"] == "Database operation failed"

    mock_db.query.assert_called()