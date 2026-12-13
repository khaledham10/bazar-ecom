"""Médias : familles de types acceptées, plafond de taille, stockage local par message."""

import re
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

MEGABYTE = 1024 * 1024
MAX_BYTES = 100 * MEGABYTE
"""Limite du webhook (servi en HTTP/2 : pas de plafond Cloud Run à 32 Mo)."""


class MediaKind(StrEnum):
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    DOCUMENT = "document"


MIME_PREFIXES = {MediaKind.IMAGE: "image/", MediaKind.VIDEO: "video/", MediaKind.AUDIO: "audio/"}
"""Le document accepte tout type de fichier."""

MESSAGE_ID = re.compile(r"[0-9a-f]{32}")


class MediaRejectedError(ValueError):
    """Le fichier est vide, trop lourd ou incohérent avec son type de média."""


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


class MediaStore:
    """Copie locale des fichiers envoyés, rangés sous l'identifiant de leur message."""

    def __init__(self, root: Path) -> None:
        self._root = root
        self._root.mkdir(parents=True, exist_ok=True)

    def save(self, message_id: str, content: bytes) -> None:
        self.path(message_id).write_bytes(content)

    def read(self, message_id: str) -> bytes:
        return self.path(message_id).read_bytes()

    def path(self, message_id: str) -> Path:
        if not MESSAGE_ID.fullmatch(message_id):
            raise MediaRejectedError(f"Identifiant de message invalide : {message_id!r}")
        return self._root / message_id

    def delete(self, message_id: str) -> None:
        self.path(message_id).unlink(missing_ok=True)
