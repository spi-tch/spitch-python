from __future__ import annotations

from typing import Any, cast
from pathlib import Path

import httpx
import pytest

from spitch import Spitch, AsyncSpitch, BadRequestError, InternalServerError, PermissionDeniedError
from spitch.types import Voice, VoiceListResponse, VoiceDeleteResponse


def test_voice_lifecycle(client: Spitch, tmp_path: Path) -> None:
    audio = tmp_path / "reference.wav"
    audio.write_bytes(b"test fixture")
    voice = client.voices.register(audio=audio, transcript="Hello", name="Consented test voice", consent=True)
    assert isinstance(voice, Voice)
    assert voice.kind == "custom" and voice.language is None
    assert voice.voice_id in {v.voice_id for v in client.voices.list().voices}
    assert client.voices.retrieve(voice.voice_id) == voice
    result = client.speech.generate(voice=voice.voice_id, text="Hello", format="wav")
    assert result.read().startswith(b"RIFF")
    with client.with_streaming_response.voices.delete(voice.voice_id) as response:
        assert response.parse() == VoiceDeleteResponse(deleted=True, voice_id=voice.voice_id)


async def test_async_voice_lifecycle(async_client: AsyncSpitch) -> None:
    response = await async_client.with_raw_response.voices.register(
        audio=("reference.wav", b"test fixture", "audio/wav"),
        transcript="Hello",
        name="Consented test voice",
        consent=True,
        language="en",
    )
    voice = await response.parse()
    assert isinstance(voice, Voice)
    assert (await async_client.voices.list()).voices == [voice]
    assert (await async_client.voices.retrieve(voice.voice_id)).voice_id == voice.voice_id
    generated = await async_client.speech.generate(voice=voice.voice_id, text="Hello", format="wav")
    assert (await generated.read()).startswith(b"RIFF")
    assert (await async_client.voices.delete(voice.voice_id)).deleted is True


def test_empty_and_missing_voices() -> None:
    def respond(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/v1/voices":
            return httpx.Response(200, json={"voices": []})
        if req.url.path.endswith("/other-workspace"):
            return httpx.Response(403, json={"detail": "Voice does not belong to this owner."})
        assert req.url.raw_path == b"/v1/voices/unavailable%2Fid"
        return httpx.Response(400, json={"detail": "Voice not found or not ready."})

    with Spitch(api_key="test", http_client=httpx.Client(transport=httpx.MockTransport(respond))) as client:
        result = client.voices.list()
        assert isinstance(result, VoiceListResponse)
        assert result.voices == []
        with pytest.raises(BadRequestError):
            client.voices.retrieve("unavailable/id")
        with pytest.raises(PermissionDeniedError):
            client.voices.delete("other-workspace")
        with pytest.raises(ValueError):
            client.voices.delete("")


def test_registration_consent_and_no_replay() -> None:
    requests: list[httpx.Request] = []

    def uncertain(req: httpx.Request) -> httpx.Response:
        requests.append(req)
        return httpx.Response(503, json={"detail": "Unavailable"})

    with Spitch(api_key="test", http_client=httpx.Client(transport=httpx.MockTransport(uncertain))) as client:
        with pytest.raises(ValueError, match="consent"):
            client.voices.register(audio=b"sample", name="test", transcript="Hello", consent=cast(Any, False))
        assert not requests
        with pytest.raises(InternalServerError):
            client.voices.register(audio=b"sample", name="test", transcript="Hello", consent=True)
        assert len(requests) == 1


@pytest.mark.parametrize("language", [None, "yo"])
def test_multipart_reference_and_fields(language: str | None) -> None:
    def respond(req: httpx.Request) -> httpx.Response:
        assert req.method == "POST" and req.url.path == "/v1/voices"
        assert req.headers["Content-Type"].startswith("multipart/form-data; boundary=")
        body = req.read()
        assert b'name="audio"; filename="speaker.wav"\r\nContent-Type: audio/wav\r\n\r\nsample-bytes' in body
        assert b'name="transcript"\r\n\r\n' + "Báwo ni?".encode() in body
        assert b'name="name"\r\n\r\nConsented reference' in body
        assert b'name="consent"\r\n\r\ntrue\r\n' in body
        if language is None:
            assert b'name="language"' not in body
        else:
            assert b'name="language"\r\n\r\nyo\r\n' in body
        return httpx.Response(
            200,
            json={
                "voice_id": "voice_fixture",
                "kind": "custom",
                "status": "ready",
                "name": "Consented reference",
                "language": language,
                "created_at": "2026-11-29T00:00:00Z",
                "updated_at": "2026-11-29T00:00:00Z",
            },
        )

    with Spitch(api_key="test", http_client=httpx.Client(transport=httpx.MockTransport(respond))) as client:
        voice = client.voices.register(
            audio=("speaker.wav", b"sample-bytes", "audio/wav"),
            transcript="Báwo ni?",
            name="Consented reference",
            consent=True,
            language=language,
        )
        assert voice.language == language
