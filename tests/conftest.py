from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.core.dependencies import get_db
from app.main import app


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """Provide an isolated in-memory SQLite session with foreign keys enabled."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fk(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient wired to the isolated test DB session."""

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def sample_entities(client: TestClient) -> dict:
    """Create a baseline client, recipient, zone, and driver via API."""
    sender = client.post(
        "/clients/",
        json={
            "nom": "Alami",
            "prenom": "Sara",
            "email": "sara.alami@example.com",
            "telephone": "0612345678",
            "adresse": "12 Rue Mohammed V, Casablanca",
        },
    ).json()
    recipient = client.post(
        "/recipients/",
        json={
            "nom": "Bennani",
            "prenom": "Youssef",
            "email": "youssef.bennani@example.com",
            "telephone": "0698765432",
            "adresse": "45 Avenue Hassan II, Rabat",
        },
    ).json()
    zone = client.post(
        "/zones/",
        json={"nom": "Casablanca Centre", "code_postal": "20000"},
    ).json()
    driver = client.post(
        "/drivers/",
        json={
            "nom": "Tazi",
            "prenom": "Karim",
            "telephone": "0655443322",
            "vehicule": "Camionnette Kangoo",
            "id_zone": zone["id"],
        },
    ).json()
    return {
        "sender": sender,
        "recipient": recipient,
        "zone": zone,
        "driver": driver,
    }
