"""Scénarios de la spec `plateforme-chat`, au niveau des cas d'usage."""

import pytest
from chat_doubles import (
    CUSTOMER,
    ORDER_ID,
    OTHER_ORDER_ID,
    FakeBackoffice,
    make_service,
)

from chat_reclamation.backoffice_client import BackofficeUnavailableError
from chat_reclamation.claim import InvalidOrderNumberError
from chat_reclamation.media import Attachment, MediaKind, MediaRejectedError, MediaUnavailableError
from chat_reclamation.service import (
    ClaimNotFoundError,
    MediaResendError,
    MediaUpload,
    OrderNotFoundError,
)
from chat_reclamation.webhook_client import DeliveryResult

PHOTO = MediaUpload(MediaKind.IMAGE, Attachment(b"jpeg", "image/jpeg", "photo.jpg"), "abîmé")
VIDEO = MediaUpload(MediaKind.VIDEO, Attachment(b"mp4", "video/mp4", "clip.mp4"))


def test_known_order_opens_a_claim(service):
    claim = service.open_claim("ba-2026-000301")

    assert (claim.order_id, claim.customer_name) == (ORDER_ID, "Yasmine Benali")
    assert service.messages(ORDER_ID) == []


def test_unknown_order_opens_nothing(service):
    with pytest.raises(OrderNotFoundError):
        service.open_claim("BA-2026-999999")

    assert service.claims() == []


def test_malformed_order_is_refused(service):
    with pytest.raises(InvalidOrderNumberError):
        service.open_claim("commande 301")


def test_customer_without_order_number_picks_one_of_their_orders(service):
    [customer] = service.find_customers(" Yasmine ", "Benali")
    orders = service.customer_orders(customer.id)

    claim = service.open_claim(orders[1].number)

    assert customer == CUSTOMER
    assert claim.order_id == OTHER_ORDER_ID


def test_unknown_customer_finds_nothing(service):
    assert service.find_customers("Personne", "Inconnu") == []


def test_unreachable_backoffice_opens_nothing(store, sender):
    service = make_service(store, sender, FakeBackoffice(is_down=True))

    with pytest.raises(BackofficeUnavailableError):
        service.open_claim(ORDER_ID)

    assert service.claims() == []


def test_reopening_an_order_keeps_its_conversation(service):
    service.open_claim(ORDER_ID)
    service.send_text(ORDER_ID, "bonjour")

    service.open_claim(ORDER_ID)

    assert len(service.claims()) == 1
    assert len(service.messages(ORDER_ID)) == 1


def test_photo_with_caption_is_sent_with_its_order(service, sender):
    service.open_claim(ORDER_ID)

    message = service.send_media(ORDER_ID, PHOTO)

    assert sender.last_message["order_id"] == ORDER_ID
    assert sender.last_message["text"] == "abîmé"
    assert sender.last_attachment.content == b"jpeg"
    assert (message.is_accepted, message.status_detail) == (True, "accepté (200)")


def test_video_then_image_are_two_messages_in_order(service, sender):
    service.open_claim(ORDER_ID)

    service.send_media(ORDER_ID, VIDEO)
    service.send_media(ORDER_ID, PHOTO)

    assert [m["type"] for m, _ in sender.sent] == ["video", "image"]
    assert [m.content["type"] for m in service.messages(ORDER_ID)] == ["video", "image"]


def test_voice_note_is_flagged(service, sender):
    service.open_claim(ORDER_ID)
    voice = Attachment(b"opus", "audio/webm", "vocal.webm")

    service.send_media(ORDER_ID, MediaUpload(MediaKind.AUDIO, voice, is_voice=True))

    assert sender.last_message["voice"] is True


def test_too_heavy_file_is_not_sent(service, sender):
    service.open_claim(ORDER_ID)
    heavy = Attachment(b"x" * (101 * 1024 * 1024), "video/mp4", "big.mp4")

    with pytest.raises(MediaRejectedError):
        service.send_media(ORDER_ID, MediaUpload(MediaKind.VIDEO, heavy))

    assert sender.sent == []


def test_text_resent_after_a_server_error_stays_a_single_accepted_message(service, sender):
    service.open_claim(ORDER_ID)
    sender.result = DeliveryResult(is_accepted=False, detail="erreur du webhook (500)")
    first = service.send_text(ORDER_ID, "colis abîmé")
    sender.result = DeliveryResult(is_accepted=True, detail="accepté (200)")

    resent = service.resend(ORDER_ID, first.id)

    assert sender.sent[0] == sender.sent[1]
    assert resent.is_accepted is True
    assert len(service.messages(ORDER_ID)) == 1


def test_accepted_photo_is_shown_from_its_link(service):
    service.open_claim(ORDER_ID)
    sent = service.send_media(ORDER_ID, PHOTO)

    chunks, mime_type = service.media(ORDER_ID, sent.id)

    assert sent.gcs_uri == f"gs://demo-chat-media/{ORDER_ID}/{sent.id}"
    assert (b"".join(chunks), mime_type) == (b"jpeg", "image/jpeg")


def test_refused_photo_has_no_link_and_must_be_attached_again(service, sender):
    service.open_claim(ORDER_ID)
    sender.result = DeliveryResult(is_accepted=False, detail="erreur du webhook (500)")

    refused = service.send_media(ORDER_ID, PHOTO)

    assert refused.gcs_uri is None
    with pytest.raises(MediaResendError):
        service.resend(ORDER_ID, refused.id)
    with pytest.raises(MediaUnavailableError):
        service.media(ORDER_ID, refused.id)


def test_claims_and_media_survive_a_restart(service, store, sender):
    service.open_claim(ORDER_ID)
    sent = service.send_media(ORDER_ID, PHOTO)

    restarted = make_service(store, sender)

    [message] = restarted.messages(ORDER_ID)
    chunks, _ = restarted.media(ORDER_ID, sent.id)
    assert message.content == sent.content
    assert b"".join(chunks) == b"jpeg"


def test_clearing_empties_one_claim_and_keeps_files_in_storage(service, sender):
    service.open_claim(ORDER_ID)
    service.open_claim(OTHER_ORDER_ID)
    cleared = service.send_media(ORDER_ID, PHOTO)
    service.send_media(OTHER_ORDER_ID, PHOTO)

    service.clear(ORDER_ID)

    assert service.messages(ORDER_ID) == []
    assert len(service.messages(OTHER_ORDER_ID)) == 1
    assert cleared.gcs_uri in sender.objects


def test_sending_without_a_claim_is_refused(service):
    with pytest.raises(ClaimNotFoundError):
        service.send_text(ORDER_ID, "bonjour")
