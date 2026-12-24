"""Import every model here so Alembic and tests see the full schema."""

from app.models.property import (
    AnalysisCache,
    AnalysisJob,
    Finding,
    FindingSource,
    FindingStatus,
    JobStatus,
    RoomSource,
    Severity,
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
from app.models.people import Invite, ManagerPerson
from app.models.quote import Quote, QuoteInvite, QuoteMessage, QuoteRequest
from app.models.report import Report, ShareLink, Signature
from app.models.user import Role, User

__all__ = [
    "AnalysisCache",
    "AnalysisJob",
    "Finding",
    "FindingSource",
    "FindingStatus",
    "JobStatus",
    "RoomSource",
    "Severity",
    "Inspection",
    "Invite",
    "InspectionStatus",
    "InspectionType",
    "ManagerPerson",
    "Media",
    "MediaKind",
    "MediaStatus",
    "Photo",
    "Property",
    "Quote",
    "QuoteInvite",
    "QuoteMessage",
    "QuoteRequest",
    "Report",
    "Role",
    "Room",
    "RoomKind",
    "ShareLink",
    "Signature",
    "User",
]
