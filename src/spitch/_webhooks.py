import re
import hmac
import time
from typing import Optional

_MAX_SAFE_SECONDS = (1 << 53) - 1


def verify_webhook_signature(
    raw_body: bytes, signature_header: Optional[str], secret: str, *, tolerance_seconds: int = 300
) -> bool:
    """Verify the original HTTP body and Spitch-Signature using the endpoint signing secret.

    Timestamps within tolerance_seconds of the current clock are accepted, including
    the boundary. During rotation a header can contain signatures for both secrets.
    """
    if type(tolerance_seconds) is not int or not 0 <= tolerance_seconds <= _MAX_SAFE_SECONDS:
        raise ValueError("tolerance_seconds must be an integer between 0 and 9007199254740991")
    if not signature_header or not secret:
        return False

    timestamp = None
    signatures: list[str] = []
    for field in signature_header.split(","):
        name, separator, value = field.strip().partition("=")
        if not name or not separator or not value:
            return False
        if name == "t":
            if timestamp is not None or re.fullmatch(r"(?:0|[1-9][0-9]{0,15})", value) is None:
                return False
            timestamp = value
        elif name == "v1":
            if re.fullmatch(r"[0-9a-f]{64}", value) is None:
                return False
            signatures.append(value)

    if timestamp is None or not signatures:
        return False
    seconds = int(timestamp)
    if seconds > _MAX_SAFE_SECONDS or abs(int(time.time()) - seconds) > tolerance_seconds:
        return False
    mac = hmac.new(secret.encode("utf-8"), timestamp.encode("ascii") + b".", "sha256")
    try:
        mac.update(raw_body)
    except TypeError:  # An HTTP framework may have already decoded the input to text.
        return False
    expected = mac.hexdigest()
    return any(hmac.compare_digest(expected, candidate) for candidate in signatures)
