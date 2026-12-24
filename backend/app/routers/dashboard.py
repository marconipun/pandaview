from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.access import visible_properties
from app.db import get_db
from app.deps import get_current_user
from app.models import (
    Finding,
    FindingStatus,
    Inspection,
    InspectionStatus,
    Property,
    Quote,
    QuoteInvite,
    QuoteRequest,
    Report,
    Role,
    Signature,
    User,
)
from app.models.quote import QUOTE_SUBMITTED, REQUEST_OPEN
from app.people import trade_request_ids
from app.schemas.property import DashboardStats

router = APIRouter(tags=["dashboard"])

OPEN = [InspectionStatus.draft, InspectionStatus.in_progress, InspectionStatus.in_review]


@router.get("/dashboard/stats", response_model=DashboardStats)
def stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> DashboardStats:
    """Counts for the dashboard tiles."""
    if user.role == Role.trade:
        return _trade_stats(user, db)
    prop_ids = visible_properties(user).with_only_columns(Property.id).scalar_subquery()
    # Open requests on these properties with at least one quote to decide on.
    waiting = (
        db.scalar(
            select(func.count(func.distinct(QuoteRequest.id)))
            .join(Quote, Quote.request_id == QuoteRequest.id)
            .join(Finding, QuoteRequest.finding_id == Finding.id)
            .join(Inspection, Finding.inspection_id == Inspection.id)
            .where(
                Inspection.property_id.in_(prop_ids),
                QuoteRequest.status == REQUEST_OPEN,
                Quote.status == QUOTE_SUBMITTED,
            )
        )
        or 0
    )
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
        return DashboardStats(
            properties=properties, open_inspections=open_inspections, reports_to_sign=to_sign, quotes_waiting=waiting
        )
    open_insp = select(Inspection.id).where(Inspection.property_id.in_(prop_ids), Inspection.status.in_(OPEN))
    findings = (
        db.scalar(
            select(func.count()).where(Finding.inspection_id.in_(open_insp), Finding.status == FindingStatus.open)
        )
        or 0
    )
    return DashboardStats(
        properties=properties, open_inspections=open_inspections, findings_to_review=findings, quotes_waiting=waiting
    )


def _trade_stats(user: User, db: Session) -> DashboardStats:
    """New requests: open jobs this tradesperson was invited to and hasn't quoted. Quotes sent: their open quotes."""
    mine = trade_request_ids(user.id)  # only managers who still work with them
    quoted = select(Quote.request_id).where(
        Quote.trade_id == user.id, Quote.status == QUOTE_SUBMITTED, Quote.request_id.in_(mine)
    )
    new = (
        db.scalar(
            select(func.count())
            .select_from(QuoteInvite)
            .join(QuoteRequest, QuoteInvite.request_id == QuoteRequest.id)
            .where(
                QuoteInvite.trade_id == user.id,
                QuoteRequest.status == REQUEST_OPEN,
                QuoteRequest.id.in_(mine),
                QuoteRequest.id.not_in(quoted),
            )
        )
        or 0
    )
    sent = db.scalar(select(func.count()).select_from(quoted.subquery())) or 0
    return DashboardStats(quote_requests=new, quotes_sent=sent)
