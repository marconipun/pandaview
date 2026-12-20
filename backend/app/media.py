"""Helpers for inspection evidence (photos and videos) shared by several routes."""

import shutil
import uuid
from pathlib import Path

from app.config import get_settings
from app.images import process_image
from app.models import Media, MediaKind, MediaStatus
from app.schemas.property import MediaOut
from app.storage import get_storage
from app.videos import InvalidVideo, poster_frame, probe_video

PHOTO_TYPES = {
    "image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/heic": ".heic", "image/heif": ".heif",
}
VIDEO_TYPES = {"video/mp4": ".mp4", "video/quicktime": ".mov", "video/webm": ".webm", "video/x-m4v": ".m4v"}
PHOTO_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}
VIDEO_EXTS = {".mp4", ".mov", ".webm", ".m4v"}


def kind_for(filename: str, content_type: str) -> MediaKind | None:
    """Photo or video, from the browser's type or else the file extension."""
    ext = Path(filename).suffix.lower()
    if content_type in PHOTO_TYPES or (not content_type.startswith("video/") and ext in PHOTO_EXTS):
        return MediaKind.photo
    if content_type in VIDEO_TYPES or ext in VIDEO_EXTS:
        return MediaKind.video
    return None


def video_type(filename: str, content_type: str) -> tuple[str, str]:
    """(content type, extension) used to store and serve a video."""
    ext = Path(filename).suffix.lower()
    if ext not in VIDEO_EXTS:
        ext = VIDEO_TYPES.get(content_type, ".mp4")
    ext = ".mp4" if ext == ".m4v" else ext
    return {".mp4": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm"}[ext], ext


def incoming_dir(media_id: int) -> Path:
    """Where chunks are collected before the file is checked and stored."""
    return Path(get_settings().media_dir).resolve() / "_incoming" / str(media_id)


def store_evidence(m: Media, file: Path) -> None:
    """Check the complete file and put it in storage, filling in m's details and marking it ready.

    Photos are re-encoded (see images.py). Videos are kept as uploaded, with a poster frame.
    The file is consumed. Raises InvalidImage / InvalidVideo; nothing is left in storage then.
    """
    storage = get_storage()
    base = f"inspections/{m.inspection_id}/{uuid.uuid4().hex}"
    saved: list[str] = []
    try:
        if m.kind == MediaKind.photo:
            img = process_image(file.read_bytes())
            for key, data in ((f"{base}.jpg", img.full), (f"{base}_thumb.jpg", img.thumb)):
                storage.save(key, data, "image/jpeg")
                saved.append(key)
            m.storage_key, m.thumb_key = f"{base}.jpg", f"{base}_thumb.jpg"
            m.content_type, m.width, m.height, m.size_bytes = "image/jpeg", img.width, img.height, len(img.full)
            file.unlink(missing_ok=True)
        else:
            info = probe_video(file)
            limit = get_settings().max_video_seconds
            if info.duration_s > limit:
                raise InvalidVideo(
                    f"Videos can be up to {limit // 60} minutes. Split longer walkthroughs, e.g. one per floor"
                )
            poster = process_image(poster_frame(file, info.duration_s))
            content_type, ext = video_type(m.original_name or "", m.content_type)
            m.size_bytes = file.stat().st_size
            storage.save(f"{base}_poster.jpg", poster.thumb, "image/jpeg")
            saved.append(f"{base}_poster.jpg")
            storage.save_file(f"{base}{ext}", file, content_type)
            saved.append(f"{base}{ext}")
            m.storage_key, m.thumb_key = f"{base}{ext}", f"{base}_poster.jpg"
            m.content_type, m.duration_s = content_type, info.duration_s
            m.width, m.height = poster.width, poster.height
    except Exception:
        for key in saved:
            storage.delete(key)
        raise
    m.status = MediaStatus.ready


def media_out(m: Media) -> MediaOut:
    storage = get_storage()
    return MediaOut(
        id=m.id,
        kind=m.kind,
        room_id=m.room_id,
        width=m.width,
        height=m.height,
        duration_s=m.duration_s,
        size_bytes=m.size_bytes,
        content_type=m.content_type,
        original_name=m.original_name,
        created_at=m.created_at,
        url=storage.signed_url(m.storage_key or ""),
        thumb_url=storage.signed_url(m.thumb_key or ""),
        room_source=m.room_source,
        room_confidence=m.room_confidence,
        parent_video_id=m.parent_video_id,
        timestamp_s=m.timestamp_s,
        analysed=m.analysed_at is not None,
    )


def delete_media_files(items: list[Media]) -> None:
    storage = get_storage()
    for m in items:
        for key in (m.storage_key, m.thumb_key):
            if key:
                storage.delete(key)
        shutil.rmtree(incoming_dir(m.id), ignore_errors=True)
