from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from .accounts import ROLES
from .auth import PRIVATE, verify_form_token


def users_router(accounts, require_admin, templates):
    router = APIRouter(prefix="/users")

    def page(request, token, error=None, status=200):
        return templates.TemplateResponse(request, "users.html", {
            "accounts": accounts.list(), "roles": ROLES, "token": token, "error": error,
        }, status_code=status, headers=PRIVATE)

    @router.get("")
    def listing(request: Request, token: str = Depends(require_admin)):
        return page(request, token)

    @router.post("")
    async def create(request: Request, token: str = Depends(require_admin)):
        async with request.form() as form:
            verify_form_token(form.get("token", ""), token)
            arguments = (str(form.get("username", "")), str(form.get("password", "")),
                         str(form.get("role", "")), form.get("can_pdf") == "on")
        try:
            await run_in_threadpool(accounts.create, *arguments)
        except ValueError as exc:
            return await run_in_threadpool(page, request, token, str(exc), 422)
        return RedirectResponse("/users", status_code=303, headers=PRIVATE)

    @router.post("/{user_id}")
    async def update(request: Request, user_id: int, token: str = Depends(require_admin)):
        async with request.form() as form:
            verify_form_token(form.get("token", ""), token)
            arguments = (user_id, str(form.get("role", "")), form.get("can_pdf") == "on",
                         form.get("active") == "on")
        try:
            await run_in_threadpool(accounts.update_access, *arguments)
        except LookupError as exc:
            raise HTTPException(404, "Account non trovato.") from exc
        except ValueError as exc:
            return await run_in_threadpool(page, request, token, str(exc), 422)
        return RedirectResponse("/users", status_code=303, headers=PRIVATE)

    return router
