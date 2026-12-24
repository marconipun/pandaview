"""One analysis job: video frames -> room allocation -> draft findings.

Only evidence not analysed before is processed, so re-running after more uploads is cheap, and a
room the manager chose is never overridden. Progress is committed as it goes so the app can show
it; if anything fails the job is marked failed with a readable reason and can be retried.
"""

import hashlib
import logging
import tempfile
from collections.abc import Callable
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.analysis.cache import CachedProvider, build_provider
from app.analysis.fallback import FallbackProvider
from app.analysis.frames import drop_near_duplicates, extract_frames
from app.analysis.types import AnalysisProvider, RoomRef
from app.config import get_settings
from app.images import InvalidImage, process_image
from app.models import (
    AnalysisJob,
    Finding,
    FindingSource,
    Inspection,
    JobStatus,
    Media,
    MediaKind,
    MediaStatus,
    RoomKind,
    RoomSource,
)
from app.storage import LocalStorage, get_storage
from app.videos import InvalidVideo

log = logging.getLogger(__name__)
MAX_AI_FINDINGS_PER_ROOM = 4


def _now() -> datetime:
    return datetime.now(UTC)


@contextmanager
def _local_file(key: str):
    """A path to the stored file (a temporary copy when storage is remote)."""
    storage = get_storage()
    if isinstance(storage, LocalStorage):
        yield storage.path_of(key)
        return
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / Path(key).name
        path.write_bytes(storage.read(key))
        yield path


def _room_refs(insp: Inspection) -> list[RoomRef]:
    """Each room (plus the property in general) with its reference photos from the property page."""
    storage = get_storage()
    prop = insp.property
    refs: list[RoomRef] = []
    general = [p for p in prop.photos if p.room_id is None]
    if general:
        refs.append(
            RoomRef(
                id=None,
                name="Whole property",
                kind=RoomKind.exterior,
                reference_images=[storage.read(p.thumb_key) for p in general],
                reference_key=",".join(str(p.id) for p in general),
            )
        )
    for room in prop.rooms:
        photos = [p for p in prop.photos if p.room_id == room.id]
        refs.append(
            RoomRef(
                id=room.id,
                name=room.name,
                kind=room.kind,
                reference_images=[storage.read(p.thumb_key) for p in photos],
                reference_key=",".join(str(p.id) for p in photos),
            )
        )
    return refs


