import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from database import get_db, make_engine
from main import create_app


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
