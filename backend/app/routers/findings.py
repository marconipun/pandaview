"""Reviewing findings: the manager edits, adds and deletes them until the inspection is completed."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.access import NOT_FOUND, get_inspection
from app.db import get_db
from app.deps import require_roles
from app.models import Finding, FindingSource, Inspection, InspectionStatus, Media, MediaStatus, Role, Room, User
from app.schemas.property import FindingIn, FindingOut

router = APIRouter(tags=["findings"])
manager = require_roles(Role.manager)


def _ensure_open(insp: Inspection) -> None:
    if insp.status == InspectionStatus.completed:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This inspection is completed and locked")


def _get_finding(db: Session, user: User, finding_id: int) -> tuple[Finding, Inspection]:
    f = db.get(Finding, finding_id)
    if f is None:
        raise NOT_FOUND
    insp = get_inspection(db, user, f.inspection_id, write=True)
    _ensure_open(insp)
    return f, insp


def _values(db: Session, insp: Inspection, body: FindingIn) -> dict:
    """The columns to save, after checking the room and the evidence belong to this inspection."""
    values = body.model_dump()
    if body.room_id is not None:
        room = db.get(Room, body.room_id)
        if room is None or room.property_id != insp.property_id:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Room is not in this property")
    if body.evidence_media_id is not None:
        media = db.get(Media, body.evidence_media_id)
        if media is None or media.inspection_id != insp.id or media.status != MediaStatus.ready:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Evidence is not in this inspection")
        values["evidence_timestamp_s"] = media.timestamp_s
    else:
        values["evidence_timestamp_s"] = None
    return values


@router.post("/inspections/{inspection_id}/findings", response_model=FindingOut, status_code=status.HTTP_201_CREATED)
def add_finding(
    inspection_id: int, body: FindingIn, user: User = Depends(manager), db: Session = Depends(get_db)
) -> Finding:
    insp = get_inspection(db, user, inspection_id, write=True)
    _ensure_open(insp)
    f = Finding(inspection_id=insp.id, source=FindingSource.manual, **_values(db, insp, body))
    db.add(f)
    db.commit()
    db.refresh(f)
    return f


@router.put("/findings/{finding_id}", response_model=FindingOut)
def edit_finding(
    finding_id: int, body: FindingIn, user: User = Depends(manager), db: Session = Depends(get_db)
) -> Finding:
    f, insp = _get_finding(db, user, finding_id)
    changed = {k: v for k, v in _values(db, insp, body).items() if getattr(f, k) != v}
    if changed:
        for k, v in changed.items():
            setattr(f, k, v)
        f.edited_by = user.id
        db.commit()
        db.refresh(f)
    return f


@router.delete("/findings/{finding_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_finding(finding_id: int, user: User = Depends(manager), db: Session = Depends(get_db)) -> Response:
    f, _ = _get_finding(db, user, finding_id)
    db.delete(f)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
