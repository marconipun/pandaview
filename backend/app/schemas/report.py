from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.models import InspectionType, RoomKind, Severity


class ReportEvidence(BaseModel):
    kind: Literal["photo", "video", "frame"]
    timestamp_s: float | None
    url: str
    thumb_url: str


class ReportFinding(BaseModel):
    item: str
    condition: str
    severity: Severity
    recommended_action: str
    source: Literal["ai", "manual"]
    edited: bool
    evidence: ReportEvidence | None


class ReportRoom(BaseModel):
    id: int | None  # None = the whole property
    name: str
    kind: RoomKind | None
    findings: list[ReportFinding]
    photos: list[ReportEvidence]


class ReportSignature(BaseModel):
    name: str
    signed_at: datetime
    via: Literal["link", "app"]
    image_url: str | None


class ShareLinkOut(BaseModel):
    id: int
    label: str | None
    created_at: datetime
    expires_at: datetime
    revoked_at: datetime | None
    last_opened_at: datetime | None
    open_count: int
    status: Literal["active", "expired", "revoked"]
    signatures: int


class ShareLinkCreated(ShareLinkOut):
    token: str  # shown once; only its hash is stored


class ReportOut(BaseModel):
    id: int
    inspection_id: int
    created_at: datetime
    property_name: str
    address: str
    inspection_type: InspectionType
    started_at: datetime
    completed_at: datetime
    manager_name: str | None
    landlord_name: str | None
    severity_counts: dict[str, int]
    rooms: list[ReportRoom]
    signatures: list[ReportSignature]
    # Only for the manager who owns the property.
    links: list[ShareLinkOut] | None = None
    can_sign: bool = False


class ShareLinkIn(BaseModel):
    label: str | None = Field(default=None, max_length=80)
    days: Literal[7, 30, 90] = 30


class SignIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    accepted: Literal[True]  # "I have read this report"
    # Optional drawn signature: a PNG data URL ("data:image/png;base64,...").
    signature_png: str | None = Field(default=None, max_length=400_000)
