import pytest
from sqlalchemy import select

from models import User

REGISTER = "/api/auth/register"
LOGIN = "/api/auth/login"
USER = {"name": "Asha Rao", "email": "asha@example.com", "password": "Example-pass-42"}


def test_registration_and_login(client, db_session):
    registration = client.post(REGISTER, json=USER)
    assert registration.status_code == 201
    assert registration.json()["role"] == "user"
    assert "password_hash" not in registration.json()

    with db_session() as session:
        user = session.scalar(select(User).where(User.email == USER["email"]))
        assert user.password_hash != USER["password"]

    login = client.post(LOGIN, json={"email": USER["email"], "password": USER["password"]})
    assert login.status_code == 200
    assert login.json()["access_token"]
    assert login.json()["user"]["role"] == "user"


def test_registration_cannot_grant_admin_role(client, db_session):
    response = client.post(REGISTER, json={**USER, "role": "admin"})
    assert response.status_code in (201, 422)
    with db_session() as session:
        user = session.scalar(select(User).where(User.email == USER["email"]))
        assert user is None or user.role == "user"


def test_duplicate_email_is_rejected_case_insensitively(client):
    assert client.post(REGISTER, json=USER).status_code == 201
    response = client.post(REGISTER, json={**USER, "email": USER["email"].upper()})
    assert response.status_code == 409


@pytest.mark.parametrize(
    "invalid_field",
    [{"email": "not-an-email"}, {"name": "  "}, {"password": "short"}],
)
def test_registration_validates_input(client, invalid_field):
    assert client.post(REGISTER, json={**USER, **invalid_field}).status_code == 422


@pytest.mark.parametrize("email", [USER["email"], "unknown@example.com"])
def test_login_rejects_invalid_credentials(client, email):
    assert client.post(REGISTER, json=USER).status_code == 201
    response = client.post(LOGIN, json={"email": email, "password": "Incorrect-pass-42"})
    assert response.status_code == 401