class Pipeline:
    def __init__(self, db: Session, job: AnalysisJob, provider: AnalysisProvider | None = None):
        self.db = db
        self.job = job
        self.insp: Inspection = db.get(Inspection, job.inspection_id)
        self.provider = CachedProvider(provider, db) if provider else build_provider(db)
        self.storage = get_storage()

    def _step(self, name: str, progress: int) -> None:
        self.job.step, self.job.progress = name, progress
        self.db.commit()

    def _extract_frames(self, report: Callable[[int], None]) -> int:
        settings = get_settings()
        videos = [
            m for m in self.insp.media
            if m.kind == MediaKind.video and m.status == MediaStatus.ready and m.analysed_at is None
        ]
        created = 0
        for i, video in enumerate(videos):
            with _local_file(video.storage_key) as path:
                try:
                    frames = extract_frames(path, settings.frame_interval_s, settings.max_frames_per_video)
                except InvalidVideo as e:
                    raise InvalidVideo(f"{video.original_name}: {e}") from None
            for frame in drop_near_duplicates(frames):
                img = process_image(frame.jpeg)
                base = f"inspections/{self.insp.id}/{video.id}_{int(frame.timestamp_s * 100):07d}"
                self.storage.save(f"{base}.jpg", img.full, "image/jpeg")
                self.storage.save(f"{base}_thumb.jpg", img.thumb, "image/jpeg")
                self.db.add(
                    Media(
                        inspection_id=self.insp.id,
                        kind=MediaKind.frame,
                        status=MediaStatus.ready,
                        parent_video_id=video.id,
                        timestamp_s=frame.timestamp_s,
                        storage_key=f"{base}.jpg",
                        thumb_key=f"{base}_thumb.jpg",
                        content_type="image/jpeg",
                        size_bytes=len(img.full),
                        width=img.width,
                        height=img.height,
                        original_name=video.original_name,
                    )
                )
                created += 1
            video.analysed_at = _now()
            self.db.commit()
            self.db.refresh(self.insp)
            report(int(100 * (i + 1) / len(videos)))
        return created

    def run(self) -> str:
        self._step("Extracting video frames", 5)
        frames = self._extract_frames(lambda p: self._step("Extracting video frames", 5 + p * 25 // 100))

        items = [
            m for m in self.insp.media
            if m.kind in (MediaKind.photo, MediaKind.frame) and m.status == MediaStatus.ready and m.analysed_at is None
        ]
        refs = _room_refs(self.insp)
        by_id = {r.id: r for r in refs if r.id is not None}
        real_rooms = [r for r in refs if r.id is not None]

        self._step("Sorting into rooms", 30)
        # A real model gets the full picture (it needs the detail); the mock keeps the thumbnail it was built on.
        full = isinstance(self.provider, FallbackProvider)
        images: dict[int, bytes] = {}
        for i, m in enumerate(items):
            image = images[m.id] = self.storage.read(m.storage_key if full else m.thumb_key)
            m.content_hash = hashlib.sha256(image).hexdigest()
            if m.room_source != RoomSource.human:
                alloc = self.provider.allocate(image, refs)
                if alloc.room_id is not None and alloc.room_id not in by_id:
                    raise ValueError(f"Provider chose a room that isn't in this property ({alloc.room_id})")
                m.room_id, m.room_source, m.room_confidence = alloc.room_id, RoomSource.ai, alloc.confidence
            if i % 5 == 4:
                self._step("Sorting into rooms", 30 + 35 * (i + 1) // len(items))
        self._step("Drafting findings", 65)

        existing = {(f.room_id, f.item) for f in self.db.query(Finding).filter_by(inspection_id=self.insp.id)}
        per_room: dict[int | None, int] = {}
        for f in existing:
            per_room[f[0]] = per_room.get(f[0], 0) + 1
        added = 0
        for i, m in enumerate(items):
            room = by_id.get(m.room_id) if m.room_id is not None else None
            if m.room_id is None and real_rooms and m.room_source == RoomSource.ai and (m.room_confidence or 0) < 0.3:
                room = None  # not sure where it is: treat as general
            for draft in self.provider.find_issues(images[m.id], room):
                key = (m.room_id, draft.item)
                if key in existing or per_room.get(m.room_id, 0) >= MAX_AI_FINDINGS_PER_ROOM:
                    continue
                existing.add(key)
                per_room[m.room_id] = per_room.get(m.room_id, 0) + 1
                self.db.add(
                    Finding(
                        inspection_id=self.insp.id,
                        room_id=m.room_id,
                        item=draft.item,
                        condition=draft.condition,
                        severity=draft.severity,
                        recommended_action=draft.recommended_action,
                        source=FindingSource.ai,
                        confidence=draft.confidence,
                        evidence_media_id=m.id,
                        evidence_timestamp_s=m.timestamp_s,
                    )
                )
                added += 1
            m.analysed_at = _now()
            if i % 5 == 4:
                self._step("Drafting findings", 65 + 33 * (i + 1) // len(items))
        rooms_used = len({m.room_id for m in items if m.room_id is not None})
        parts = [f"Sorted {len(items)} photo{'s' if len(items) != 1 else ''}"]
        if frames:
            parts[0] += f" (incl. {frames} video frame{'s' if frames != 1 else ''})"
        parts.append(f"into {rooms_used} room{'s' if rooms_used != 1 else ''}")
        summary = " ".join(parts) + f"; drafted {added} finding{'s' if added != 1 else ''}"
        if not items:
            return "Nothing new to analyse"
        if isinstance(self.provider, FallbackProvider):
            p = self.provider
            self.job.provider = "gemini" if not p.used_backup else ("mock" if not p.used_primary else "gemini+mock")
            if note := p.note():
                summary += f". {note}"
        return summary


def run_job(db: Session, job_id: int, provider: AnalysisProvider | None = None) -> AnalysisJob:
    """Run one job to the end (ready or failed). Safe to call from the worker or from tests."""
    job = db.get(AnalysisJob, job_id)
    job.status, job.started_at, job.error = JobStatus.processing, _now(), None
    job.attempts += 1
    db.commit()
    try:
        summary = Pipeline(db, job, provider).run()
    except (InvalidVideo, InvalidImage) as e:
        return _fail(db, job_id, str(e))
    except ValidationError as e:
        log.warning("Analysis provider returned invalid data: %s", e)
        return _fail(db, job_id, "The analysis service returned data in an unexpected format")
    except Exception as e:  # keep the worker alive; show the reason
        log.exception("Analysis job %s failed", job_id)
        return _fail(db, job_id, f"Analysis failed: {e}"[:500])
    job.status, job.step, job.progress, job.summary, job.finished_at = JobStatus.ready, None, 100, summary[:300], _now()
    db.commit()
    return job


def _fail(db: Session, job_id: int, message: str) -> AnalysisJob:
    db.rollback()
    job = db.get(AnalysisJob, job_id)
    job.status, job.error, job.finished_at = JobStatus.failed, message[:500], _now()
    db.commit()
    return job


