import enum
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, Enum, Float, ForeignKey, Integer, String, func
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

    inspection: Mapped[Inspection] = relationship(back_populates="media")
