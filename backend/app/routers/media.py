"""Inspection evidence: chunked upload of photos and walkthrough videos.

Flow: POST /inspections/{id}/uploads (declare the file) -> PUT /uploads/{media_id}/chunks/{n}
for each chunk -> POST /uploads/{media_id}/complete (check the file and store it).
Chunks let phones on slow connections show real progress and retry a single piece.
"""

import math
import shutil
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.access import NOT_FOUND, analysis_running, get_inspection
from app.config import get_settings
from app.db import get_db
from app.deps import require_roles
from app.images import InvalidImage
from app.media import delete_media_files, incoming_dir, kind_for, media_out, store_evidence, video_type
from app.models import (
    Finding,
    FindingSource,
    Inspection,
    InspectionStatus,
    Media,
    MediaKind,
    MediaStatus,
    Role,
    Room,
    RoomSource,
    User,
)
from app.schemas.property import MediaOut, MediaUpdate, RoomAssignment, UploadSession, UploadStart
from app.videos import InvalidVideo

router = APIRouter(tags=["media"])
manager = require_roles(Role.manager)

STALE_AFTER = timedelta(hours=24)
MB = 1024 * 1024


def _unprocessable(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=detail)


def _ensure_open(insp: Inspection) -> None:
    if insp.status == InspectionStatus.completed:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This inspection is completed and locked")


def _check_room(db: Session, insp: Inspection, room_id: int | None) -> None:
    if room_id is not None:
        room = db.get(Room, room_id)
        if room is None or room.property_id != insp.property_id:
            raise _unprocessable("Room is not in this property")


def _ensure_not_running(db: Session, insp: Inspection) -> None:
    """A running analysis is writing rooms too; waiting keeps the manager's choice from being lost."""
    if analysis_running(db, insp.id):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Wait for the analysis to finish first")


def _set_room(db: Session, items: list[Media], room_id: int | None) -> None:
    """Record the manager's choice (the AI never changes it); untouched AI findings follow their
    evidence, but one the manager edited stays where they put it."""
    for m in items:
        m.room_id, m.room_source, m.room_confidence = room_id, RoomSource.human, 1.0
    db.execute(
        update(Finding)
        .where(
            Finding.evidence_media_id.in_([m.id for m in items]),
            Finding.source == FindingSource.ai,
            Finding.edited_by.is_(None),
        )
        .values(room_id=room_id)
    )


def _get_media(db: Session, user: User, media_id: int, *, uploading: bool | None = None) -> Media:
    m = db.get(Media, media_id)
    if m is None or (uploading is not None and (m.status == MediaStatus.uploading) != uploading):
        raise NOT_FOUND
    insp = get_inspection(db, user, m.inspection_id, write=True)
    _ensure_open(insp)
    return m


def _chunk_plan(m: Media) -> tuple[int, int]:
    chunk = get_settings().upload_chunk_mb * MB
    return chunk, max(1, math.ceil(m.size_bytes / chunk))


def _drop_stale_uploads(db: Session, insp: Inspection) -> None:
    """Forget uploads that were started but never finished."""
    cutoff = datetime.now(UTC) - STALE_AFTER
    stale = [
        m for m in insp.media
        if m.status == MediaStatus.uploading and m.created_at.replace(tzinfo=m.created_at.tzinfo or UTC) < cutoff
    ]
    for m in stale:
        db.delete(m)
    if stale:
        db.commit()
        delete_media_files(stale)


