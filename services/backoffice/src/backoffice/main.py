"""Application FastAPI du back-office simulé."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from backoffice.api import actions, customers, orders
from backoffice.services.errors import BusinessRuleError, NotFoundError

app = FastAPI(
    title="Bazar Atlas — back-office",
    description="Back-office e-commerce simulé : consultation des commandes et actions.",
    version="0.1.0",
)

app.include_router(orders.router)
app.include_router(customers.router)
app.include_router(actions.router)


@app.exception_handler(NotFoundError)
def not_found(_request: Request, exc: NotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(BusinessRuleError)
def business_rule(_request: Request, exc: BusinessRuleError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok"}
