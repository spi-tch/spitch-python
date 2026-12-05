from typing import List, Optional
from typing_extensions import Literal

from .._models import BaseModel

__all__ = ["Voice", "VoiceListResponse", "VoiceDeleteResponse"]


class Voice(BaseModel):
    voice_id: str
    kind: Literal["system", "custom"]
    status: Literal["ready", "deleted"]
    name: str
    language: Optional[str] = None
    created_at: str
    updated_at: str


class VoiceListResponse(BaseModel):
    voices: List[Voice]


class VoiceDeleteResponse(BaseModel):
    deleted: bool
    voice_id: str
