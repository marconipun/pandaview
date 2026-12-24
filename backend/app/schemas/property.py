from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints

from app.models import (
    FindingSource,
    FindingStatus,
    InspectionStatus,
    InspectionType,
    JobStatus,
    MediaKind,
    RoomKind,
    RoomSource,
    Severity,
)


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- People ----------
class PersonOut(ORMModel):
    id: int
    name: str
    email: str


# ---------- Photos ----------
class PhotoOut(BaseModel):
    id: int
    room_id: int | None
    width: int
    height: int
    is_cover: bool
    created_at: datetime
    # Short-lived signed links; fetch fresh ones by reloading the property.
    url: str
    thumb_url: str


# ---------- Inspection media (evidence) ----------
class MediaOut(BaseModel):
    id: int
    kind: MediaKind
    room_id: int | None
    width: int | None
    height: int | None
    duration_s: float | None
    size_bytes: int
    content_type: str
    original_name: str | None
    created_at: datetime
    url: str
    thumb_url: str
    room_source: RoomSource | None
    room_confidence: float | None
    parent_video_id: int | None
    timestamp_s: float | None
    analysed: bool


class AnalysisJobOut(ORMModel):
    id: int
    status: JobStatus
    step: str | None
    progress: int
    provider: str
    error: str | None
    attempts: int
    summary: str | None
    created_at: datetime
    finished_at: datetime | None


class FindingOut(ORMModel):
    id: int
    room_id: int | None
    item: str
    condition: str
    severity: Severity
    recommended_action: str
    source: FindingSource
    # True once a manager has changed it (edited_by is set).
    edited: Annotated[bool, BeforeValidator(lambda v: v is not None), Field(validation_alias="edited_by")]
    status: FindingStatus
    confidence: float | None
    evidence_media_id: int | None
    evidence_timestamp_s: float | None
    created_at: datetime
    updated_at: datetime
    quote_request_id: int | None = None  # set on completed inspections that have one (M8)


Text120 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Text500 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class FindingIn(BaseModel):
    """A finding as the manager writes it, new or edited."""

    room_id: int | None = None  # None = the whole property
    item: Text120
    condition: Text500
    severity: Severity
    recommended_action: Text500
    evidence_media_id: int | None = None


class UploadStart(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    size: int = Field(gt=0)
    content_type: str = Field(default="", max_length=100)
    room_id: int | None = None


class UploadSession(BaseModel):
    media_id: int
    kind: MediaKind
    chunk_size: int
    chunk_count: int


class MediaUpdate(BaseModel):
    room_id: int | None  # None = the whole property (not one room)


class RoomAssignment(BaseModel):
    """Correct or confirm several photos/frames at once."""

    media_ids: list[int] = Field(min_length=1, max_length=1000)
    room_id: int | None = None  # None = the whole property
    confirm: bool = False  # True = keep each item's current room and mark it as checked


class UploadLimits(BaseModel):
    max_photo_mb: int
    max_video_mb: int
    max_video_seconds: int


# ---------- Rooms ----------
class RoomIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    kind: RoomKind = RoomKind.other


class RoomUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    kind: RoomKind | None = None


class RoomOut(ORMModel):
    id: int
    property_id: int
    name: str
    kind: RoomKind
    sort_order: int


class RoomOrder(BaseModel):
    room_ids: list[int]


# ---------- Inspections ----------
class InspectionIn(BaseModel):
    type: InspectionType


class InspectionUpdate(BaseModel):
    status: InspectionStatus


class InspectionOut(ORMModel):
    id: int
    property_id: int
    type: InspectionType
    status: InspectionStatus
    created_at: datetime
    updated_at: datetime


class InspectionDetail(InspectionOut):
    property: "PropertySummary"
    rooms: list[RoomOut]
    media: list[MediaOut]
    limits: UploadLimits
    analysis: AnalysisJobOut | None  # the latest job
    findings: list[FindingOut]
    unanalysed: int  # photos/videos added since the last analysis


# ---------- Properties ----------
class PropertyIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    address: str = Field(min_length=1, max_length=300)
    landlord_id: int | None = None
    # None = add the starter rooms; [] = no rooms; a list = exactly these rooms.
    rooms: list[RoomIn] | None = None


class PropertyUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    address: str | None = Field(default=None, min_length=1, max_length=300)
    landlord_id: int | None = None
    clear_landlord: bool = False


class PropertySummary(ORMModel):
    id: int
    name: str
    address: str


class PropertyListItem(PropertySummary):
    room_count: int
    photo_count: int
    cover: PhotoOut | None
    landlord: PersonOut | None
    latest_inspection: InspectionOut | None
    open_inspections: int


class PropertyDetail(PropertySummary):
    manager: PersonOut
    landlord: PersonOut | None
    rooms: list[RoomOut]
    photos: list[PhotoOut]
    cover: PhotoOut | None
    inspections: list[InspectionOut]
    created_at: datetime


class DashboardStats(BaseModel):
    properties: int = 0
    open_inspections: int = 0
    findings_to_review: int = 0
    quotes_waiting: int = 0
    reports_to_sign: int = 0
    quote_requests: int = 0
    quotes_sent: int = 0


InspectionDetail.model_rebuild()
