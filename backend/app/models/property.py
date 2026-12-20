import enum
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, Enum, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class RoomKind(str, enum.Enum):
    kitchen = "kitchen"
    living = "living"
    bedroom = "bedroom"
    bathroom = "bathroom"
    hallway = "hallway"
    dining = "dining"
    utility = "utility"
    exterior = "exterior"
    other = "other"


class InspectionType(str, enum.Enum):
    check_in = "check_in"
    check_out = "check_out"
    mid_term = "mid_term"
    general = "general"


class MediaKind(str, enum.Enum):
    photo = "photo"
    video = "video"
    frame = "frame"  # a still taken from a video during analysis


class RoomSource(str, enum.Enum):
    ai = "ai"  # suggested by the analysis, with a confidence score
    human = "human"  # set by the manager; the analysis never overrides it


class MediaStatus(str, enum.Enum):
    uploading = "uploading"  # chunks still arriving
    ready = "ready"


class InspectionStatus(str, enum.Enum):
    draft = "draft"
    in_progress = "in_progress"
    in_review = "in_review"
    completed = "completed"


class Property(Base):
    __tablename__ = "properties"

    id: Mapped[int] = mapped_column(primary_key=True)
    manager_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    landlord_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True, default=None)
    name: Mapped[str] = mapped_column(String(120))
    address: Mapped[str] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    rooms: Mapped[list["Room"]] = relationship(
        back_populates="property", cascade="all, delete-orphan", order_by="[Room.sort_order, Room.id]"
    )
    photos: Mapped[list["Photo"]] = relationship(
        back_populates="property",
        cascade="all, delete-orphan",
        order_by="[Photo.is_cover.desc(), Photo.created_at, Photo.id]",
    )
    inspections: Mapped[list["Inspection"]] = relationship(
        back_populates="property",
        cascade="all, delete-orphan",
        order_by="[Inspection.created_at.desc(), Inspection.id.desc()]",
    )


