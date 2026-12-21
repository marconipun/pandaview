"""Ownership rules for properties, rooms and inspections.

- Manager: full access to properties they manage.
- Landlord: read-only access to properties linked to them.
- Tradesperson: no access (they only see quote requests, from M8).

Anything a user may not see returns 404 rather than 403, so ids of other people's
properties don't leak.
"""

from fastapi import HTTPException, status
from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.models import AnalysisJob, Inspection, JobStatus, Property, Role, Room, User

NOT_FOUND = HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")


def visible_properties(user: User) -> Select[tuple[Property]]:
    """Query for the properties this user may read."""
    q = select(Property)
    if user.role == Role.manager:
        return q.where(Property.manager_id == user.id)
    if user.role == Role.landlord:
        return q.where(Property.landlord_id == user.id)
    return q.where(False)  # trades see none


def _can_read(user: User, prop: Property) -> bool:
    return (user.role == Role.manager and prop.manager_id == user.id) or (
        user.role == Role.landlord and prop.landlord_id == user.id
    )


def _can_write(user: User, prop: Property) -> bool:
    return user.role == Role.manager and prop.manager_id == user.id


def get_property(db: Session, user: User, property_id: int, *, write: bool = False) -> Property:
    prop = db.get(Property, property_id)
    if prop is None or not _can_read(user, prop):
        raise NOT_FOUND
    if write and not _can_write(user, prop):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Read-only access")
    return prop


def get_room(db: Session, user: User, room_id: int, *, write: bool = False) -> Room:
    room = db.get(Room, room_id)
    if room is None:
        raise NOT_FOUND
    get_property(db, user, room.property_id, write=write)
    return room


def get_inspection(db: Session, user: User, inspection_id: int, *, write: bool = False) -> Inspection:
    insp = db.get(Inspection, inspection_id)
    if insp is None:
        raise NOT_FOUND
    get_property(db, user, insp.property_id, write=write)
    return insp


def analysis_running(db: Session, inspection_id: int) -> bool:
    active = [JobStatus.queued, JobStatus.processing]
    q = select(AnalysisJob.id).where(AnalysisJob.inspection_id == inspection_id, AnalysisJob.status.in_(active))
    return db.scalar(q.limit(1)) is not None
