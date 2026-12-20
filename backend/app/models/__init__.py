"""Import every model here so Alembic and tests see the full schema."""

from app.models.property import Inspection, InspectionStatus, InspectionType, Property, Room, RoomKind
from app.models.user import Role, User

__all__ = ["Inspection", "InspectionStatus", "InspectionType", "Property", "Role", "Room", "RoomKind", "User"]
