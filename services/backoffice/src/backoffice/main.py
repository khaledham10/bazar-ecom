from fastapi import FastAPI

from backoffice.api import router

app = FastAPI(
    title="Bazar Atlas — back-office",
    description="Back-office e-commerce fictif : commandes, colis, factures, remboursements.",
    version="0.1.0",
)
app.include_router(router)


@app.get("/health", tags=["technique"])
def health() -> dict[str, str]:
    return {"statut": "ok"}
