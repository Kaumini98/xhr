"""Check that a webhook request really comes from Meta.

Meta signs the raw request body with our app secret (HMAC-SHA256) and sends the
result in the X-Hub-Signature-256 header as "sha256=<hex>".
"""

import hashlib
import hmac

PREFIX = "sha256="


def is_valid_signature(body: bytes, header: str | None, secret: str) -> bool:
    """Return True only if `header` is the correct signature of `body` for `secret`."""
    # An empty secret would let anyone make a "valid" signature, so reject everything.
    if not secret or not header or not header.startswith(PREFIX):
        return False
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    # compare_digest takes the same time wherever the first difference is (no timing leak).
    return hmac.compare_digest(expected.encode(), header[len(PREFIX) :].encode())
