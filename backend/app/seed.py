"""Create or update the demo users. Safe to run more than once.

Run from backend/:  python -m app.seed
"""

from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.demo import DEMO_PASSWORD, DEMO_PROPERTIES, DEMO_USERS
from app.images import process_image
from app.models import Inspection, InspectionStatus, InspectionType, Photo, Property, Room, RoomKind, User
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


if __name__ == "__main__":
    with SessionLocal() as session:
        n = seed_demo_users(session)
        p = seed_demo_properties(session)
        ph = seed_demo_photos(session)
    print(f"Demo users ready ({n} created). Password for all: {DEMO_PASSWORD}")
    print(f"Demo properties: {p} created" if p else "Demo properties: already present")
    print(f"Demo photos: {ph} added" if ph else "Demo photos: already present")
