from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Reservation, User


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


def test_creer_reservation_puis_la_relire(
    client_bob: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client_bob.post(
        "/reservations",
        json={
            "item_id": item_velo["id"],
            "date_debut": "2027-09-01",
            "date_fin": "2027-09-05",
        },
    )

    assert response.status_code == 201
    created = response.json()
    assert created["statut"] == "active"
    assert client_bob.get(f"/reservations/{created['id']}").json() == created


def test_annuler_deux_fois_renvoie_409(
    client_bob: TestClient, reservation: dict[str, Any]
) -> None:
    path = f"/reservations/{reservation['id']}"
    first_cancel = client_bob.patch(path, json={"statut": "annulee"})
    assert first_cancel.status_code == 200

    response = client_bob.patch(path, json={"statut": "annulee"})

    assert response.status_code == 409
    assert client_bob.get(path).json()["statut"] == "annulee"


def test_dates_incoherentes_renvoient_422(
    client_bob: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client_bob.post(
        "/reservations",
        json={
            "item_id": item_velo["id"],
            "date_debut": "2027-09-05",
            "date_fin": "2027-09-01",
        },
    )

    assert response.status_code == 422


def test_item_absent_renvoie_404(client_bob: TestClient) -> None:
    response = client_bob.post(
        "/reservations",
        json={
            "item_id": 999999,
            "date_debut": "2027-09-01",
            "date_fin": "2027-09-05",
        },
    )

    assert response.status_code == 404


def test_item_indisponible_renvoie_409(
    client_alice: TestClient,
    client_bob: TestClient,
    item_velo: dict[str, Any],
) -> None:
    update = client_alice.patch(
        f"/items/{item_velo['id']}", json={"disponible": False}
    )
    assert update.status_code == 200

    response = client_bob.post(
        "/reservations",
        json={
            "item_id": item_velo["id"],
            "date_debut": "2027-09-01",
            "date_fin": "2027-09-05",
        },
    )

    assert response.status_code == 409
    assert client_bob.get("/reservations").json() == []


def test_listing_filtre_par_item(
    client_bob: TestClient,
    item_velo: dict[str, Any],
    reservation: dict[str, Any],
) -> None:
    response = client_bob.get(
        "/reservations", params={"item_id": item_velo["id"], "limit": 1}
    )

    assert response.status_code == 200
    assert [row["id"] for row in response.json()] == [reservation["id"]]


@pytest.mark.parametrize(
    ("date_debut", "date_fin", "expected_status"),
    [
        ("2027-01-05", "2027-01-10", 201),
        ("2027-01-16", "2027-01-20", 201),
        ("2027-01-05", "2027-01-12", 409),
        ("2027-01-12", "2027-01-18", 409),
        ("2027-01-05", "2027-01-20", 409),
        ("2027-01-15", "2027-01-20", 201),
    ],
)
def test_chevauchement_reservations(
    client_bob: TestClient,
    client_carol: TestClient,
    item_velo: dict[str, Any],
    date_debut: str,
    date_fin: str,
    expected_status: int,
) -> None:
    existing = client_bob.post(
        "/reservations",
        json={
            "item_id": item_velo["id"],
            "date_debut": "2027-01-10",
            "date_fin": "2027-01-15",
        },
    )
    assert existing.status_code == 201

    response = client_carol.post(
        "/reservations",
        json={
            "item_id": item_velo["id"],
            "date_debut": date_debut,
            "date_fin": date_fin,
        },
    )

    assert response.status_code == expected_status


def test_emprunteur_vient_du_jeton(
    client_alice: TestClient,
    client_bob: TestClient,
    alice: User,
    db: Session,
    bob: User,
) -> None:
    item = client_bob.post(
        "/items", json={"titre": "Tente", "tarif_jour": 10}
    ).json()

    response = client_alice.post(
        "/reservations",
        json={
            "item_id": item["id"],
            "borrower_id": bob.id,
            "date_debut": "2027-10-01",
            "date_fin": "2027-10-03",
        },
    )

    assert response.status_code == 201
    stored = db.scalar(
        select(Reservation).where(Reservation.id == response.json()["id"])
    )
    assert stored is not None
    assert stored.borrower_id == alice.id
    assert stored.borrower_id != bob.id


@pytest.mark.parametrize(
    ("identity", "expected_status"),
    [
        ("anonymous", 401),
        ("owner", 200),
        ("borrower", 200),
        ("other", 200),
    ],
)
def test_lecture_reservation_requiert_un_compte(
    request: pytest.FixtureRequest,
    reservation: dict[str, Any],
    identity: str,
    expected_status: int,
) -> None:
    client = {
        "anonymous": request.getfixturevalue("client"),
        "owner": request.getfixturevalue("client_alice"),
        "borrower": request.getfixturevalue("client_bob"),
        "other": request.getfixturevalue("client_carol"),
    }[identity]

    assert client.get("/reservations").status_code == expected_status
    assert (
        client.get(f"/reservations/{reservation['id']}").status_code
        == expected_status
    )


@pytest.mark.parametrize(
    ("identity", "expected_status"),
    [
        ("anonymous", 401),
        ("owner", 409),
        ("borrower", 201),
        ("other", 201),
    ],
)
def test_creation_reservation_requiert_un_compte_et_refuse_le_proprietaire(
    request: pytest.FixtureRequest,
    item_velo: dict[str, Any],
    identity: str,
    expected_status: int,
) -> None:
    client = {
        "anonymous": request.getfixturevalue("client"),
        "owner": request.getfixturevalue("client_alice"),
        "borrower": request.getfixturevalue("client_bob"),
        "other": request.getfixturevalue("client_carol"),
    }[identity]

    response = client.post(
        "/reservations",
        json={
            "item_id": item_velo["id"],
            "date_debut": "2027-11-01",
            "date_fin": "2027-11-03",
        },
    )

    assert response.status_code == expected_status


@pytest.mark.parametrize(
    ("identity", "expected_status"),
    [
        ("anonymous", 401),
        ("owner", 200),
        ("borrower", 200),
        ("other", 403),
    ],
)
def test_annulation_reservation_est_reservee_aux_parties(
    request: pytest.FixtureRequest,
    reservation: dict[str, Any],
    identity: str,
    expected_status: int,
) -> None:
    client = {
        "anonymous": request.getfixturevalue("client"),
        "owner": request.getfixturevalue("client_alice"),
        "borrower": request.getfixturevalue("client_bob"),
        "other": request.getfixturevalue("client_carol"),
    }[identity]

    response = client.patch(
        f"/reservations/{reservation['id']}", json={"statut": "annulee"}
    )

    assert response.status_code == expected_status


def test_ac_01_1_owner_closes_active_reservation(
    client_alice: TestClient,
    reservation: dict[str, Any],
) -> None:
    response = client_alice.patch(
        f"/reservations/{reservation['id']}", json={"statut": "terminee"}
    )

    assert response.status_code == 200
    assert response.json()["statut"] == "terminee"


def test_ac_01_2_anonymous_cannot_close_reservation(
    client: TestClient,
    reservation: dict[str, Any],
) -> None:
    response = client.patch(
        f"/reservations/{reservation['id']}", json={"statut": "terminee"}
    )

    assert response.status_code == 401


def test_ac_01_3_other_user_cannot_close_reservation(
    client_carol: TestClient,
    reservation: dict[str, Any],
) -> None:
    response = client_carol.patch(
        f"/reservations/{reservation['id']}", json={"statut": "terminee"}
    )

    assert response.status_code == 403


@pytest.mark.parametrize("status", ["annulee", "terminee"])
def test_ac_01_4_only_active_reservations_can_be_closed(
    client_alice: TestClient,
    db: Session,
    reservation: dict[str, Any],
    status: str,
) -> None:
    stored = db.get(Reservation, reservation["id"])
    assert stored is not None
    stored.statut = status
    db.commit()

    response = client_alice.patch(
        f"/reservations/{reservation['id']}", json={"statut": "terminee"}
    )

    assert response.status_code == 409
    assert (
        client_alice.get(f"/reservations/{reservation['id']}").json()["statut"]
        == status
    )


def test_ac_01_5_missing_reservation_cannot_be_closed(
    client_alice: TestClient,
) -> None:
    response = client_alice.patch(
        "/reservations/999999", json={"statut": "terminee"}
    )

    assert response.status_code == 404
