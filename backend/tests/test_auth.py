import os
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from sqlalchemy import select

from auth import AdminUser
from models import User

REGISTER = "/api/auth/register"
LOGIN = "/api/auth/login"
USER = {"name": "Asha Rao", "email": "asha@example.com", "password": "Example-pass-42"}


@pytest.mark.parametrize("path,password", [(REGISTER, "short"), (LOGIN, "test-value-" * 16)])
def test_auth_validation_does_not_echo_submitted_values(client, path, password):
    payload = {**USER, "password": password} if path == REGISTER else {
        "email": USER["email"], "password": password,
    }
    response = client.post(path, json=payload)
    assert response.status_code == 422
    assert password not in response.text
    assert all(set(error) <= {"loc", "msg", "type"} for error in response.json()["detail"])


def test_logout_revokes_only_the_current_token(client, login_as):
    first = login_as()
    response = client.post(LOGIN, json={"email": USER["email"], "password": USER["password"]})
    assert response.status_code == 200
    second = {"Authorization": f"Bearer {response.json()['access_token']}"}

    assert client.post("/api/auth/logout", headers=first).status_code == 204
    assert client.get("/api/events", headers=first).status_code == 401
    assert client.get("/api/events", headers=second).status_code == 200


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


def test_admin_dependency_checks_token_expiration_and_database_role(client, db_session):
    @client.app.get("/test-admin")
    def admin_only(user: AdminUser):
        return {"role": user.role}

    assert client.get("/test-admin").status_code == 401

    registration = client.post(REGISTER, json=USER)
    assert registration.status_code == 201
    user_id = registration.json()["id"]
    login = client.post(LOGIN, json={"email": USER["email"], "password": USER["password"]})
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/test-admin", headers=headers).status_code == 403

    with db_session() as session:
        session.get(User, user_id).role = "admin"
        session.commit()
    assert client.get("/test-admin", headers=headers).json() == {"role": "admin"}

    expired = jwt.encode(
        {"sub": str(user_id), "jti": "expired-test-token", "exp": datetime.now(UTC) - timedelta(seconds=1)},
        os.environ["EVENTLY_JWT_SECRET"],
        algorithm="HS256",
    )
    assert client.get("/test-admin", headers={"Authorization": f"Bearer {expired}"}).status_code == 401
