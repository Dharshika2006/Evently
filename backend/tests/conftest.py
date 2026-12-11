from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from auth import password_hasher
from database import get_db, make_engine, utc_now
from main import create_app
from models import Event, User


@pytest.fixture
def db_engine(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'test.sqlite3'}")
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(db_engine):
    return sessionmaker(bind=db_engine)


@pytest.fixture
def client(db_engine, db_session, monkeypatch):
    monkeypatch.setenv("EVENTLY_JWT_SECRET", "evently-test-secret-only-for-pytest")
    app = create_app(db_engine)

    def override_get_db():
        with db_session() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def login_as(client, db_session):
    def login(role="user", email="asha@example.com"):
        password = "Example-pass-42"
        with db_session.begin() as session:
            session.add(User(
                name="Asha Rao", email=email, role=role,
                password_hash=password_hasher.hash(password),
            ))
        response = client.post("/api/auth/login", json={"email": email, "password": password})
        assert response.status_code == 200
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return login


@pytest.fixture
def seed_event(db_session):
    def seed(code, name="Indie Music Festival", venue="HITEX, Hyderabad",
             category="Music", days=7, price=799, seats=42):
        with db_session.begin() as session:
            event = Event(
                event_code=code, name=name, venue=venue, category=category,
                date_time=utc_now() + timedelta(days=days),
                ticket_price=price * 100, seats_available=seats,
            )
            session.add(event)
            session.flush()
            return event.id

    return seed
