from urllib.parse import urlencode

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from app.api_client import ApiError
from app.auth import COOKIE_JETON, COOKIE_SECURE
from app.routers import auth, items, reservations
from app.templating import templates

app = FastAPI(title="GearShare Frontend")
app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.include_router(auth.router)
app.include_router(items.router)
app.include_router(reservations.router)


@app.get("/")
def home() -> RedirectResponse:
    return RedirectResponse(url="/items", status_code=303)


@app.exception_handler(ApiError)
async def api_error_handler(request: Request, exc: ApiError) -> Response:
    if exc.status_code == 401:
        target = "/connexion"
        if request.method == "GET":
            target += "?" + urlencode({"suivant": request.url.path})
        response = RedirectResponse(target, status_code=303)
        response.delete_cookie(
            COOKIE_JETON,
            path="/",
            secure=COOKIE_SECURE,
            httponly=True,
            samesite="lax",
        )
        return response
    message = "Service indisponible." if exc.status_code == 503 else exc.messages()[0]
    return templates.TemplateResponse(
        request=request,
        name="erreur.html",
        context={"message": message},
        status_code=exc.status_code,
    )
