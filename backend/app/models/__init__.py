"""Import every model here so Alembic and tests see the full schema."""

from app.models.property import (
    Inspection,
    InspectionStatus,
    InspectionType,
    Media,
    MediaKind,
    MediaStatus,
    Photo,
    Property,
    Room,
    RoomKind,
)
from app.models.user import Role, User

__all__ = [
    "Inspection",
    "InspectionStatus",
    "InspectionType",
    "Media",
    "MediaKind",
    "MediaStatus",
    "Photo",
    "Property",
    "Role",
    "Room",
    "RoomKind",
    "User",
]
