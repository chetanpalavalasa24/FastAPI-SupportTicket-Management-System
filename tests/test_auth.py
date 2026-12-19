def test_registration(client):

    response = client.post(
        "/register",
        json={
            "name": "Asha Rao",
            "email": "asha@example.com",
            "password": "Support@123"
        }
    )

    assert response.status_code == 201
    assert response.json()["role"] == "user"
    assert "password" not in response.json()


def test_duplicate_registration(client, normal_user):

    response = client.post(
        "/register",
        json={
            "name": "Another User",
            "email": "test@example.com",
            "password": "Support@123"
        }
    )

    assert response.status_code == 409


def test_invalid_email(client):

    response = client.post(
        "/register",
        json={
            "name": "Asha",
            "email": "invalid-email",
            "password": "Support@123"
        }
    )

    assert response.status_code == 422


def test_missing_registration_fields(client):

    response = client.post(
        "/register",
        json={
            "email": "asha@example.com",
            "password": "Support@123"
        }
    )

    assert response.status_code == 422


def test_public_admin_registration_blocked(client):

    response = client.post(
        "/register",
        json={
            "name": "Fake Admin",
            "email": "fake@example.com",
            "password": "Support@123",
            "role": "admin"
        }
    )

    assert response.status_code == 422


def test_successful_login(client, normal_user):

    response = client.post(
        "/login",
        json={
            "email": "test@example.com",
            "password": "Test@12345"
        }
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Login successful"


def test_failed_login(client, normal_user):

    response = client.post(
        "/login",
        json={
            "email": "test@example.com",
            "password": "WrongPassword"
        }
    )

    assert response.status_code == 401


def test_unknown_email(client):

    response = client.post(
        "/login",
        json={
            "email": "unknown@example.com",
            "password": "Support@123"
        }
    )

    assert response.status_code == 401


def test_protected_endpoint_without_login(client):

    response = client.get("/dashboard")

    assert response.status_code == 401


def test_logout(logged_in_client):

    response = logged_in_client.post("/logout")

    assert response.status_code == 200

    response = logged_in_client.get("/dashboard")

    assert response.status_code == 401