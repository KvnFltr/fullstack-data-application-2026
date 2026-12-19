import os
from typing import Any

import httpx


class ApiError(Exception):
    def __init__(self, status_code: int, detail: Any):
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"API error {status_code}: {detail}")

    def messages(self) -> list[str]:
        if isinstance(self.detail, str):
            return [self.detail]
        if isinstance(self.detail, list):
            return [
                f"{error.get('loc', ['champ'])[-1]} : {error.get('msg', 'valeur invalide')}"
                for error in self.detail
                if isinstance(error, dict)
            ]
        return ["Une erreur est survenue."]


class ApiClient:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    def _request(
        self, method: str, path: str, *, token: str | None = None, **kwargs: Any
    ) -> Any:
        headers = dict(kwargs.pop("headers", {}))
        if token is not None:
            headers["Authorization"] = f"Bearer {token}"
        try:
            response = httpx.request(
                method,
                f"{self.base_url}{path}",
                timeout=5,
                headers=headers,
                **kwargs,
            )
        except httpx.HTTPError as exc:
            raise ApiError(503, "Le backend est indisponible.") from exc
        if response.is_error:
            try:
                detail = response.json().get("detail", "Erreur du backend.")
            except ValueError:
                detail = "Erreur du backend."
            raise ApiError(response.status_code, detail)
        if response.status_code == 204:
            return None
        return response.json()

    def login(self, email: str, password: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/auth/login",
            data={"username": email, "password": password},
        )

    def register(
        self, email: str, password: str, display_name: str
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/auth/register",
            json={
                "email": email,
                "password": password,
                "display_name": display_name,
            },
        )

    def list_items(self) -> list[dict[str, Any]]:
        return self._request("GET", "/items")

    def get_item(self, item_id: int) -> dict[str, Any]:
        return self._request("GET", f"/items/{item_id}")

    def get_current_user(self, token: str) -> dict[str, Any]:
        return self._request("GET", "/auth/me", token=token)

    def create_item(
        self, data: dict[str, Any], token: str | None
    ) -> dict[str, Any]:
        return self._request("POST", "/items", token=token, json=data)

    def list_reservations(
        self, item_id: int, token: str | None
    ) -> list[dict[str, Any]]:
        return self._request(
            "GET",
            "/reservations",
            token=token,
            params={"item_id": item_id},
        )

    def create_reservation(
        self, data: dict[str, Any], token: str | None
    ) -> dict[str, Any]:
        return self._request("POST", "/reservations", token=token, json=data)

    def cancel_reservation(
        self, reservation_id: int, token: str | None
    ) -> dict[str, Any]:
        return self._request(
            "PATCH",
            f"/reservations/{reservation_id}",
            token=token,
            json={"statut": "annulee"},
        )

    def complete_reservation(
        self, reservation_id: int, token: str | None
    ) -> dict[str, Any]:
        return self._request(
            "PATCH",
            f"/reservations/{reservation_id}",
            token=token,
            json={"statut": "terminee"},
        )

    def create_review(
        self,
        reservation_id: int,
        data: dict[str, Any],
        token: str | None,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/reservations/{reservation_id}/avis",
            token=token,
            json=data,
        )


api_client = ApiClient(os.environ["API_BASE_URL"])
