from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_db
from app.core.config import settings
from app.core.security import create_access_token
from app.main import app
from app.models import Base, Item, Reservation, User

if not settings.test_database_url:
    raise RuntimeError("TEST_DATABASE_URL must point to a dedicated test database")
if settings.test_database_url == settings.database_url:
    raise RuntimeError("Tests must not use the development database")

test_engine = create_engine(settings.test_database_url)
TestSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)


@pytest.fixture(scope="session", autouse=True)
def create_test_schema() -> Iterator[None]:
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


@pytest.fixture(autouse=True)
def clear_test_data() -> Iterator[None]:
    with TestSessionLocal() as db:
        db.execute(delete(Reservation))
        db.execute(delete(Item))
        db.execute(delete(User))
        db.commit()
    yield


@pytest.fixture
def db() -> Iterator[Session]:
    with TestSessionLocal() as db:
        yield db


def _create_user(email: str, display_name: str) -> User:
    with TestSessionLocal() as db:
        user = User(
            email=email,
            password_hash="x",
            display_name=display_name,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user


@pytest.fixture
def alice() -> User:
    return _create_user("alice@example.com", "Alice")


@pytest.fixture
def bob() -> User:
    return _create_user("bob@example.com", "Bob")


@pytest.fixture
def carol() -> User:
    return _create_user("carol@example.com", "Carol")


def _bearer(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


@pytest.fixture
def client() -> Iterator[TestClient]:
    def override_get_db() -> Iterator[Session]:
        db = TestSessionLocal()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def client_alice(client: TestClient, alice: User) -> Iterator[TestClient]:
    with TestClient(app, headers=_bearer(alice)) as authenticated_client:
        yield authenticated_client


@pytest.fixture
def client_bob(client: TestClient, bob: User) -> Iterator[TestClient]:
    with TestClient(app, headers=_bearer(bob)) as authenticated_client:
        yield authenticated_client


@pytest.fixture
def client_carol(client: TestClient, carol: User) -> Iterator[TestClient]:
    with TestClient(app, headers=_bearer(carol)) as authenticated_client:
        yield authenticated_client


@pytest.fixture
def item_velo(
    client_alice: TestClient,
) -> dict[str, Any]:
    response = client_alice.post(
        "/items",
        json={
            "titre": "Vélo de ville",
            "description": "Trois vitesses",
            "tarif_jour": 8.5,
        },
    )
    assert response.status_code == 201
    return response.json()
