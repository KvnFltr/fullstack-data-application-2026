from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Avis, User


@pytest.fixture
def reservation(
    client_bob: TestClient, item_velo: dict[str, Any]
) -> dict[str, Any]:
    response = client_bob.post(
        "/reservations",
        json={
            "item_id": item_velo["id"],
            "date_debut": "2027-09-01",
            "date_fin": "2027-09-05",
        },
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def completed_reservation(
    client_alice: TestClient,
    reservation: dict[str, Any],
) -> dict[str, Any]:
    response = client_alice.patch(
        f"/reservations/{reservation['id']}", json={"statut": "terminee"}
    )
    assert response.status_code == 200
    return response.json()


@pytest.mark.parametrize("commentaire", [None, "Matériel en bon état"])
def test_ac_02_1_borrower_reviews_completed_reservation(
    client_bob: TestClient,
    completed_reservation: dict[str, Any],
    bob: User,
    commentaire: str | None,
) -> None:
    initial_reservation = client_bob.get(
        f"/reservations/{completed_reservation['id']}"
    )
    assert initial_reservation.status_code == 200
    assert initial_reservation.json()["borrower_id"] == bob.id
    assert initial_reservation.json()["avis_depose"] is False

    response = client_bob.post(
        f"/reservations/{completed_reservation['id']}/avis",
        json={"note": 4, "commentaire": commentaire},
    )

    assert response.status_code == 201
    assert response.json()["reservation_id"] == completed_reservation["id"]
    assert response.json()["note"] == 4
    assert response.json()["commentaire"] == commentaire

    reservation_read = client_bob.get(
        f"/reservations/{completed_reservation['id']}"
    )
    assert reservation_read.status_code == 200
    assert reservation_read.json()["borrower_id"] == bob.id
    assert reservation_read.json()["avis_depose"] is True


def test_ac_02_2_anonymous_cannot_review(
    client: TestClient,
    completed_reservation: dict[str, Any],
) -> None:
    response = client.post(
        f"/reservations/{completed_reservation['id']}/avis",
        json={"note": 4},
    )

    assert response.status_code == 401


def test_ac_02_3_non_borrower_cannot_review(
    client_carol: TestClient,
    completed_reservation: dict[str, Any],
) -> None:
    response = client_carol.post(
        f"/reservations/{completed_reservation['id']}/avis",
        json={"note": 4},
    )

    assert response.status_code == 403


@pytest.mark.parametrize("status", ["active", "annulee"])
def test_ac_02_4_only_completed_reservations_can_be_reviewed(
    client_alice: TestClient,
    client_bob: TestClient,
    reservation: dict[str, Any],
    status: str,
) -> None:
    if status == "annulee":
        cancelled = client_alice.patch(
            f"/reservations/{reservation['id']}", json={"statut": "annulee"}
        )
        assert cancelled.status_code == 200

    response = client_bob.post(
        f"/reservations/{reservation['id']}/avis", json={"note": 4}
    )

    assert response.status_code == 409


def test_ac_02_5_review_cannot_be_duplicated(
    client_bob: TestClient,
    completed_reservation: dict[str, Any],
    db: Session,
) -> None:
    path = f"/reservations/{completed_reservation['id']}/avis"
    first = client_bob.post(
        path, json={"note": 5, "commentaire": "Très bon prêt"}
    )
    assert first.status_code == 201

    second = client_bob.post(path, json={"note": 1, "commentaire": "Autre avis"})

    assert second.status_code == 409
    stored = db.scalar(
        select(Avis).where(
            Avis.reservation_id == completed_reservation["id"]
        )
    )
    assert stored is not None
    assert stored.note == 5
    assert stored.commentaire == "Très bon prêt"


@pytest.mark.parametrize("note", [0, 6, 1.5])
def test_ac_02_6_review_rating_must_be_integer_between_one_and_five(
    client_bob: TestClient,
    completed_reservation: dict[str, Any],
    note: int | float,
) -> None:
    response = client_bob.post(
        f"/reservations/{completed_reservation['id']}/avis",
        json={"note": note},
    )

    assert response.status_code == 422


def test_ac_02_7_missing_reservation_cannot_be_reviewed(
    client_bob: TestClient,
) -> None:
    response = client_bob.post(
        "/reservations/999999/avis", json={"note": 4}
    )

    assert response.status_code == 404


def test_avis_unique_reservation_constraint(
    client_bob: TestClient,
    completed_reservation: dict[str, Any],
    db: Session,
) -> None:
    response = client_bob.post(
        f"/reservations/{completed_reservation['id']}/avis",
        json={"note": 4},
    )
    assert response.status_code == 201

    db.add(Avis(reservation_id=completed_reservation["id"], note=3))
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()


def test_avis_rating_check_constraint(
    completed_reservation: dict[str, Any],
    db: Session,
) -> None:
    db.add(Avis(reservation_id=completed_reservation["id"], note=0))
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()
