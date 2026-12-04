from __future__ import annotations

import httpx
import pytest

from spitch import Spitch, AsyncSpitch
from spitch.types import AudioSignatureVerification

UNSIGNED = {
    "generated_by_spitch": False,
    "exact_match": False,
    "metadata_verified": False,
    "watermark_detected": False,
    "confidence": 0.0,
}


def test_verify_upload() -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == "/v1/audio-signatures/verify"
        assert "multipart/form-data; boundary=" in request.headers["Content-Type"]
        assert b'name="content"; filename="recording.wav"' in request.read()
        assert b"audio fixture" in request.read()
        return httpx.Response(
            200, json={**UNSIGNED, "generated_by_spitch": True, "metadata_verified": True, "request_id": "demo"}
        )

    with Spitch(api_key="demo", http_client=httpx.Client(transport=httpx.MockTransport(respond))) as client:
        result = client.speech.verify(content=("recording.wav", b"audio fixture", "audio/wav"))
        assert isinstance(result, AudioSignatureVerification)
        assert result.metadata_verified and result.request_id == "demo"
        with pytest.raises(ValueError, match="exactly one"):
            client.speech.verify()
        with pytest.raises(ValueError, match="exactly one"):
            client.speech.verify(content=b"audio", url="https://example.org/audio.wav")


async def test_verify_url() -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == "/v1/audio-signatures/verify"
        assert b'name="url"' in request.read()
        assert b"https://example.org/audio.wav" in request.read()
        assert b'name="content"' not in request.read()
        return httpx.Response(200, json=UNSIGNED)

    async with AsyncSpitch(
        api_key="demo", http_client=httpx.AsyncClient(transport=httpx.MockTransport(respond))
    ) as client:
        result = await client.speech.verify(url="https://example.org/audio.wav")
        assert isinstance(result, AudioSignatureVerification)
        assert not result.metadata_verified and result.request_id is None
