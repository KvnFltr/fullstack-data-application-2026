from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import COOKIE_JETON, COOKIE_SECURE
from app.templating import templates

router = APIRouter()


def chemin_local(cible: str | None) -> str:
    if (
        cible
        and cible.startswith("/")
        and not cible.startswith(("//", "/\\"))
        and "\\" not in cible
    ):
        return cible
    return "/items"


@router.get("/connexion", response_class=HTMLResponse)
def connexion_page(
    request: Request,
    suivant: str | None = None,
    inscription: str | None = None,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="auth/connexion.html",
        context={"suivant": suivant, "inscription": inscription == "ok"},
    )


@router.post("/connexion")
def connexion(
    request: Request,
    email: Annotated[str, Form()],
    password: Annotated[str, Form()],
    suivant: Annotated[str | None, Form()] = None,
) -> Response:
    try:
        token = api_client.login(email, password)
    except ApiError as exc:
        if exc.status_code != 401:
            raise
        return templates.TemplateResponse(
            request=request,
            name="auth/connexion.html",
            context={
                "erreur": "Email ou mot de passe incorrect.",
                "saisie": {"email": email},
                "suivant": suivant,
            },
            status_code=401,
        )
    response = RedirectResponse(chemin_local(suivant), status_code=303)
    response.set_cookie(
        COOKIE_JETON,
        token["access_token"],
        max_age=token["expires_in"],
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        path="/",
    )
    return response


@router.get("/inscription", response_class=HTMLResponse)
def inscription_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="auth/inscription.html",
        context={"erreurs": [], "saisie": {}},
    )


@router.post("/inscription", response_class=HTMLResponse)
def inscription(
    request: Request,
    email: Annotated[str, Form()],
    password: Annotated[str, Form()],
    display_name: Annotated[str, Form()],
) -> Response:
    try:
        api_client.register(email, password, display_name)
    except ApiError as exc:
        if exc.status_code not in (409, 422):
            raise
        return templates.TemplateResponse(
            request=request,
            name="auth/inscription.html",
            context={
                "erreurs": exc.messages(),
                "saisie": {"email": email, "display_name": display_name},
            },
            status_code=exc.status_code,
        )
    return RedirectResponse("/connexion?inscription=ok", status_code=303)


@router.post("/deconnexion")
def deconnexion() -> Response:
    response = RedirectResponse("/items", status_code=303)
    response.delete_cookie(
        COOKIE_JETON,
        path="/",
        secure=COOKIE_SECURE,
        httponly=True,
        samesite="lax",
    )
    return response
