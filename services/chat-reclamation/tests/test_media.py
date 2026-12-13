import pytest

from chat_reclamation.media import (
    MAX_BYTES,
    Attachment,
    MediaKind,
    MediaRejectedError,
    MediaStore,
    check_media,
    kind_of,
)


@pytest.mark.parametrize(
    ("mime_type", "kind"),
    [
        ("image/jpeg", MediaKind.IMAGE),
        ("video/quicktime", MediaKind.VIDEO),
        ("audio/webm;codecs=opus", MediaKind.AUDIO),
        ("application/pdf", MediaKind.DOCUMENT),
    ],
)
def test_kind_is_inferred_from_mime_type(mime_type, kind):
    assert kind_of(mime_type) == kind


def test_too_heavy_file_is_refused():
    video = Attachment(b"x" * (MAX_BYTES + 1), "video/mp4", "clip.mp4")

    with pytest.raises(MediaRejectedError, match="trop lourd"):
        check_media(MediaKind.VIDEO, video)


def test_file_must_match_its_kind():
    with pytest.raises(MediaRejectedError, match="refusé"):
        check_media(MediaKind.IMAGE, Attachment(b"pdf", "application/pdf", "a.pdf"))


def test_empty_file_is_refused():
    with pytest.raises(MediaRejectedError, match="vide"):
        check_media(MediaKind.DOCUMENT, Attachment(b"", "application/pdf", "a.pdf"))


def test_store_rejects_unsafe_ids(tmp_path):
    with pytest.raises(MediaRejectedError):
        MediaStore(tmp_path).path("../chat.db")
