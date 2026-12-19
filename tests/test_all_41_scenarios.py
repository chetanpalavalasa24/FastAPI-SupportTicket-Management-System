from unittest.mock import MagicMock

import pytest

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

import main
from main import app
from database import get_db
from models import User, SupportTicket
from auth import hash_password
from cache import clear_ticket_cache


# ==========================================
# TEST DATA AND HELPERS
# ==========================================

TICKET_DATA = {
    "title": "Unable to access email",
    "description": "Email application displays an error.",
    "category": "Technical",
    "priority": "Medium"
}


def register_user(
    client,
    email="scenario@example.com",
    password="Scenario@123"
):
    response = client.post(
        "/register",
        json={
            "name": "Scenario User",
            "email": email,
            "password": password
        }
    )

    assert response.status_code == 201
    return response.json()


def login_user(
    client,
    email="scenario@example.com",
    password="Scenario@123"
):
    response = client.post(
        "/login",
        json={
            "email": email,
            "password": password
        }
    )

    assert response.status_code == 200
    return response


def create_user_ticket(client):
    response = client.post(
        "/tickets",
        json=TICKET_DATA
    )

    assert response.status_code == 201
    return response.json()


def prepare_user(client):
    register_user(client)
    login_user(client)


def prepare_admin(db_session):
    admin = User(
        name="Scenario Administrator",
        email="scenario-admin@example.com",
        password=hash_password("Admin@12345"),
        role="admin",
        is_active=True
    )

    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)

    return admin


def login_admin(client):
    return login_user(
        client,
        "scenario-admin@example.com",
        "Admin@12345"
    )


def prepare_admin_ticket(client, db_session):
    prepare_user(client)
    ticket = create_user_ticket(client)

    client.post("/logout")

    prepare_admin(db_session)
    login_admin(client)

    return ticket


def database_failure():
    return OperationalError(
        "CONTROLLED TEST OPERATION",
        {},
        Exception("Controlled database failure")
    )


def safe_client():
    return TestClient(
        app,
        raise_server_exceptions=False
    )


# ==========================================
# POSITIVE SCENARIOS P01-P17
# ==========================================

def test_P01_register_user(client):
    user = register_user(client)

    assert user["role"] == "user"
    assert user["is_active"] is True
    assert "password" not in user


def test_P02_successful_login(client):
    register_user(client)

    response = login_user(client)

    assert response.json()["message"] == "Login successful"


def test_P03_user_dashboard(client):
    prepare_user(client)

    response = client.get("/dashboard")

    assert response.status_code == 200
    assert response.json()["user_name"] == "Scenario User"
    assert response.json()["total_tickets"] == 0


def test_P04_create_ticket(client):
    prepare_user(client)

    ticket = create_user_ticket(client)

    assert ticket["title"] == TICKET_DATA["title"]
    assert ticket["status"] == "Open"


def test_P05_view_own_tickets(client):
    prepare_user(client)
    ticket = create_user_ticket(client)

    response = client.get("/tickets")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == ticket["id"]


def test_P06_view_individual_ticket(client):
    prepare_user(client)
    ticket = create_user_ticket(client)

    response = client.get(f"/tickets/{ticket['id']}")

    assert response.status_code == 200
    assert response.json()["id"] == ticket["id"]


