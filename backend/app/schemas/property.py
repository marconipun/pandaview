from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import InspectionStatus, InspectionType, RoomKind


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
