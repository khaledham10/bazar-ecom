"""Médias : familles de types acceptées, plafond de taille, lecture depuis Cloud Storage."""

from collections.abc import Iterator
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from google.cloud import storage

MEGABYTE = 1024 * 1024
MAX_BYTES = 100 * MEGABYTE
"""Limite du webhook (servi en HTTP/2 : pas de plafond Cloud Run à 32 Mo)."""
CHUNK_BYTES = MEGABYTE


class MediaKind(StrEnum):
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    DOCUMENT = "document"


MIME_PREFIXES = {MediaKind.IMAGE: "image/", MediaKind.VIDEO: "video/", MediaKind.AUDIO: "audio/"}
"""Le document accepte tout type de fichier."""


class MediaRejectedError(ValueError):
    """Le fichier est vide, trop lourd ou incohérent avec son type de média."""


class MediaUnavailableError(LookupError):
    """Le média n'est pas (ou plus) lisible dans Cloud Storage."""


@dataclass(frozen=True)
class Attachment:
    content: bytes
    mime_type: str
    filename: str


def kind_of(mime_type: str) -> MediaKind:
    for kind, prefix in MIME_PREFIXES.items():
        if mime_type.startswith(prefix):
            return kind
    return MediaKind.DOCUMENT


def check_media(kind: MediaKind, attachment: Attachment) -> None:
    if not attachment.content:
        raise MediaRejectedError("Fichier vide")
    if len(attachment.content) > MAX_BYTES:
        size = len(attachment.content) / MEGABYTE
        raise MediaRejectedError(f"Fichier trop lourd : {size:.1f} Mo, limite 100 Mo")
    prefix = MIME_PREFIXES.get(kind, "")
    if not attachment.mime_type.startswith(prefix):
        raise MediaRejectedError(f"Type {attachment.mime_type!r} refusé pour {kind}")


class MediaReader(Protocol):
    def read(self, gcs_uri: str) -> Iterator[bytes]: ...


class GcsMediaReader:
    """Lit, par morceaux, un média écrit par le webhook (droit de lecture seule sur le bucket)."""

    def __init__(self, client: storage.Client) -> None:
        self._client = client

    def read(self, gcs_uri: str) -> Iterator[bytes]:
        blob = storage.Blob.from_uri(gcs_uri, client=self._client)
        try:
            blob.reload()  # vérifie l'accès avant de commencer la réponse
        except Exception as error:  # NotFound, Forbidden, réseau : même conséquence pour le chat
            raise MediaUnavailableError(f"Média illisible : {gcs_uri}") from error
        return _chunks(blob.open("rb", chunk_size=CHUNK_BYTES))


def _chunks(reader) -> Iterator[bytes]:
    with reader:
        while chunk := reader.read(CHUNK_BYTES):
            yield chunk