def test_P07_put_ticket(client):
    prepare_user(client)
    ticket = create_user_ticket(client)

    response = client.put(
        f"/tickets/{ticket['id']}",
        json={
            "title": "Updated Email Issue",
            "description": "Issue continues after restart.",
            "category": "Technical",
            "priority": "High"
        }
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Updated Email Issue"
    assert response.json()["priority"] == "High"


def test_P08_patch_ticket(client):
    prepare_user(client)
    ticket = create_user_ticket(client)

    response = client.patch(
        f"/tickets/{ticket['id']}",
        json={"priority": "High"}
    )

    assert response.status_code == 200
    assert response.json()["priority"] == "High"
    assert response.json()["title"] == ticket["title"]
    assert response.json()["description"] == ticket["description"]


def test_P09_delete_own_ticket(client):
    prepare_user(client)
    ticket = create_user_ticket(client)

    response = client.delete(f"/tickets/{ticket['id']}")

    assert response.status_code == 200

    check = client.get(f"/tickets/{ticket['id']}")

    assert check.status_code == 404


def test_P10_logout(client):
    prepare_user(client)

    response = client.post("/logout")

    assert response.status_code == 200

    check = client.get("/dashboard")

    assert check.status_code == 401


def test_P11_admin_login(client, db_session):
    prepare_admin(db_session)

    response = login_admin(client)

    assert response.status_code == 200

    profile = client.get("/profile")

    assert profile.status_code == 200
    assert profile.json()["role"] == "admin"


def test_P12_admin_dashboard(client, db_session):
    prepare_admin(db_session)
    login_admin(client)

    response = client.get("/admin/dashboard")

    assert response.status_code == 200
    assert "total_users" in response.json()
    assert "total_tickets" in response.json()


def test_P13_admin_view_users(client, db_session):
    prepare_admin(db_session)
    login_admin(client)

    response = client.get("/admin/users")

    assert response.status_code == 200
    assert len(response.json()) >= 1

    for user in response.json():
        assert "password" not in user


def test_P14_admin_view_all_tickets(client, db_session):
    ticket = prepare_admin_ticket(client, db_session)

    response = client.get("/admin/tickets")

    assert response.status_code == 200

    tickets = response.json()

    assert any(item["id"] == ticket["id"] for item in tickets)

    matching = next(
        item for item in tickets
        if item["id"] == ticket["id"]
    )

    assert matching["owner"]["email"] == "scenario@example.com"


def test_P15_admin_update_status(client, db_session):
    ticket = prepare_admin_ticket(client, db_session)

    response = client.patch(
        f"/admin/tickets/{ticket['id']}",
        json={"status": "In Progress"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "In Progress"


def test_P16_admin_update_priority(client, db_session):
    ticket = prepare_admin_ticket(client, db_session)

    response = client.patch(
        f"/admin/tickets/{ticket['id']}",
        json={"priority": "High"}
    )

    assert response.status_code == 200
    assert response.json()["priority"] == "High"


def test_P17_admin_delete_ticket(client, db_session):
    ticket = prepare_admin_ticket(client, db_session)

    response = client.delete(f"/tickets/{ticket['id']}")

    assert response.status_code == 200

    check = client.get(f"/tickets/{ticket['id']}")

    assert check.status_code == 404


# ==========================================
# NEGATIVE SCENARIOS N01-N18
# ==========================================

def test_N01_invalid_email(client):
    response = client.post(
        "/register",
        json={
            "name": "Invalid User",
            "email": "invalid-email",
            "password": "Support@123"
        }
    )

    assert response.status_code == 422


def test_N02_duplicate_email(client):
    register_user(client)

    response = client.post(
        "/register",
        json={
            "name": "Duplicate User",
            "email": "scenario@example.com",
            "password": "Support@123"
        }
    )

    assert response.status_code == 409


def test_N03_missing_registration_fields(client):
    response = client.post(
        "/register",
        json={
            "email": "missing@example.com",
            "password": "Support@123"
        }
    )

    assert response.status_code == 422


def test_N04_incorrect_password(client):
    register_user(client)

    response = client.post(
        "/login",
        json={
            "email": "scenario@example.com",
            "password": "WrongPassword"
        }
    )

    assert response.status_code == 401


def test_N05_unregistered_email(client):
    response = client.post(
        "/login",
        json={
            "email": "unknown@example.com",
            "password": "Support@123"
        }
    )

    assert response.status_code == 401


def test_N06_dashboard_without_login(client):
    response = client.get("/dashboard")

    assert response.status_code == 401


def test_N07_user_access_admin_dashboard(client):
    prepare_user(client)

    response = client.get("/admin/dashboard")

    assert response.status_code == 403


def test_N08_access_another_users_ticket(client):
    prepare_user(client)
    ticket = create_user_ticket(client)

    client.post("/logout")

    register_user(
        client,
        email="second@example.com",
        password="Second@12345"
    )

    login_user(
        client,
        email="second@example.com",
        password="Second@12345"
    )

    response = client.get(f"/tickets/{ticket['id']}")

    assert response.status_code == 404


def test_N09_missing_ticket_title(client):
    prepare_user(client)

    response = client.post(
        "/tickets",
        json={
            "description": "Missing title",
            "category": "Technical",
            "priority": "Low"
        }
    )

    assert response.status_code == 422


def test_N10_empty_description(client):
    prepare_user(client)

    response = client.post(
        "/tickets",
        json={
            "title": "Empty Description",
            "description": "",
            "category": "Technical",
            "priority": "Low"
        }
    )

    assert response.status_code == 422


def test_N11_invalid_priority(client):
    prepare_user(client)

    response = client.post(
        "/tickets",
        json={
            "title": "Invalid Priority",
            "description": "Testing invalid priority",
            "category": "Technical",
            "priority": "Urgent"
        }
    )

    assert response.status_code == 422


def test_N12_nonexistent_ticket(client):
    prepare_user(client)

    response = client.get("/tickets/999999")

    assert response.status_code == 404


def test_N13_update_nonexistent_ticket(client):
    prepare_user(client)

    response = client.put(
        "/tickets/999999",
        json=TICKET_DATA
    )

    assert response.status_code == 404


def test_N14_delete_nonexistent_ticket(client):
    prepare_user(client)

    response = client.delete("/tickets/999999")

    assert response.status_code == 404


def test_N15_invalid_update_category(client):
    prepare_user(client)
    ticket = create_user_ticket(client)

    response = client.put(
        f"/tickets/{ticket['id']}",
        json={
            "title": "Updated Ticket",
            "description": "Updated description",
            "category": "Accounts",
            "priority": "High"
        }
    )

    assert response.status_code == 422


def test_N16_access_after_logout(client):
    prepare_user(client)

    logout = client.post("/logout")

    assert logout.status_code == 200

    response = client.get("/dashboard")

    assert response.status_code == 401


def test_N17_user_attempts_admin_update(client):
    prepare_user(client)
    ticket = create_user_ticket(client)

    response = client.patch(
        f"/admin/tickets/{ticket['id']}",
        json={"status": "Resolved"}
    )

    assert response.status_code == 403


def test_N18_public_admin_registration(client):
    response = client.post(
        "/register",
        json={
            "name": "Fake Administrator",
            "email": "fake-admin@example.com",
            "password": "Support@123",
            "role": "admin"
        }
    )

    assert response.status_code == 422


# ==========================================
# EXCEPTION SCENARIOS E01-E06
# ==========================================

def test_E01_database_failure_ticket_creation(
    client,
    monkeypatch
):
    prepare_user(client)

    def failing_create(*args, **kwargs):
        raise database_failure()

    monkeypatch.setattr(
        main,
        "create_ticket",
        failing_create
    )

    response = client.post(
        "/tickets",
        json=TICKET_DATA
    )

    assert response.status_code == 500
    assert response.json()["detail"] == "Database operation failed"


def test_E02_database_failure_ticket_retrieval(
    client,
    monkeypatch
):
    prepare_user(client)

    def failing_retrieve(*args, **kwargs):
        raise database_failure()

    monkeypatch.setattr(
        main,
        "get_ticket_by_id",
        failing_retrieve
    )

    response = client.get("/tickets/1")

    assert response.status_code == 500
    assert response.json()["detail"] == "Database operation failed"


def test_E03_unexpected_exception_ticket_update(
    client,
    monkeypatch
):
    prepare_user(client)
    ticket = create_user_ticket(client)

    def failing_update(*args, **kwargs):
        raise RuntimeError("Controlled update failure")

    monkeypatch.setattr(
        main,
        "update_ticket",
        failing_update
    )

    with safe_client() as test_client:
        test_client.cookies.update(client.cookies)

        response = test_client.put(
            f"/tickets/{ticket['id']}",
            json=TICKET_DATA
        )

    assert response.status_code == 500
    assert response.json()["detail"] == "An unexpected error occurred"


def test_E04_unexpected_exception_ticket_deletion(
    client,
    monkeypatch
):
    prepare_user(client)
    ticket = create_user_ticket(client)

    def failing_delete(*args, **kwargs):
        raise RuntimeError("Controlled deletion failure")

    monkeypatch.setattr(
        main,
        "delete_ticket",
        failing_delete
    )

    with safe_client() as test_client:
        test_client.cookies.update(client.cookies)

        response = test_client.delete(
            f"/tickets/{ticket['id']}"
        )

    assert response.status_code == 500
    assert response.json()["detail"] == "An unexpected error occurred"


def test_E05_mocked_dependency_exception(
    client,
    monkeypatch
):
    prepare_user(client)

    mocked_dependency = MagicMock()
    mocked_dependency.side_effect = database_failure()

    monkeypatch.setattr(
        main,
        "get_ticket_by_id",
        mocked_dependency
    )

    response = client.get("/tickets/1")

    assert response.status_code == 500
    assert response.json()["detail"] == "Database operation failed"

    mocked_dependency.assert_called_once()


def test_E06_database_dependency_failure(
    client
):
    prepare_user(client)

    original_override = app.dependency_overrides.get(get_db)

    def failing_database_dependency():
        raise RuntimeError("Controlled database session failure")
        yield

    app.dependency_overrides[get_db] = failing_database_dependency

    try:
        with safe_client() as test_client:
            test_client.cookies.update(client.cookies)

            response = test_client.get("/dashboard")

        assert response.status_code == 500
        assert response.json()["detail"] == "An unexpected error occurred"

    finally:
        if original_override is not None:
            app.dependency_overrides[get_db] = original_override
        else:
            app.dependency_overrides.pop(get_db, None)