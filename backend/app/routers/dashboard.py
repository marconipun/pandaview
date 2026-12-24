from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.access import visible_properties
from app.db import get_db
from app.deps import get_current_user
from app.models import Finding, FindingStatus, Inspection, InspectionStatus, Property, Report, Role, Signature, User
from app.schemas.property import DashboardStats

router = APIRouter(tags=["dashboard"])

OPEN = [InspectionStatus.draft, InspectionStatus.in_progress, InspectionStatus.in_review]


@router.get("/dashboard/stats", response_model=DashboardStats)
def stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> DashboardStats:
    """Counts for the dashboard tiles. Quotes arrive in M8."""
    if user.role == Role.trade:
        return DashboardStats()
    prop_ids = visible_properties(user).with_only_columns(Property.id).scalar_subquery()
    properties = db.scalar(select(func.count()).select_from(visible_properties(user).subquery())) or 0
    open_inspections = (
        db.scalar(
            select(func.count()).where(Inspection.property_id.in_(prop_ids), Inspection.status.in_(OPEN))
        )
        or 0
    )
    if user.role == Role.landlord:  # draft findings are for the manager only
        signed = select(Signature.report_id).where(Signature.user_id == user.id)
        to_sign = (
            db.scalar(
                select(func.count())
                .select_from(Report)
                .join(Inspection, Report.inspection_id == Inspection.id)
                .where(Inspection.property_id.in_(prop_ids), Report.id.not_in(signed))
            )
            or 0
        )
        return DashboardStats(properties=properties, open_inspections=open_inspections, reports_to_sign=to_sign)
    open_insp = select(Inspection.id).where(Inspection.property_id.in_(prop_ids), Inspection.status.in_(OPEN))
    findings = (
        db.scalar(
            select(func.count()).where(Finding.inspection_id.in_(open_insp), Finding.status == FindingStatus.open)
        )
        or 0
    )
    return DashboardStats(properties=properties, open_inspections=open_inspections, findings_to_review=findings)
