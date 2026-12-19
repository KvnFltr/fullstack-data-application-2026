from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.exceptions import AccesRefuse
from app.models import Item, User
from app.repositories.item import ItemRepository
from app.services.item import ItemService


def test_lecture_items_est_publique(
    client: TestClient,
    client_bob: TestClient,
    item_velo: dict[str, Any],
) -> None:
    for api_client in (client, client_bob):
        assert api_client.get("/items").status_code == 200
        assert api_client.get(f"/items/{item_velo['id']}").status_code == 200


@pytest.mark.parametrize(
    ("identity", "expected_status"),
    [("anonymous", 401), ("owner", 201), ("other", 201)],
)
def test_creation_item_requiert_un_compte_et_utilise_son_identite(
    request: pytest.FixtureRequest,
    alice: User,
    bob: User,
    identity: str,
    expected_status: int,
) -> None:
    client = {
        "anonymous": request.getfixturevalue("client"),
        "owner": request.getfixturevalue("client_alice"),
        "other": request.getfixturevalue("client_bob"),
    }[identity]
    response = client.post(
        "/items",
        json={
            "owner_id": bob.id,
            "titre": "Matériel partagé",
            "tarif_jour": 8.5,
        },
    )

    assert response.status_code == expected_status
    if expected_status == 201:
        expected_owner_id = alice.id if identity == "owner" else bob.id
        assert response.json()["owner_id"] == expected_owner_id


def test_lister_items_filtre_et_limite(
    client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    for title, price, available in (
        ("Tente", 12.0, False),
        ("Vélo bleu", 9.0, True),
    ):
        response = client_alice.post(
            "/items",
            json={
                "titre": title,
                "tarif_jour": price,
                "disponible": available,
            },
        )
        assert response.status_code == 201

    response = client_alice.get(
        "/items", params={"q": "vélo", "disponible": True, "limit": 1}
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["titre"] in {"Vélo de ville", "Vélo bleu"}


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({"titre": "ab", "tarif_jour": 8.5}, "titre"),
        ({"titre": "Vélo", "tarif_jour": 0}, "tarif_jour"),
    ],
)
def test_creation_item_invalide_renvoie_422(
    client_alice: TestClient, payload: dict[str, Any], field: str
) -> None:
    response = client_alice.post("/items", json=payload)

    assert response.status_code == 422
    assert field in [error["loc"][-1] for error in response.json()["detail"]]


def test_identite_de_creation_vient_du_jeton(
    client_alice: TestClient,
    item_velo: dict[str, Any],
    alice: User,
    bob: User,
) -> None:
    response = client_alice.post(
        "/items",
        json={
            "owner_id": bob.id,
            "titre": "Second vélo",
            "tarif_jour": 8.5,
        },
    )

    assert response.status_code == 201
    assert response.json()["owner_id"] == alice.id
    assert response.json()["owner_id"] != bob.id


def test_patch_item_ne_remplace_que_les_champs_fournis(
    client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client_alice.patch(
        f"/items/{item_velo['id']}", json={"titre": "Vélo pliant"}
    )

    assert response.status_code == 200
    assert response.json()["titre"] == "Vélo pliant"
    assert response.json()["description"] == "Trois vitesses"
    assert response.json()["tarif_jour"] == "8.50"
    assert response.json()["owner"] == {
        "id": item_velo["owner"]["id"],
        "display_name": "Alice",
    }
    assert "email" not in response.json()["owner"]
    assert "password_hash" not in response.json()["owner"]


def test_suppression_item_est_visible_a_la_lecture(
    client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    item_id = item_velo["id"]

    response = client_alice.delete(f"/items/{item_id}")

    assert response.status_code == 204
    assert client_alice.get(f"/items/{item_id}").status_code == 404


@pytest.mark.parametrize(
    ("method", "payload"),
    [
        ("put", {"titre": "Vélo remplacé", "tarif_jour": 10}),
        ("patch", {"titre": "Vélo modifié"}),
        ("delete", None),
    ],
)
@pytest.mark.parametrize("identity", ["anonymous", "owner", "other"])
def test_propriete_protege_les_modifications_et_suppressions(
    request: pytest.FixtureRequest,
    item_velo: dict[str, Any],
    method: str,
    payload: dict[str, Any] | None,
    identity: str,
) -> None:
    client = {
        "anonymous": request.getfixturevalue("client"),
        "owner": request.getfixturevalue("client_alice"),
        "other": request.getfixturevalue("client_bob"),
    }[identity]
    response = getattr(client, method)(
        f"/items/{item_velo['id']}", json=payload
    ) if payload is not None else client.delete(f"/items/{item_velo['id']}")

    expected_status = {
        "anonymous": 401,
        "owner": 204 if method == "delete" else 200,
        "other": 403,
    }[identity]
    assert response.status_code == expected_status


@pytest.mark.parametrize("path", ["/items/0", "/items/-1", "/items/abc"])
def test_identifiant_item_invalide_renvoie_422(
    client: TestClient, path: str
) -> None:
    response = client.get(path)

    assert response.status_code == 422


def test_service_refuse_la_suppression_du_materiel_d_un_autre(
    db: Session, alice: User, bob: User
) -> None:
    item = Item(
        owner_id=alice.id,
        titre="Vélo de test",
        tarif_jour=8.5,
    )
    db.add(item)
    db.flush()
    service = ItemService(ItemRepository(db))

    with pytest.raises(AccesRefuse):
        service.delete_item(item.id, current_user_id=bob.id)
