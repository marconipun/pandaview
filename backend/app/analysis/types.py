"""The contract between the pipeline and any analysis provider (mock today, a vision model later).

Everything a provider returns is parsed into these models, so a malformed answer fails the job
with a clear error instead of putting bad data in the database.
"""

from dataclasses import dataclass, field
from typing import Protocol

from pydantic import BaseModel, Field

from app.models import RoomKind, Severity


@dataclass
class RoomRef:
    """A place a photo can belong to. id None = the property in general (outside, entrance...)."""

    id: int | None
    name: str
    kind: RoomKind
    reference_images: list[bytes] = field(default_factory=list)  # the room's reference photos (thumbnails)
    reference_key: str = ""  # changes when the reference photos change (part of the cache key)


class Allocation(BaseModel):
    room_id: int | None
    confidence: float = Field(ge=0, le=1)


class FindingDraft(BaseModel):
    item: str = Field(min_length=1, max_length=120)
    condition: str = Field(min_length=1, max_length=500)
    severity: Severity
    recommended_action: str = Field(min_length=1, max_length=500)
    confidence: float = Field(ge=0, le=1)


class FindingList(BaseModel):
    findings: list[FindingDraft] = Field(max_length=10)


class AnalysisProvider(Protocol):
    name: str  # e.g. "mock", "gemini"
    model: str  # e.g. "mock-v1", "gemini-2.0-flash"
    prompt_version: str  # bump when prompts or rules change, so cached answers are not reused

    def allocate(self, image: bytes, rooms: list[RoomRef]) -> Allocation:
        """Which room (or the property in general) does this photo show, and how sure are we?"""
        ...

    def find_issues(self, image: bytes, room: RoomRef | None) -> list[FindingDraft]:
        """Issues visible in this photo of the given room."""
        ...
