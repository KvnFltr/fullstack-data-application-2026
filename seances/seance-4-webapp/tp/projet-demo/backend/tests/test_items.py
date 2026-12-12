from typing import Any

import pytest
from fastapi.testclient import TestClient


def test_lister_items_filtre_et_limite(
    client: TestClient, owner_id: int
) -> None:
    for title, price, available in (
        ("Vélo rouge", 8.0, True),
        ("Tente", 12.0, False),
        ("Vélo bleu", 9.0, True),
    ):
        response = client.post(
            "/items",
            json={
                "owner_id": owner_id,
                "titre": title,
                "tarif_jour": price,
                "disponible": available,
            },
        )
        assert response.status_code == 201

    response = client.get("/items", params={"q": "vélo", "disponible": True, "limit": 1})

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["titre"] in {"Vélo rouge", "Vélo bleu"}


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({"owner_id": 1, "titre": "ab", "tarif_jour": 8.5}, "titre"),
        ({"owner_id": 1, "titre": "Vélo", "tarif_jour": 0}, "tarif_jour"),
        (
            {
                "owner_id": 1,
                "titre": "Vélo",
                "tarif_jour": 8.5,
                "couleur": "rouge",
            },
            "couleur",
        ),
    ],
)
def test_creation_item_invalide_renvoie_422(
    client: TestClient, payload: dict[str, Any], field: str
) -> None:
    response = client.post("/items", json=payload)

    assert response.status_code == 422
    assert field in [error["loc"][-1] for error in response.json()["detail"]]


def test_patch_item_ne_remplace_que_les_champs_fournis(
    client: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client.patch(
        f"/items/{item_velo['id']}", json={"titre": "Vélo pliant"}
    )

    assert response.status_code == 200
    assert response.json()["titre"] == "Vélo pliant"
    assert response.json()["description"] == "Trois vitesses"
    assert response.json()["tarif_jour"] == "8.50"
    assert response.json()["owner"] == {
        "id": item_velo["owner"]["id"],
        "display_name": "Test Owner",
    }
    assert "email" not in response.json()["owner"]
    assert "password_hash" not in response.json()["owner"]


def test_creation_avec_proprietaire_inexistant_est_annulee(
    client: TestClient,
) -> None:
    response = client.post(
        "/items",
        json={
            "owner_id": 999999,
            "titre": "Objet invalide",
            "tarif_jour": 8.5,
        },
    )

    assert response.status_code == 409
    assert client.get("/items").json() == []


def test_remplacement_item_inexistant_renvoie_404(client: TestClient) -> None:
    response = client.put(
        "/items/999",
        json={"owner_id": 1, "titre": "Vélo", "tarif_jour": 8.5},
    )

    assert response.status_code == 404


def test_suppression_item_est_visible_a_la_lecture(
    client: TestClient, item_velo: dict[str, Any]
) -> None:
    item_id = item_velo["id"]

    response = client.delete(f"/items/{item_id}")

    assert response.status_code == 204
    assert client.get(f"/items/{item_id}").status_code == 404


@pytest.mark.parametrize(
    "path",
    ["/items/0", "/items/-1", "/items/abc"],
)
def test_identifiant_item_invalide_renvoie_422(
    client: TestClient, path: str
) -> None:
    response = client.get(path)

    assert response.status_code == 422
