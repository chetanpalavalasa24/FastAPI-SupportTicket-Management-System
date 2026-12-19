import pytest


@pytest.fixture
def ticket_data():

    return {
        "title": "Unable to access email",
        "description": "Email application displays an error.",
        "category": "Technical",
        "priority": "Medium"
    }


@pytest.fixture
def created_ticket(logged_in_client, ticket_data):

    response = logged_in_client.post(
        "/tickets",
        json=ticket_data
    )

    assert response.status_code == 201

    return response.json()


def test_create_ticket(logged_in_client, ticket_data):

    response = logged_in_client.post(
        "/tickets",
        json=ticket_data
    )

    assert response.status_code == 201
    assert response.json()["title"] == ticket_data["title"]
    assert response.json()["status"] == "Open"


def test_get_tickets(logged_in_client, created_ticket):

    response = logged_in_client.get("/tickets")

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_ticket_by_id(logged_in_client, created_ticket):

    ticket_id = created_ticket["id"]

    response = logged_in_client.get(
        f"/tickets/{ticket_id}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == ticket_id


def test_put_ticket(logged_in_client, created_ticket):

    ticket_id = created_ticket["id"]

    response = logged_in_client.put(
        f"/tickets/{ticket_id}",
        json={
            "title": "Updated Email Issue",
            "description": "Issue still exists.",
            "category": "Technical",
            "priority": "High"
        }
    )

    assert response.status_code == 200
    assert response.json()["priority"] == "High"


def test_patch_ticket(logged_in_client, created_ticket):

    ticket_id = created_ticket["id"]

    response = logged_in_client.patch(
        f"/tickets/{ticket_id}",
        json={"priority": "High"}
    )

    assert response.status_code == 200
    assert response.json()["priority"] == "High"
    assert response.json()["title"] == created_ticket["title"]


def test_delete_ticket(logged_in_client, created_ticket):

    ticket_id = created_ticket["id"]

    response = logged_in_client.delete(
        f"/tickets/{ticket_id}"
    )

    assert response.status_code == 200

    response = logged_in_client.get(
        f"/tickets/{ticket_id}"
    )

    assert response.status_code == 404


def test_missing_title(logged_in_client):

    response = logged_in_client.post(
        "/tickets",
        json={
            "description": "Test description",
            "category": "Technical",
            "priority": "Low"
        }
    )

    assert response.status_code == 422


def test_empty_description(logged_in_client):

    response = logged_in_client.post(
        "/tickets",
        json={
            "title": "Test Ticket",
            "description": "",
            "category": "Technical",
            "priority": "Low"
        }
    )

    assert response.status_code == 422


def test_invalid_priority(logged_in_client):

    response = logged_in_client.post(
        "/tickets",
        json={
            "title": "Test Ticket",
            "description": "Test description",
            "category": "Technical",
            "priority": "Urgent"
        }
    )

    assert response.status_code == 422


def test_invalid_category(logged_in_client):

    response = logged_in_client.post(
        "/tickets",
        json={
            "title": "Test Ticket",
            "description": "Test description",
            "category": "Accounts",
            "priority": "Low"
        }
    )

    assert response.status_code == 422


def test_ticket_not_found(logged_in_client):

    response = logged_in_client.get("/tickets/999999")

    assert response.status_code == 404


def test_update_missing_ticket(logged_in_client):

    response = logged_in_client.put(
        "/tickets/999999",
        json={
            "title": "Test",
            "description": "Test description",
            "category": "Technical",
            "priority": "High"
        }
    )

    assert response.status_code == 404


def test_delete_missing_ticket(logged_in_client):

    response = logged_in_client.delete(
        "/tickets/999999"
    )

    assert response.status_code == 404


def test_invalid_update_category(logged_in_client, created_ticket):

    response = logged_in_client.put(
        f"/tickets/{created_ticket['id']}",
        json={
            "title": "Updated",
            "description": "Updated description",
            "category": "Invalid",
            "priority": "High"
        }
    )

    assert response.status_code == 422


def test_ticket_requires_login(client):

    response = client.get("/tickets")

    assert response.status_code == 401