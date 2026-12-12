from typing import Any

import pytest
from fastapi.testclient import TestClient


def test_creer_reservation_puis_la_relire(
    client: TestClient, item_velo: dict[str, Any], owner_id: int
) -> None:
    response = client.post(
        "/reservations",
        json={
            "item_id": item_velo["id"],
            "borrower_id": owner_id,
            "date_debut": "2026-09-01",
            "date_fin": "2026-09-05",
        },
    )

    assert response.status_code == 201
    reservation = response.json()
    assert reservation["statut"] == "active"
    assert client.get(f"/reservations/{reservation['id']}").json() == reservation


def test_annuler_deux_fois_renvoie_409(
    client: TestClient, item_velo: dict[str, Any], owner_id: int
) -> None:
    creation = client.post(
        "/reservations",
        json={
            "item_id": item_velo["id"],
            "borrower_id": owner_id,
            "date_debut": "2026-09-01",
            "date_fin": "2026-09-05",
        },
    )
    reservation_id = creation.json()["id"]
    first_cancel = client.patch(
        f"/reservations/{reservation_id}", json={"statut": "annulee"}
    )
    assert first_cancel.status_code == 200

    response = client.patch(
        f"/reservations/{reservation_id}", json={"statut": "annulee"}
    )

    assert response.status_code == 409
    assert client.get(f"/reservations/{reservation_id}").json()["statut"] == "annulee"


def test_annulation_reservation_absente_renvoie_404(client: TestClient) -> None:
    response = client.patch(
        "/reservations/999", json={"statut": "annulee"}
    )

    assert response.status_code == 404


def test_dates_incoherentes_renvoient_422(
    client: TestClient, item_velo: dict[str, Any], owner_id: int
) -> None:
    response = client.post(
        "/reservations",
        json={
            "item_id": item_velo["id"],
            "borrower_id": owner_id,
            "date_debut": "2026-09-05",
            "date_fin": "2026-09-01",
        },
    )

    assert response.status_code == 422


def test_item_absent_renvoie_404(client: TestClient, owner_id: int) -> None:
    response = client.post(
        "/reservations",
        json={
            "item_id": 999999,
            "borrower_id": owner_id,
            "date_debut": "2027-01-10",
            "date_fin": "2027-01-15",
        },
    )

    assert response.status_code == 404


def test_item_indisponible_renvoie_409(
    client: TestClient, item_velo: dict[str, Any], owner_id: int
) -> None:
    update = client.patch(
        f"/items/{item_velo['id']}", json={"disponible": False}
    )
    assert update.status_code == 200

    response = client.post(
        "/reservations",
        json={
            "item_id": item_velo["id"],
            "borrower_id": owner_id,
            "date_debut": "2027-01-10",
            "date_fin": "2027-01-15",
        },
    )

    assert response.status_code == 409
    assert client.get("/reservations").json() == []


def test_lister_reservations_filtre_par_item(
    client: TestClient, item_velo: dict[str, Any], owner_id: int
) -> None:
    client.post(
        "/reservations",
        json={
            "item_id": item_velo["id"],
            "borrower_id": owner_id,
            "date_debut": "2026-09-01",
            "date_fin": "2026-09-05",
        },
    )

    response = client.get(
        "/reservations", params={"item_id": item_velo["id"], "limit": 1}
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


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
    client: TestClient,
    item_velo: dict[str, Any],
    owner_id: int,
    date_debut: str,
    date_fin: str,
    expected_status: int,
) -> None:
    existing = client.post(
        "/reservations",
        json={
            "item_id": item_velo["id"],
            "borrower_id": owner_id,
            "date_debut": "2027-01-10",
            "date_fin": "2027-01-15",
        },
    )
    assert existing.status_code == 201

    response = client.post(
        "/reservations",
        json={
            "item_id": item_velo["id"],
            "borrower_id": owner_id,
            "date_debut": date_debut,
            "date_fin": date_fin,
        },
    )

    assert response.status_code == expected_status