@router.post("/inspections/{inspection_id}/uploads", response_model=UploadSession, status_code=status.HTTP_201_CREATED)
def start_upload(
    inspection_id: int, body: UploadStart, user: User = Depends(manager), db: Session = Depends(get_db)
) -> UploadSession:
    insp = get_inspection(db, user, inspection_id, write=True)
    _ensure_open(insp)
    _check_room(db, insp, body.room_id)
    kind = kind_for(body.filename, body.content_type)
    if kind is None:
        raise _unprocessable(f"{body.filename}: use a photo (JPEG, PNG, WebP, HEIC) or a video (MP4, MOV, WebM)")
    settings = get_settings()
    limit_mb = settings.max_upload_mb if kind == MediaKind.photo else settings.max_video_mb
    if body.size > limit_mb * MB:
        noun = "Photos" if kind == MediaKind.photo else "Videos"
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"{body.filename} is too large. {noun} can be up to {limit_mb} MB",
        )
    _drop_stale_uploads(db, insp)

    content_type = "image/jpeg" if kind == MediaKind.photo else video_type(body.filename, body.content_type)[0]
    m = Media(
        inspection_id=insp.id,
        room_id=body.room_id,
        room_source=RoomSource.human if body.room_id is not None else None,
        room_confidence=1.0 if body.room_id is not None else None,
        kind=kind,
        status=MediaStatus.uploading,
        content_type=content_type,
        size_bytes=body.size,
        original_name=body.filename[:255],
        uploaded_by=user.id,
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    chunk_size, chunk_count = _chunk_plan(m)
    return UploadSession(media_id=m.id, kind=kind, chunk_size=chunk_size, chunk_count=chunk_count)


@router.put("/uploads/{media_id}/chunks/{index}", status_code=status.HTTP_204_NO_CONTENT)
async def upload_chunk(
    media_id: int, index: int, request: Request, user: User = Depends(manager), db: Session = Depends(get_db)
) -> Response:
    m = _get_media(db, user, media_id, uploading=True)
    chunk_size, chunk_count = _chunk_plan(m)
    if not 0 <= index < chunk_count:
        raise _unprocessable("Chunk number out of range")
    expected = chunk_size if index < chunk_count - 1 else m.size_bytes - chunk_size * (chunk_count - 1)
    declared = request.headers.get("content-length")
    if declared is not None and int(declared) != expected:
        raise _unprocessable(f"Chunk {index} should be {expected} bytes")
    data = bytearray()
    async for part in request.stream():
        data.extend(part)
        if len(data) > expected:
            break
    if len(data) != expected:
        raise _unprocessable(f"Chunk {index} should be {expected} bytes")
    folder = incoming_dir(m.id)
    folder.mkdir(parents=True, exist_ok=True)
    tmp = folder / f"{index}.part.tmp"
    tmp.write_bytes(data)
    tmp.replace(folder / f"{index}.part")  # a half-written chunk never counts as received
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/uploads/{media_id}/complete", response_model=MediaOut)
def complete_upload(media_id: int, user: User = Depends(manager), db: Session = Depends(get_db)) -> MediaOut:
    m = _get_media(db, user, media_id, uploading=True)
    _, chunk_count = _chunk_plan(m)
    folder = incoming_dir(m.id)
    parts = [folder / f"{i}.part" for i in range(chunk_count)]
    missing = [i for i, p in enumerate(parts) if not p.is_file()]
    if missing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Missing chunks: {missing[:10]}")

    assembled = folder / "file"
    with assembled.open("wb") as out:
        for p in parts:
            with p.open("rb") as src:
                shutil.copyfileobj(src, out)

    try:
        store_evidence(m, assembled)
    except (InvalidImage, InvalidVideo) as e:
        name = m.original_name
        db.delete(m)
        db.commit()
        shutil.rmtree(folder, ignore_errors=True)
        raise _unprocessable(f"{name}: {e}") from None
    try:
        db.commit()
    except Exception:
        delete_media_files([m])
        raise
    shutil.rmtree(folder, ignore_errors=True)
    db.refresh(m)
    return media_out(m)


@router.patch("/inspection-media/{media_id}", response_model=MediaOut)
def update_media(
    media_id: int, body: MediaUpdate, user: User = Depends(manager), db: Session = Depends(get_db)
) -> MediaOut:
    """Set the room a photo, frame or video shows. The manager's choice always beats the AI's."""
    m = _get_media(db, user, media_id, uploading=False)
    _ensure_not_running(db, m.inspection)
    _check_room(db, m.inspection, body.room_id)
    _set_room(db, [m], body.room_id)
    db.commit()
    db.refresh(m)
    return media_out(m)


@router.post("/inspections/{inspection_id}/media/rooms", status_code=status.HTTP_204_NO_CONTENT)
def assign_rooms(
    inspection_id: int, body: RoomAssignment, user: User = Depends(manager), db: Session = Depends(get_db)
) -> Response:
    """Move several photos/frames to a room, or confirm the rooms they are in. All or nothing."""
    insp = get_inspection(db, user, inspection_id, write=True)
    _ensure_open(insp)
    _ensure_not_running(db, insp)
    wanted = set(body.media_ids)
    items = [m for m in insp.media if m.id in wanted and m.status == MediaStatus.ready]
    if len(items) != len(wanted):
        raise NOT_FOUND
    if body.confirm:
        if any(m.room_source is None for m in items):
            raise _unprocessable("Some of these haven't been sorted into a room yet")
        for m in items:
            _set_room(db, [m], m.room_id)
    else:
        _check_room(db, insp, body.room_id)
        _set_room(db, items, body.room_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/inspection-media/{media_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_media(media_id: int, user: User = Depends(manager), db: Session = Depends(get_db)) -> Response:
    """Delete evidence, or cancel an unfinished upload."""
    m = _get_media(db, user, media_id)
    frames = list(db.scalars(select(Media).where(Media.parent_video_id == m.id)))
    db.delete(m)  # its frames go too (ON DELETE CASCADE)
    db.commit()
    delete_media_files([m, *frames])
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def ready_media(insp: Inspection) -> list[Media]:
    """Finished evidence in upload order, each video followed by its frames."""
    ready = [m for m in insp.media if m.status == MediaStatus.ready]
    frames: dict[int, list[Media]] = {}
    for m in ready:
        if m.kind == MediaKind.frame and m.parent_video_id is not None:
            frames.setdefault(m.parent_video_id, []).append(m)
    ordered: list[Media] = []
    for m in ready:
        if m.kind != MediaKind.frame:
            ordered.append(m)
            ordered.extend(sorted(frames.get(m.id, []), key=lambda f: f.timestamp_s or 0))
    return ordered


