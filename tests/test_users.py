import pytest

from models import User
from security import verify_password, verify_access_token

# REGISTER
def test_register_user(client, db_session):
    user_data = {
        "email": "test@example.com",
        "password": "MySecret123"
    }

    # First registration
    first_response = client.post("/auth/register", json=user_data)

    assert first_response.status_code == 201
    assert first_response.json() == {"email": "test@example.com"}

    # Verify password was hashed
    db_user = db_session.query(User).filter(
        User.email == user_data["email"]
    ).first()

    assert db_user is not None
    assert verify_password("MySecret123", db_user.hashed_password)
    assert not verify_password("WrongPassword", db_user.hashed_password)

    # Duplicate registration
    second_response = client.post("/auth/register", json=user_data)

    assert second_response.status_code == 409

    users_count = db_session.query(User).filter(
        User.email == user_data["email"]
    ).count()

    assert users_count == 1

def test_register_user_invalid_email(client):
    response = client.post(
        "/auth/register",
        json={
            "email": "not-an-email",
            "password": "ValidPassword123"
        }
    )

    assert response.status_code == 422

@pytest.mark.parametrize("password", ["short", "a" * 129, 12345678, None])
def test_register_user_invalid_password(client, password):
    response = client.post(
        "/auth/register",
        json={
            "email": "test@example.com",
            "password": password
        }
    )

    assert response.status_code == 422


# LOGIN
def test_login_user(client, db_session):
    user_data = {
        "email": "login@example.com",
        "password": "MySecret123"
    }

    # Register user
    client.post("/auth/register", json=user_data)

    # Login
    response = client.post("/auth/login", json=user_data)

    assert response.status_code == 200

    data = response.json()

    assert data["token_type"] == "bearer"
    assert "access_token" in data

    # Verify JWT
    user = db_session.query(User).filter(
        User.email == user_data["email"]
    ).first()

    payload = verify_access_token(data["access_token"])
    assert payload["sub"] == str(user.id)

def test_login_user_not_found(client):
    response = client.post(
        "/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "MySecret123"
        }
    )

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Invalid email or password"
    }

def test_login_user_wrong_password(client):
    user_data = {
        "email": "wrong_password@example.com",
        "password": "MySecret123"
    }

    client.post("/auth/register", json=user_data)

    response = client.post(
        "/auth/login",
        json={
            "email": "wrong_password@example.com",
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Invalid email or password"
    }

def test_login_user_invalid_email(client):
    response = client.post(
        "/auth/login",
        json={
            "email": "not-an-email",
            "password": "MySecret123"
        }
    )

    assert response.status_code == 422

@pytest.mark.parametrize("password", ["", "a" * 129, 12345678, None])
def test_login_user_invalid_password(client, password):
    response = client.post(
        "/auth/login",
        json={
            "email": "test@example.com",
            "password": password
        }
    )

    assert response.status_code == 422