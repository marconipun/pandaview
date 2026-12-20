from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.access import get_inspection, get_property
from app.config import get_settings
from app.db import get_db
from app.deps import require_roles
from app.media import delete_media_files, media_out
from app.models import AnalysisJob, Finding, Inspection, InspectionStatus, MediaKind, Role, User
from app.routers.media import ready_media
from app.schemas.property import (
    InspectionDetail,
    InspectionIn,
    InspectionOut,
    InspectionUpdate,
    AnalysisJobOut,
    FindingOut,
    PropertySummary,
    RoomOut,
    UploadLimits,
)

router = APIRouter(tags=["inspections"])

reader = require_roles(Role.manager, Role.landlord)
manager = require_roles(Role.manager)

S = InspectionStatus
# Allowed status moves. Completed is final; review can go back to in progress.
TRANSITIONS: dict[InspectionStatus, set[InspectionStatus]] = {
    S.draft: {S.in_progress},
    S.in_progress: {S.in_review},
    S.in_review: {S.in_progress, S.completed},
    S.completed: set(),
}


SEVERITY_ORDER = {"urgent": 0, "high": 1, "medium": 2, "low": 3}


def _detail(insp: Inspection, db: Session) -> InspectionDetail:
    prop = insp.property
    settings = get_settings()
    media = ready_media(insp)
    job = db.scalar(
        select(AnalysisJob).where(AnalysisJob.inspection_id == insp.id).order_by(AnalysisJob.id.desc()).limit(1)
    )
    findings = sorted(
        db.scalars(select(Finding).where(Finding.inspection_id == insp.id)),
        key=lambda f: (SEVERITY_ORDER[f.severity.value], f.id),
    )
    return InspectionDetail(
        id=insp.id,
        property_id=insp.property_id,
        type=insp.type,
        status=insp.status,
        created_at=insp.created_at,
        updated_at=insp.updated_at,
        property=PropertySummary.model_validate(prop),
        rooms=[RoomOut.model_validate(r) for r in prop.rooms],
        media=[media_out(m) for m in media],
        analysis=AnalysisJobOut.model_validate(job) if job else None,
        findings=[FindingOut.model_validate(f) for f in findings],
        unanalysed=sum(1 for m in media if m.kind != MediaKind.frame and m.analysed_at is None),
        limits=UploadLimits(
            max_photo_mb=settings.max_upload_mb,
            max_video_mb=settings.max_video_mb,
            max_video_seconds=settings.max_video_seconds,
        ),
    )


@router.post("/properties/{property_id}/inspections", response_model=InspectionOut, status_code=status.HTTP_201_CREATED)
def start_inspection(
    property_id: int, body: InspectionIn, user: User = Depends(manager), db: Session = Depends(get_db)
) -> Inspection:
    prop = get_property(db, user, property_id, write=True)
    insp = Inspection(property_id=prop.id, type=body.type, status=S.draft, created_by=user.id)
    db.add(insp)
    db.commit()
    db.refresh(insp)
    return insp


@router.get("/inspections/{inspection_id}", response_model=InspectionDetail)
def read_inspection(inspection_id: int, user: User = Depends(reader), db: Session = Depends(get_db)) -> InspectionDetail:
    return _detail(get_inspection(db, user, inspection_id), db)


@router.patch("/inspections/{inspection_id}", response_model=InspectionDetail)
def update_inspection(
    inspection_id: int, body: InspectionUpdate, user: User = Depends(manager), db: Session = Depends(get_db)
) -> InspectionDetail:
    insp = get_inspection(db, user, inspection_id, write=True)
    if body.status != insp.status:
        if body.status not in TRANSITIONS[insp.status]:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot move an inspection from {insp.status.value} to {body.status.value}",
            )
        insp.status = body.status
        db.commit()
        db.refresh(insp)
    return _detail(insp, db)


@router.delete("/inspections/{inspection_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_inspection(inspection_id: int, user: User = Depends(manager), db: Session = Depends(get_db)) -> Response:
    insp = get_inspection(db, user, inspection_id, write=True)
    if insp.status != S.draft:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Only draft inspections can be deleted")
    media = list(insp.media)
    db.delete(insp)
    db.commit()
    delete_media_files(media)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
