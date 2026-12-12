"""P0-U1: the X-Hub-Signature-256 check."""

import pytest

from app.channel.signature import is_valid_signature
from tests.whatsapp_payloads import APP_SECRET, sign

BODY = b'{"object": "whatsapp_business_account"}'


def test_P0_U1_valid_signature_accepted() -> None:
    assert is_valid_signature(BODY, sign(BODY), APP_SECRET)


def test_P0_U1_tampered_body_rejected() -> None:
    assert not is_valid_signature(BODY + b" ", sign(BODY), APP_SECRET)


def test_P0_U1_wrong_secret_rejected() -> None:
    assert not is_valid_signature(BODY, sign(BODY, secret="other-secret"), APP_SECRET)


@pytest.mark.parametrize("header", [None, "", "abc", "sha256=", "sha256=zz", "sha256=ü"])
def test_P0_U1_missing_or_malformed_header_rejected(header: str | None) -> None:
    assert not is_valid_signature(BODY, header, APP_SECRET)


def test_P0_U1_empty_secret_rejects_everything() -> None:
    assert not is_valid_signature(BODY, sign(BODY, secret=""), "")