class Room(Base):
    __tablename__ = "rooms"

    id: Mapped[int] = mapped_column(primary_key=True)
    property_id: Mapped[int] = mapped_column(ForeignKey("properties.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    kind: Mapped[RoomKind] = mapped_column(Enum(RoomKind, name="room_kind"))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    property: Mapped[Property] = relationship(back_populates="rooms")


class Inspection(Base):
    __tablename__ = "inspections"

    id: Mapped[int] = mapped_column(primary_key=True)
    property_id: Mapped[int] = mapped_column(ForeignKey("properties.id", ondelete="CASCADE"), index=True)
    type: Mapped[InspectionType] = mapped_column(Enum(InspectionType, name="inspection_type"))
    status: Mapped[InspectionStatus] = mapped_column(
        Enum(InspectionStatus, name="inspection_status"), default=InspectionStatus.draft
    )
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    property: Mapped[Property] = relationship(back_populates="inspections")
    media: Mapped[list["Media"]] = relationship(
        back_populates="inspection", cascade="all, delete-orphan", order_by="[Media.created_at, Media.id]"
    )


class Photo(Base):
    """A reference photo of a property, or of one of its rooms when room_id is set."""

    __tablename__ = "photos"

    id: Mapped[int] = mapped_column(primary_key=True)
    property_id: Mapped[int] = mapped_column(ForeignKey("properties.id", ondelete="CASCADE"), index=True)
    # If the room is deleted, its photos stay with the property.
    room_id: Mapped[int | None] = mapped_column(ForeignKey("rooms.id", ondelete="SET NULL"), index=True, default=None)
    storage_key: Mapped[str] = mapped_column(String(255))
    thumb_key: Mapped[str] = mapped_column(String(255))
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    size_bytes: Mapped[int] = mapped_column(Integer)
    original_name: Mapped[str | None] = mapped_column(String(255), default=None)
    is_cover: Mapped[bool] = mapped_column(Boolean, default=False)
    uploaded_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    property: Mapped[Property] = relationship(back_populates="photos")


class Media(Base):
    """Evidence captured during an inspection: a photo or a walkthrough video.

    Uploads arrive in chunks; the row exists with status "uploading" until the file is
    complete and checked. room_id is the manager's tag (M3) or the AI's allocation (M4).
    """

    __tablename__ = "media"

    id: Mapped[int] = mapped_column(primary_key=True)
    inspection_id: Mapped[int] = mapped_column(ForeignKey("inspections.id", ondelete="CASCADE"), index=True)
    room_id: Mapped[int | None] = mapped_column(ForeignKey("rooms.id", ondelete="SET NULL"), index=True, default=None)
    kind: Mapped[MediaKind] = mapped_column(Enum(MediaKind, name="media_kind"))
    status: Mapped[MediaStatus] = mapped_column(Enum(MediaStatus, name="media_status"), default=MediaStatus.uploading)
    # Photo: the re-encoded JPEG. Video: the original file. Thumb: small JPEG (photo) or poster frame (video).
    storage_key: Mapped[str | None] = mapped_column(String(255), default=None)
    thumb_key: Mapped[str | None] = mapped_column(String(255), default=None)
    content_type: Mapped[str] = mapped_column(String(100))
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    width: Mapped[int | None] = mapped_column(Integer, default=None)
    height: Mapped[int | None] = mapped_column(Integer, default=None)
    duration_s: Mapped[float | None] = mapped_column(Float, default=None)
    original_name: Mapped[str | None] = mapped_column(String(255), default=None)
    uploaded_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Room allocation: who set the room and how sure the AI was (1.0 for the manager's own choice).
    room_source: Mapped[RoomSource | None] = mapped_column(Enum(RoomSource, name="room_source"), default=None)
    room_confidence: Mapped[float | None] = mapped_column(Float, default=None)
    # Frames: the video they come from and where in it.
    parent_video_id: Mapped[int | None] = mapped_column(
        ForeignKey("media.id", ondelete="CASCADE"), index=True, default=None
    )
    timestamp_s: Mapped[float | None] = mapped_column(Float, default=None)
    # Fingerprint of the stored file (cache key) and when the analysis last looked at it.
    content_hash: Mapped[str | None] = mapped_column(String(64), default=None)
    analysed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)

    inspection: Mapped[Inspection] = relationship(back_populates="media")


class JobStatus(str, enum.Enum):
    queued = "queued"
    processing = "processing"
    ready = "ready"
    failed = "failed"


class AnalysisJob(Base):
    """One run of the analysis pipeline over an inspection's new evidence."""

    __tablename__ = "analysis_jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    inspection_id: Mapped[int] = mapped_column(ForeignKey("inspections.id", ondelete="CASCADE"), index=True)
    status: Mapped[JobStatus] = mapped_column(Enum(JobStatus, name="job_status"), default=JobStatus.queued)
    step: Mapped[str | None] = mapped_column(String(80), default=None)  # shown to the user while processing
    progress: Mapped[int] = mapped_column(Integer, default=0)  # 0-100
    provider: Mapped[str] = mapped_column(String(40))
    error: Mapped[str | None] = mapped_column(String(500), default=None)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    summary: Mapped[str | None] = mapped_column(String(300), default=None)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)


class Severity(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"
    urgent = "urgent"


class FindingSource(str, enum.Enum):
    ai = "ai"
    manual = "manual"


class FindingStatus(str, enum.Enum):
    open = "open"
    quote_requested = "quote_requested"
    quote_accepted = "quote_accepted"
    resolved = "resolved"


class Finding(Base):
    """An issue in a room: drafted by the analysis or added by the manager, always reviewed by a person."""

    __tablename__ = "findings"

    id: Mapped[int] = mapped_column(primary_key=True)
    inspection_id: Mapped[int] = mapped_column(ForeignKey("inspections.id", ondelete="CASCADE"), index=True)
    room_id: Mapped[int | None] = mapped_column(ForeignKey("rooms.id", ondelete="SET NULL"), index=True, default=None)
    item: Mapped[str] = mapped_column(String(120))
    condition: Mapped[str] = mapped_column(String(500))
    severity: Mapped[Severity] = mapped_column(Enum(Severity, name="severity"))
    recommended_action: Mapped[str] = mapped_column(String(500))
    source: Mapped[FindingSource] = mapped_column(Enum(FindingSource, name="finding_source"))
    status: Mapped[FindingStatus] = mapped_column(
        Enum(FindingStatus, name="finding_status"), default=FindingStatus.open
    )
    confidence: Mapped[float | None] = mapped_column(Float, default=None)
    evidence_media_id: Mapped[int | None] = mapped_column(ForeignKey("media.id", ondelete="SET NULL"), default=None)
    evidence_timestamp_s: Mapped[float | None] = mapped_column(Float, default=None)
    edited_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class AnalysisCache(Base):
    """Provider answers keyed by file fingerprint + provider + model + prompt version, so nothing is paid for twice."""

    __tablename__ = "analysis_cache"

    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(64), unique=True)
    provider: Mapped[str] = mapped_column(String(40))
    result_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
