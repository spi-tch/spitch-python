from typing import Optional

from .._models import BaseModel

__all__ = ["AudioSignatureVerification"]


class AudioSignatureVerification(BaseModel):
    """Signed metadata and historical watermark evidence for the supplied audio."""

    generated_by_spitch: bool
    metadata_verified: bool
    """True when Spitch verified its signed container metadata."""

    exact_match: bool
    watermark_detected: bool
    confidence: float
    """Confidence of the legacy watermark detector."""

    request_id: Optional[str] = None
    """Original generation request ID, when available in verified metadata."""
