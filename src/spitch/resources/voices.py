from __future__ import annotations

from typing_extensions import Literal

import httpx

from .._types import Headers, NotGiven, FileTypes, not_given
from .._utils import path_template
from .._compat import cached_property
from .._resource import SyncAPIResource, AsyncAPIResource
from .._response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from ..types.voice import Voice, VoiceListResponse, VoiceDeleteResponse
from .._base_client import make_request_options

__all__ = ["VoicesResource", "AsyncVoicesResource"]


def _voice_path(voice_id: str) -> str:
    if not voice_id:
        raise ValueError("Provide a voice ID.")
    return path_template("/v1/voices/{voice_id}", voice_id=voice_id)


def _registration_fields(name: str, transcript: str, consent: bool, language: str | None) -> dict[str, str]:
    if consent is not True:
        raise ValueError("Registering a voice requires the speaker's consent.")
    fields = {"name": name, "transcript": transcript, "consent": "true"}
    if language is not None:
        fields["language"] = language
    return fields


class VoicesResource(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> VoicesResourceWithRawResponse:
        return VoicesResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> VoicesResourceWithStreamingResponse:
        return VoicesResourceWithStreamingResponse(self)

    def list(
        self,
        *,
        extra_headers: Headers | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> VoiceListResponse:
        """List the ready system voices and custom voices available to the current workspace."""
        return self._get(
            "/v1/voices",
            options=make_request_options(extra_headers=extra_headers, timeout=timeout),
            cast_to=VoiceListResponse,
        )

    def retrieve(
        self,
        voice_id: str,
        *,
        extra_headers: Headers | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> Voice:
        """Read metadata for a system voice or a custom voice available to this workspace."""
        return self._get(
            _voice_path(voice_id),
            options=make_request_options(extra_headers=extra_headers, timeout=timeout),
            cast_to=Voice,
        )

    def register(
        self,
        *,
        audio: FileTypes,
        name: str,
        transcript: str,
        consent: Literal[True],
        language: str | None = None,
        extra_headers: Headers | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> Voice:
        """Register a reference recording with its exact transcript and explicit speaker consent."""
        fields = _registration_fields(name, transcript, consent, language)
        options = make_request_options(
            extra_headers={"Content-Type": "multipart/form-data", **(extra_headers or {})}, timeout=timeout
        )
        # Each accepted POST creates a new voice ID, even for the same recording.
        options["max_retries"] = 0
        return self._post("/v1/voices", body=fields, files={"audio": audio}, options=options, cast_to=Voice)

    def delete(
        self,
        voice_id: str,
        *,
        extra_headers: Headers | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> VoiceDeleteResponse:
        """Delete a custom voice owned by the current workspace."""
        return self._delete(
            _voice_path(voice_id),
            options=make_request_options(extra_headers=extra_headers, timeout=timeout),
            cast_to=VoiceDeleteResponse,
        )


class AsyncVoicesResource(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncVoicesResourceWithRawResponse:
        return AsyncVoicesResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncVoicesResourceWithStreamingResponse:
        return AsyncVoicesResourceWithStreamingResponse(self)

    async def list(
        self,
        *,
        extra_headers: Headers | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> VoiceListResponse:
        """List the ready system voices and custom voices available to the current workspace."""
        return await self._get(
            "/v1/voices",
            options=make_request_options(extra_headers=extra_headers, timeout=timeout),
            cast_to=VoiceListResponse,
        )

    async def retrieve(
        self,
        voice_id: str,
        *,
        extra_headers: Headers | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> Voice:
        """Read metadata for a system voice or a custom voice available to this workspace."""
        return await self._get(
            _voice_path(voice_id),
            options=make_request_options(extra_headers=extra_headers, timeout=timeout),
            cast_to=Voice,
        )

    async def register(
        self,
        *,
        audio: FileTypes,
        name: str,
        transcript: str,
        consent: Literal[True],
        language: str | None = None,
        extra_headers: Headers | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> Voice:
        """Register a reference recording with its exact transcript and explicit speaker consent."""
        fields = _registration_fields(name, transcript, consent, language)
        options = make_request_options(
            extra_headers={"Content-Type": "multipart/form-data", **(extra_headers or {})}, timeout=timeout
        )
        # Each accepted POST creates a new voice ID, even for the same recording.
        options["max_retries"] = 0
        return await self._post("/v1/voices", body=fields, files={"audio": audio}, options=options, cast_to=Voice)

    async def delete(
        self,
        voice_id: str,
        *,
        extra_headers: Headers | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> VoiceDeleteResponse:
        """Delete a custom voice owned by the current workspace."""
        return await self._delete(
            _voice_path(voice_id),
            options=make_request_options(extra_headers=extra_headers, timeout=timeout),
            cast_to=VoiceDeleteResponse,
        )


class VoicesResourceWithRawResponse:
    def __init__(self, voices: VoicesResource) -> None:
        self.list = to_raw_response_wrapper(voices.list)
        self.retrieve = to_raw_response_wrapper(voices.retrieve)
        self.register = to_raw_response_wrapper(voices.register)
        self.delete = to_raw_response_wrapper(voices.delete)


class VoicesResourceWithStreamingResponse:
    def __init__(self, voices: VoicesResource) -> None:
        self.list = to_streamed_response_wrapper(voices.list)
        self.retrieve = to_streamed_response_wrapper(voices.retrieve)
        self.register = to_streamed_response_wrapper(voices.register)
        self.delete = to_streamed_response_wrapper(voices.delete)


class AsyncVoicesResourceWithRawResponse:
    def __init__(self, voices: AsyncVoicesResource) -> None:
        self.list = async_to_raw_response_wrapper(voices.list)
        self.retrieve = async_to_raw_response_wrapper(voices.retrieve)
        self.register = async_to_raw_response_wrapper(voices.register)
        self.delete = async_to_raw_response_wrapper(voices.delete)


class AsyncVoicesResourceWithStreamingResponse:
    def __init__(self, voices: AsyncVoicesResource) -> None:
        self.list = async_to_streamed_response_wrapper(voices.list)
        self.retrieve = async_to_streamed_response_wrapper(voices.retrieve)
        self.register = async_to_streamed_response_wrapper(voices.register)
        self.delete = async_to_streamed_response_wrapper(voices.delete)
