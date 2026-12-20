"""Start an analysis of an inspection's evidence; progress and results come back on the inspection."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.access import get_inspection
from app.analysis.cache import get_provider
from app.db import get_db
from app.deps import require_roles
from app.models import AnalysisJob, InspectionStatus, JobStatus, MediaKind, MediaStatus, Role, User
from app.schemas.property import AnalysisJobOut

router = APIRouter(tags=["analysis"])
manager = require_roles(Role.manager)


@router.post("/inspections/{inspection_id}/analysis", response_model=AnalysisJobOut, status_code=status.HTTP_202_ACCEPTED)
def start_analysis(inspection_id: int, user: User = Depends(manager), db: Session = Depends(get_db)) -> AnalysisJob:
    """Queue a job that sorts new evidence into rooms and drafts findings. Also used to retry a failed run."""
    insp = get_inspection(db, user, inspection_id, write=True)
    if insp.status == InspectionStatus.completed:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This inspection is completed and locked")
    if not any(m.status == MediaStatus.ready and m.kind != MediaKind.frame for m in insp.media):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Upload photos or a video first")
    active = db.scalar(
        select(AnalysisJob).where(
            AnalysisJob.inspection_id == insp.id, AnalysisJob.status.in_([JobStatus.queued, JobStatus.processing])
        )
    )
    if active:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An analysis is already running")
    if insp.status == InspectionStatus.draft:
        insp.status = InspectionStatus.in_progress
    job = AnalysisJob(inspection_id=insp.id, status=JobStatus.queued, provider=get_provider().name, created_by=user.id)
    db.add(job)
    db.commit()
    db.refresh(job)
    return job
