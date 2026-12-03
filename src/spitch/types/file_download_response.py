from typing import Optional
from typing_extensions import TypedDict, NotRequired

__all__ = ["FileDownloadResponse"]


class FileDownloadResponse(TypedDict):
    """A time-limited download link for a ready workspace file."""

    file_id: str
    url: str
    expires_at: str
    """The ISO 8601 timestamp when the signed URL expires."""

    content_type: NotRequired[Optional[str]]
    original_name: NotRequired[Optional[str]]
    size_bytes: NotRequired[Optional[int]]
