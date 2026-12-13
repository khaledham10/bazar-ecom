"""Conversion des messages vers et depuis un document Firestore."""

from datetime import UTC, datetime

from chat_reclamation.store import (
    RETENTION,
    Delivery,
    StoredMessage,
    apply_delivery,
    from_document,
    to_document,
)

NOW = datetime(2026, 12, 13, 10, 0, tzinfo=UTC)
PHOTO = StoredMessage(
    id="7e0beaf20c50405e99cd07b6a45d951e",
    order_id="BA-2026-000301",
    sent_at=1765540000000,
    content={"type": "image", "text": "abîmé"},
    is_accepted=True,
    status_detail="accepté (200)",
    mime_type="image/jpeg",
    filename="photo.jpg",
    gcs_uri="gs://demo-chat-media/BA-2026-000301/7e0b.jpg",
)


def test_message_round_trips_through_a_document():
    document = to_document(PHOTO, NOW)

    assert "id" not in document
    assert from_document(PHOTO.id, document) == PHOTO


def test_message_expires_after_one_year():
    assert to_document(PHOTO, NOW)["expire_at"] == NOW + RETENTION
    assert RETENTION.days == 365


def test_text_resend_keeps_the_known_link():
    resent = apply_delivery(PHOTO, Delivery(is_accepted=True, detail="accepté (200)"))

    assert resent.gcs_uri == PHOTO.gcs_uri
