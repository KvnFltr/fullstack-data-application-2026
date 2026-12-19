from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse

from app.api_client import ApiError, api_client
from app.auth import AccessToken
from app.routers.items import item_detail

router = APIRouter()


@router.post("/items/{item_id}/reservations")
def create_reservation(
    request: Request,
    item_id: int,
    token: AccessToken,
    date_debut: str = Form(...),
    date_fin: str = Form(...),
):
    values = {"date_debut": date_debut, "date_fin": date_fin}
    try:
        api_client.create_reservation(
            {
                "item_id": item_id,
                "date_debut": date_debut,
                "date_fin": date_fin,
            },
            token,
        )
    except ApiError as exc:
        if exc.status_code not in (409, 422):
            raise
        return item_detail(
            request,
            item_id,
            token,
            errors=exc.messages(),
            reservation_values=values,
            status_code=exc.status_code,
        )
    return RedirectResponse(
        f"/items/{item_id}?confirmation=Réservation créée.",
        status_code=303,
    )


@router.post("/reservations/{reservation_id}")
def cancel_reservation(
    request: Request,
    token: AccessToken,
    reservation_id: int,
    item_id: int = Form(...),
    statut: str = Form(...),
):
    try:
        api_client.cancel_reservation(reservation_id, token)
    except ApiError as exc:
        if exc.status_code not in (403, 404, 409, 422):
            raise
        return item_detail(
            request,
            item_id,
            token,
            errors=exc.messages(),
            status_code=exc.status_code,
        )
    return RedirectResponse(f"/items/{item_id}", status_code=303)


@router.post("/reservations/{reservation_id}/terminer")
def complete_reservation(
    request: Request,
    token: AccessToken,
    reservation_id: int,
    item_id: int = Form(...),
):
    try:
        api_client.complete_reservation(reservation_id, token)
    except ApiError as exc:
        if exc.status_code not in (403, 404, 409, 422):
            raise
        return item_detail(
            request,
            item_id,
            token,
            errors=exc.messages(),
            status_code=exc.status_code,
        )
    return RedirectResponse(f"/items/{item_id}", status_code=303)


@router.post("/reservations/{reservation_id}/avis")
def create_review(
    request: Request,
    token: AccessToken,
    reservation_id: int,
    item_id: int = Form(...),
    note: int = Form(...),
    commentaire: str = Form(""),
):
    try:
        api_client.create_review(
            reservation_id,
            {"note": note, "commentaire": commentaire or None},
            token,
        )
    except ApiError as exc:
        if exc.status_code not in (403, 404, 409, 422):
            raise
        return item_detail(
            request,
            item_id,
            token,
            errors=exc.messages(),
            status_code=exc.status_code,
        )
    return RedirectResponse(f"/items/{item_id}", status_code=303)
