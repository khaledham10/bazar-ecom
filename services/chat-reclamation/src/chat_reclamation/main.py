"""Application FastAPI : page de chat et API de la plateforme de réclamation."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Any

import httpx2
from fastapi import Depends, FastAPI, File, Form, Query, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from google.cloud import firestore, storage
from pydantic import BaseModel, Field

from chat_reclamation.backoffice_client import (
    BackofficeClient,
    BackofficeUnavailableError,
    Customer,
    OrderSummary,
)
from chat_reclamation.claim import InvalidOrderNumberError
from chat_reclamation.config import Settings
from chat_reclamation.media import (
    Attachment,
    GcsMediaReader,
    MediaKind,
    MediaRejectedError,
    MediaUnavailableError,
)
from chat_reclamation.secret import load_shared_secret
from chat_reclamation.service import (
    ChatService,
    ClaimNotFoundError,
    MediaResendError,
    MediaUpload,
    MessageNotFoundError,
    OrderNotFoundError,
)
from chat_reclamation.store import Claim, FirestoreStore, StoredMessage
from chat_reclamation.webhook_client import WebhookClient

STATIC_DIR = Path(__file__).parent / "static"


class ClaimIn(BaseModel):
    order_id: str = Field(min_length=1, max_length=40)


class TextIn(BaseModel):
    text: str = Field(min_length=1, max_length=4096)


class CustomerOut(BaseModel):
    id: int
    full_name: str
    city: str

    @classmethod
    def build(cls, customer: Customer) -> "CustomerOut":
        return cls(id=customer.id, full_name=customer.full_name, city=customer.city)


class MessageOut(BaseModel):
    id: str
    type: str
    sent_at: int
    content: dict[str, Any]
    is_accepted: bool | None
    status_detail: str
    filename: str | None
    media_url: str | None

    @classmethod
    def build(cls, message: StoredMessage) -> "MessageOut":
        return cls(
            id=message.id,
            type=message.content["type"],
            sent_at=message.sent_at,
            content=message.content,
            is_accepted=message.is_accepted,
            status_detail=message.status_detail,
            filename=message.filename,
            media_url=_media_url(message) if message.gcs_uri else None,
        )


def _media_url(message: StoredMessage) -> str:
    return f"/api/claims/{message.order_id}/messages/{message.id}/media"


def build_service(
    settings: Settings, webhook_http: httpx2.Client, backoffice_http: httpx2.Client
) -> ChatService:
    secret = load_shared_secret(settings, webhook_http)
    return ChatService(
        store=FirestoreStore(firestore.Client(project=settings.gcp_project)),
        media=GcsMediaReader(storage.Client(project=settings.gcp_project)),
        sender=WebhookClient(settings.webhook_url, secret, webhook_http),
        orders=BackofficeClient(settings.backoffice_url, backoffice_http),
    )


def create_app(service: ChatService | None = None) -> FastAPI:
    """Sans argument : configuration réelle au démarrage. Les tests injectent le service."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if service is not None:
            app.state.service = service
            yield
            return
        settings = Settings()
        with (
            httpx2.Client(timeout=settings.webhook_timeout_seconds, http2=True) as webhook_http,
            httpx2.Client(timeout=settings.backoffice_timeout_seconds) as backoffice_http,
        ):
            app.state.service = build_service(settings, webhook_http, backoffice_http)
            yield

    app = FastAPI(title="Chat de réclamation", lifespan=lifespan)
    _register_errors(app)
    _register_routes(app)
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    return app


def get_service(request: Request) -> ChatService:
    return request.app.state.service


ServiceDep = Annotated[ChatService, Depends(get_service)]


def _register_routes(app: FastAPI) -> None:
    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/claims")
    def list_claims(service: ServiceDep) -> list[Claim]:
        return service.claims()

    @app.post("/api/claims", status_code=201)
    def open_claim(payload: ClaimIn, service: ServiceDep) -> Claim:
        return service.open_claim(payload.order_id)

    @app.get("/api/claims/{order_id}/messages")
    def list_messages(order_id: str, service: ServiceDep) -> list[MessageOut]:
        return [MessageOut.build(message) for message in service.messages(order_id)]

    @app.delete("/api/claims/{order_id}/messages", status_code=204)
    def clear_claim(order_id: str, service: ServiceDep) -> None:
        service.clear(order_id)

    @app.post("/api/claims/{order_id}/messages/text", status_code=201)
    def send_text(order_id: str, payload: TextIn, service: ServiceDep) -> MessageOut:
        return MessageOut.build(service.send_text(order_id, payload.text))

    @app.post("/api/claims/{order_id}/messages/media", status_code=201)
    async def send_media(
        order_id: str,
        service: ServiceDep,
        kind: Annotated[MediaKind, Form()],
        file: Annotated[UploadFile, File()],
        caption: Annotated[str | None, Form()] = None,
        is_voice: Annotated[bool, Form()] = False,
    ) -> MessageOut:
        attachment = Attachment(
            content=await file.read(),
            mime_type=file.content_type or "application/octet-stream",
            filename=file.filename or "fichier",
        )
        upload = MediaUpload(kind, attachment, caption or None, is_voice)
        return MessageOut.build(service.send_media(order_id, upload))

    @app.post("/api/claims/{order_id}/messages/{message_id}/resend")
    def resend(order_id: str, message_id: str, service: ServiceDep) -> MessageOut:
        return MessageOut.build(service.resend(order_id, message_id))

    @app.get("/api/claims/{order_id}/messages/{message_id}/media")
    def media(order_id: str, message_id: str, service: ServiceDep) -> StreamingResponse:
        chunks, mime_type = service.media(order_id, message_id)
        return StreamingResponse(chunks, media_type=mime_type)

    @app.get("/api/backoffice/customers")
    def search_customers(
        service: ServiceDep,
        first_name: Annotated[str, Query(min_length=1)],
        last_name: Annotated[str, Query(min_length=1)],
    ) -> list[CustomerOut]:
        return [CustomerOut.build(c) for c in service.find_customers(first_name, last_name)]

    @app.get("/api/backoffice/customers/{customer_id}/orders")
    def customer_orders(customer_id: int, service: ServiceDep) -> list[OrderSummary]:
        return service.customer_orders(customer_id)


def _register_errors(app: FastAPI) -> None:
    status_by_error: dict[type[Exception], int] = {
        InvalidOrderNumberError: 422,
        MediaRejectedError: 422,
        MediaResendError: 422,
        MediaUnavailableError: 404,
        OrderNotFoundError: 404,
        ClaimNotFoundError: 404,
        MessageNotFoundError: 404,
        BackofficeUnavailableError: 502,
    }
    for error_type, status_code in status_by_error.items():
        app.add_exception_handler(error_type, _handler(status_code))


def _handler(status_code: int):
    def handle(_request: Request, error: Exception) -> JSONResponse:
        return JSONResponse(status_code=status_code, content={"detail": str(error)})

    return handle


app = create_app()
