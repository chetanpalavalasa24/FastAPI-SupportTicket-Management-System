def test_admin_dashboard(admin_client):

    response = admin_client.get("/admin/dashboard")

    assert response.status_code == 200
    assert "total_users" in response.json()
    assert "total_tickets" in response.json()


def test_admin_users(admin_client):

    response = admin_client.get("/admin/users")

    assert response.status_code == 200

    for user in response.json():
        assert "password" not in user


def test_admin_tickets(admin_client):

    response = admin_client.get("/admin/tickets")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_normal_user_cannot_access_admin(logged_in_client):

    response = logged_in_client.get("/admin/dashboard")

    assert response.status_code == 403


def test_normal_user_cannot_update_admin_ticket(logged_in_client):

    response = logged_in_client.patch(
        "/admin/tickets/1",
        json={
            "status": "Resolved"
        }
    )

    assert response.status_code == 403


def test_admin_can_update_ticket(client, db_session, admin_user):

    from models import User, SupportTicket
    from auth import hash_password

    user = User(
        name="Ticket Owner",
        email="owner@example.com",
        password=hash_password("Owner@12345"),
        role="user",
        is_active=True
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    ticket = SupportTicket(
        title="Test Issue",
        description="Test description",
        category="Technical",
        priority="Low",
        status="Open",
        user_id=user.id
    )

    db_session.add(ticket)
    db_session.commit()
    db_session.refresh(ticket)

    login = client.post(
        "/login",
        json={
            "email": "admin-test@example.com",
            "password": "Admin@12345"
        }
    )

    assert login.status_code == 200

    response = client.patch(
        f"/admin/tickets/{ticket.id}",
        json={
            "status": "Resolved",
            "priority": "High"
        }
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Resolved"
    assert response.json()["priority"] == "High"


def test_cross_user_ticket_access(client, db_session):

    from models import User, SupportTicket
    from auth import hash_password

    first_user = User(
        name="First User",
        email="first@example.com",
        password=hash_password("First@12345"),
        role="user",
        is_active=True
    )

    second_user = User(
        name="Second User",
        email="second@example.com",
        password=hash_password("Second@12345"),
        role="user",
        is_active=True
    )

    db_session.add_all([first_user, second_user])
    db_session.commit()

    ticket = SupportTicket(
        title="Private Ticket",
        description="Private description",
        category="Technical",
        priority="Low",
        status="Open",
        user_id=first_user.id
    )

    db_session.add(ticket)
    db_session.commit()
    db_session.refresh(ticket)

    login = client.post(
        "/login",
        json={
            "email": "second@example.com",
            "password": "Second@12345"
        }
    )

    assert login.status_code == 200

    response = client.get(f"/tickets/{ticket.id}")

    assert response.status_code == 404