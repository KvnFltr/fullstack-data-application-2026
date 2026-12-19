from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    JWT_ALGORITHM,
    decode_access_token,
    verify_password,
)
from app.models import User

PASSWORD = "mot-de-passe-de-test"


def test_token_contient_un_identifiant_utilisateur_valide() -> None:
    user_id = 123
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {
            "sub": str(user_id),
            "iat": now,
            "exp": now + timedelta(minutes=5),
        },
        settings.jwt_secret.get_secret_value(),
        algorithm=JWT_ALGORITHM,
    )

    assert decode_access_token(token) == user_id
    claims = jwt.decode(
        token,
        settings.jwt_secret.get_secret_value(),
        algorithms=[JWT_ALGORITHM],
    )
    assert set(claims) == {"sub", "iat", "exp"}


def test_inscription_persiste_le_hash_sans_le_renvoyer(
    client: TestClient, db: Session
) -> None:
    response = client.post(
        "/auth/register",
        json={
            "email": "new-user@example.com",
            "password": PASSWORD,
            "display_name": "New User",
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == "new-user@example.com"
    assert "password" not in response.json()
    assert "password_hash" not in response.json()
    user = db.scalar(
        select(User).where(User.email == "new-user@example.com")
    )
    assert user is not None
    assert user.password_hash != PASSWORD
    assert verify_password(PASSWORD, user.password_hash)


def test_email_deja_utilise_renvoie_409(client: TestClient) -> None:
    payload = {
        "email": "duplicate@example.com",
        "password": PASSWORD,
        "display_name": "Duplicate",
    }
    assert client.post("/auth/register", json=payload).status_code == 201

    response = client.post("/auth/register", json=payload)

    assert response.status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {
            "email": "not-an-email",
            "password": PASSWORD,
            "display_name": "Invalid Email",
        },
        {
            "email": "short-password@example.com",
            "password": "short",
            "display_name": "Short Password",
        },
        {
            "email": "long-password@example.com",
            "password": "x" * 129,
            "display_name": "Long Password",
        },
    ],
)
def test_inscription_invalide_renvoie_422(
    client: TestClient, payload: dict[str, str]
) -> None:
    assert client.post("/auth/register", json=payload).status_code == 422


def test_connexion_et_route_me(client: TestClient) -> None:
    registration = client.post(
        "/auth/register",
        json={
            "email": "login@example.com",
            "password": PASSWORD,
            "display_name": "Login User",
        },
    )
    assert registration.status_code == 201

    response = client.post(
        "/auth/login",
        data={"username": "login@example.com", "password": PASSWORD},
    )

    assert response.status_code == 200
    token = response.json()["access_token"]
    assert response.json()["token_type"] == "bearer"
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json() == registration.json()


@pytest.mark.parametrize(
    ("username", "password"),
    [
        ("existing@example.com", "mot-de-passe-incorrect"),
        ("unknown@example.com", "mot-de-passe-incorrect"),
    ],
)
def test_echecs_de_connexion_ont_le_meme_message(
    client: TestClient, username: str, password: str
) -> None:
    client.post(
        "/auth/register",
        json={
            "email": "existing@example.com",
            "password": PASSWORD,
            "display_name": "Existing User",
        },
    )
    response = client.post(
        "/auth/login",
        data={"username": username, "password": password},
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Email ou mot de passe incorrect"}
    assert response.headers["www-authenticate"] == "Bearer"


def test_get_me_retourne_le_meme_401_pour_les_jetons_invalides(
    client: TestClient, alice: User
) -> None:
    now = datetime.now(timezone.utc)
    expired_token = jwt.encode(
        {
            "sub": str(alice.id),
            "iat": now - timedelta(minutes=10),
            "exp": now - timedelta(minutes=5),
        },
        settings.jwt_secret.get_secret_value(),
        algorithm=JWT_ALGORITHM,
    )
    cases = [
        {},
        {"Authorization": "Bearer malformed"},
        {"Authorization": f"Bearer {expired_token}"},
        {"Authorization": "Bearer " + jwt.encode(
            {
                "sub": "999999",
                "iat": now,
                "exp": now + timedelta(minutes=5),
            },
            settings.jwt_secret.get_secret_value(),
            algorithm=JWT_ALGORITHM,
        )},
    ]

    responses = [client.get("/auth/me", headers=headers) for headers in cases]

    assert all(response.status_code == 401 for response in responses)
    assert len({response.json()["detail"] for response in responses}) == 1
    assert all(
        response.headers["www-authenticate"] == "Bearer"
        for response in responses
    )


def test_ancien_jeton_est_refuse_apres_suppression_du_compte(
    client_alice: TestClient, alice: User, db: Session
) -> None:
    user = db.get(User, alice.id)
    assert user is not None
    db.delete(user)
    db.commit()

    response = client_alice.get("/auth/me")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
