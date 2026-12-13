import pytest

from chat_reclamation.claim import InvalidOrderNumberError, claim_message, normalize_order_id


def test_order_number_is_normalized():
    assert normalize_order_id("  ba-2026-000301 ") == "BA-2026-000301"


@pytest.mark.parametrize("raw", ["", "2026-000301", "BA-2026-301", "BA-2026-000301/x"])
def test_malformed_order_number_is_refused(raw):
    with pytest.raises(InvalidOrderNumberError):
        normalize_order_id(raw)


def test_message_has_the_fields_expected_by_the_webhook():
    message = claim_message("BA-2026-000301", "image", 1765540000, "colis abîmé")

    assert len(message["id"]) == 32
    assert {k: v for k, v in message.items() if k != "id"} == {
        "sent_at": 1765540000,
        "order_id": "BA-2026-000301",
        "type": "image",
        "text": "colis abîmé",
    }


def test_voice_note_is_flagged():
    assert claim_message("BA-2026-000301", "audio", 1, voice=True)["voice"] is True


def test_message_ids_are_unique():
    assert (
        claim_message("BA-2026-000301", "text", 1, "a")["id"]
        != claim_message("BA-2026-000301", "text", 1, "a")["id"]
    )
