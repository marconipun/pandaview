"""Create or update the demo users. Safe to run more than once.

Run from backend/:  python -m app.seed
"""

import shutil
import tempfile
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.demo import DEMO_PASSWORD, DEMO_PROPERTIES, DEMO_USERS
from app.images import process_image
from app.media import kind_for, store_evidence
from app.models import (
    Inspection,
    InspectionStatus,
    InspectionType,
    Media,
    MediaStatus,
    Photo,
    Property,
    Room,
    RoomKind,
    User,
)
from app.photos import store_photo
from app.security import hash_password


def seed_demo_users(db: Session) -> int:
    created = 0
    for data in DEMO_USERS:
        user = db.scalar(select(User).where(User.email == data["email"]))
        if user is None:
            user = User(email=data["email"], password_hash=hash_password(DEMO_PASSWORD))
            db.add(user)
            created += 1
        user.name = data["name"]
        user.role = data["role"]
        user.phone = data.get("phone")
        user.trade_type = data.get("trade_type")
    db.commit()
    return created


def seed_demo_properties(db: Session) -> int:
    """Give the demo manager sample properties, once. Skipped if they already have any."""
    manager = db.scalar(select(User).where(User.email == "manager@pandaview.demo"))
    if manager is None or db.scalar(select(Property.id).where(Property.manager_id == manager.id).limit(1)):
        return 0
    for data in DEMO_PROPERTIES:
        landlord = db.scalar(select(User).where(User.email == data["landlord_email"])) if data["landlord_email"] else None
        prop = Property(
            name=data["name"],
            address=data["address"],
            manager_id=manager.id,
            landlord_id=landlord.id if landlord else None,
        )
        prop.rooms = [Room(name=n, kind=RoomKind(k), sort_order=i) for i, (n, k) in enumerate(data["rooms"])]
        prop.inspections = [
            Inspection(type=InspectionType(t), status=InspectionStatus(s), created_by=manager.id)
            for t, s in data["inspections"]
        ]
        db.add(prop)
    db.commit()
    return len(DEMO_PROPERTIES)


DEMO_ASSETS = Path(__file__).parent / "demo_assets"


def seed_demo_photos(db: Session) -> int:
    """Add the sample photos (app/demo_assets, CC0) to demo properties that have no photos yet."""
    manager = db.scalar(select(User).where(User.email == "manager@pandaview.demo"))
    if manager is None:
        return 0
    added = 0
    for data in DEMO_PROPERTIES:
        prop = db.scalar(select(Property).where(Property.manager_id == manager.id, Property.name == data["name"]))
        if prop is None or db.scalar(select(Photo.id).where(Photo.property_id == prop.id).limit(1)):
            continue
        rooms = {r.name: r.id for r in prop.rooms}
        for i, (file, room_name) in enumerate(data.get("photos", [])):
            img = process_image((DEMO_ASSETS / file).read_bytes())
            db.add(store_photo(prop.id, img, room_id=rooms.get(room_name), original_name=file, is_cover=i == 0))
            added += 1
    db.commit()
    return added


def seed_demo_evidence(db: Session) -> int:
    """Add sample evidence (a walkthrough video and photos) to demo inspections that have none."""
    manager = db.scalar(select(User).where(User.email == "manager@pandaview.demo"))
    if manager is None:
        return 0
    added = 0
    for data in DEMO_PROPERTIES:
        if not data.get("evidence"):
            continue
        prop = db.scalar(select(Property).where(Property.manager_id == manager.id, Property.name == data["name"]))
        insp = prop.inspections[-1] if prop and prop.inspections else None  # the first (oldest) inspection
        if insp is None or db.scalar(select(Media.id).where(Media.inspection_id == insp.id).limit(1)):
            continue
        rooms = {r.name: r.id for r in prop.rooms}
        for file, room_name in data["evidence"]:
            src = DEMO_ASSETS / file
            m = Media(
                inspection_id=insp.id,
                room_id=rooms.get(room_name),
                kind=kind_for(file, ""),
                status=MediaStatus.uploading,
                content_type="",
                size_bytes=src.stat().st_size,
                original_name=file,
                uploaded_by=manager.id,
            )
            with tempfile.TemporaryDirectory() as tmp:
                copy = Path(tmp) / file
                shutil.copyfile(src, copy)
                store_evidence(m, copy)
            db.add(m)
            added += 1
    db.commit()
    return added


def seed_demo_analysis(db: Session) -> int:
    """Analyse demo evidence that has never been analysed, so the demo check-in has rooms and findings."""
    from app.analysis.worker import run_pending
    from app.models import AnalysisJob, JobStatus

    queued = 0
    for insp in db.scalars(select(Inspection)):
        has_new = any(m.status == MediaStatus.ready and m.analysed_at is None for m in insp.media)
        never_run = db.scalar(select(AnalysisJob.id).where(AnalysisJob.inspection_id == insp.id).limit(1)) is None
        if has_new and never_run:
            db.add(AnalysisJob(inspection_id=insp.id, status=JobStatus.queued, provider="mock"))
            queued += 1
    db.commit()
    return run_pending(db) if queued else 0


if __name__ == "__main__":
    with SessionLocal() as session:
        n = seed_demo_users(session)
        p = seed_demo_properties(session)
        ph = seed_demo_photos(session)
        ev = seed_demo_evidence(session)
        an = seed_demo_analysis(session)
    print(f"Demo users ready ({n} created). Password for all: {DEMO_PASSWORD}")
    print(f"Demo properties: {p} created" if p else "Demo properties: already present")
    print(f"Demo photos: {ph} added" if ph else "Demo photos: already present")
    print(f"Demo evidence: {ev} files added" if ev else "Demo evidence: already present")
    print(f"Demo analysis: {an} inspection(s) analysed" if an else "Demo analysis: already done")
