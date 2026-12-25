"""CTO (D-025): company insights, every account, suspend or reactivate, and new managers.

The CTO has the highest priority but does not do managers' work: everything else they can open is
read-only (see app/access.py). The public demo CTO (one-tap login on the live site) sees only the demo
company and can't change accounts, and demo accounts can never be suspended, so a visitor can't lock
the demo for everyone.
"""

from collections import Counter
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from app.access import NOT_FOUND, managers_in_scope
from app.db import get_db
from app.deps import require_roles
from app.models import (
    AnalysisJob,
    Finding,
    FindingStatus,
    Inspection,
    InspectionStatus,
    ManagerPerson,
    Media,
    MediaKind,
    Property,
    Quote,
    QuoteRequest,
    Report,
    Role,
    Severity,
    Signature,
    User,
)
from app.models.quote import QUOTE_ACCEPTED, QUOTE_SUBMITTED, REQUEST_ACCEPTED, REQUEST_OPEN
from app.routers.people import _new_invite
from app.schemas.admin import (
    AccountRow,
    Accounts,
    CompanyInsights,
    Count,
    ManagerCreated,
    ManagerIn,
    ManagerRow,
    MonthCount,
    PeopleCounts,
)

router = APIRouter(prefix="/admin", tags=["admin"])
cto = require_roles(Role.cto)
OPEN = [InspectionStatus.draft, InspectionStatus.in_progress, InspectionStatus.in_review]
DEMO_ONLY = HTTPException(status.HTTP_403_FORBIDDEN, detail="Disabled in the demo: sign in with a real CTO account")


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def _managers(db: Session, me: User) -> list[User]:
    return list(db.scalars(select(User).where(User.id.in_(managers_in_scope(me))).order_by(User.name)))


def _people_ids(db: Session, manager_ids: list[int]) -> set[int]:
    """Landlords and tradespeople working with these managers."""
    return set(db.scalars(select(ManagerPerson.person_id).where(ManagerPerson.manager_id.in_(manager_ids))))


def _status(u: User) -> str:
    if u.suspended_at is not None:
        return "suspended"
    return "invited" if u.activated_at is None else "active"


# ---------- Insights ----------
@router.get("/insights", response_model=CompanyInsights)
def insights(me: User = Depends(cto), db: Session = Depends(get_db)) -> CompanyInsights:
    managers = _managers(db, me)
    manager_ids = [m.id for m in managers]
    props = list(db.scalars(select(Property).where(Property.manager_id.in_(manager_ids))))
    prop_ids = [p.id for p in props]
    inspections = list(db.scalars(select(Inspection).where(Inspection.property_id.in_(prop_ids))))
    insp_ids = [i.id for i in inspections]
    findings = list(db.scalars(select(Finding).where(Finding.inspection_id.in_(insp_ids))))
    reports = list(db.scalars(select(Report).where(Report.inspection_id.in_(insp_ids))))
    signed = set(db.scalars(select(Signature.report_id).where(Signature.report_id.in_([r.id for r in reports]))))
    requests = list(db.scalars(select(QuoteRequest).where(QuoteRequest.finding_id.in_([f.id for f in findings]))))
    quotes = list(db.scalars(select(Quote).where(Quote.request_id.in_([r.id for r in requests]))))
    jobs = list(db.scalars(select(AnalysisJob).where(AnalysisJob.inspection_id.in_(insp_ids))))

    live = [q.amount_pence for q in quotes if q.status in (QUOTE_SUBMITTED, QUOTE_ACCEPTED)]
    accepted = [q.amount_pence for q in quotes if q.status == QUOTE_ACCEPTED]
    waits = [
        (_aware(r.accepted_at) - _aware(r.created_at)).total_seconds() / 86400
        for r in requests
        if r.status == REQUEST_ACCEPTED and r.accepted_at and r.created_at
    ]

    # People: managers in scope, and the landlords and tradespeople working with them.
    people = [*managers, *db.scalars(select(User).where(User.id.in_(_people_ids(db, manager_ids))))]
    people_counts = []
    for role in (Role.manager, Role.landlord, Role.trade):
        c = Counter(_status(u) for u in people if u.role == role)
        people_counts.append(PeopleCounts(role=role.value, active=c["active"], invited=c["invited"], suspended=c["suspended"]))

    # The last six months, oldest first.
    now = datetime.now(UTC)
    months = []
    for back in range(5, -1, -1):
        y, m = divmod(now.year * 12 + now.month - 1 - back, 12)
        key = f"{y}-{m + 1:02d}"
        months.append(
            MonthCount(
                month=key,
                inspections=sum(1 for i in inspections if _aware(i.created_at).strftime("%Y-%m") == key),
                findings=sum(1 for f in findings if _aware(f.created_at).strftime("%Y-%m") == key),
            )
        )

    month_key = now.strftime("%Y-%m")
    rows = []
    for mgr in managers:
        mine = {p.id for p in props if p.manager_id == mgr.id}
        insp_mine = [i for i in inspections if i.property_id in mine]
        open_insp = {i.id for i in insp_mine if i.status in OPEN}
        insp_all = {i.id for i in insp_mine}
        finding_ids = {f.id for f in findings if f.inspection_id in insp_all}
        rows.append(
            ManagerRow(
                id=mgr.id,
                name=mgr.name,
                properties=len(mine),
                inspections_this_month=sum(1 for i in insp_mine if _aware(i.created_at).strftime("%Y-%m") == month_key),
                findings_to_review=sum(
                    1 for f in findings if f.inspection_id in open_insp and f.status == FindingStatus.open
                ),
                quotes_waiting=sum(
                    1
                    for r in requests
                    if r.finding_id in finding_ids
                    and r.status == REQUEST_OPEN
                    and any(q.request_id == r.id and q.status == QUOTE_SUBMITTED for q in quotes)
                ),
            )
        )

    pictures = db.scalar(
        select(func.count())
        .select_from(Media)
        .where(
            Media.inspection_id.in_(insp_ids),
            Media.kind.in_([MediaKind.photo, MediaKind.frame]),
            Media.analysed_at.is_not(None),
        )
    ) or 0
    insp_status = Counter(i.status.value for i in inspections)
    severity = Counter(f.severity.value for f in findings)
    f_status = Counter(f.status.value for f in findings)
    providers = Counter(j.provider for j in jobs if j.status.value == "ready")
    return CompanyInsights(
        demo=me.is_demo,
        properties=len(props),
        inspections_by_status=[Count(label=s.value, count=insp_status[s.value]) for s in InspectionStatus],
        reports=len(reports),
        reports_signed=len(signed),
        findings_by_severity=[Count(label=s.value, count=severity[s.value]) for s in Severity],
        findings_by_status=[Count(label=s.value, count=f_status[s.value]) for s in FindingStatus],
        top_issues=[Count(label=k, count=v) for k, v in Counter(f.item for f in findings).most_common(5)],
        quote_requests_open=sum(1 for r in requests if r.status == REQUEST_OPEN),
        quote_requests_accepted=sum(1 for r in requests if r.status == REQUEST_ACCEPTED),
        average_quote_pence=round(sum(live) / len(live)) if live else None,
        accepted_value_pence=sum(accepted),
        average_days_to_accept=round(sum(waits) / len(waits), 1) if waits else None,
        people=people_counts,
        ai_jobs=[Count(label=k, count=v) for k, v in sorted(providers.items())],
        pictures_analysed=pictures,
        ai_jobs_failed=sum(1 for j in jobs if j.status.value == "failed"),
        months=months,
        managers=rows,
    )


# ---------- Accounts ----------
def _row(db: Session, me: User, u: User, links: dict[int, list[str]]) -> AccountRow:
    return AccountRow(
        id=u.id,
        name=u.name,
        email=u.email,
        role=u.role,
        status=_status(u),
        works_with=links.get(u.id, []),
        created_at=u.created_at,
        is_demo=u.is_demo,
        can_suspend=not me.is_demo and not u.is_demo and u.role != Role.cto and u.id != me.id,
    )


def _in_scope(db: Session, me: User) -> tuple[list[User], dict[int, list[str]]]:
    managers = _managers(db, me)
    names = {m.id: m.name for m in managers}
    links: dict[int, list[str]] = {}
    for mp in db.scalars(select(ManagerPerson).where(ManagerPerson.manager_id.in_(names))):
        links.setdefault(mp.person_id, []).append(names[mp.manager_id])
    others = db.scalars(
        select(User).where(
            or_(User.id.in_(links), User.role == Role.cto if not me.is_demo else User.id == me.id)
        )
    )
    users = {u.id: u for u in [*managers, *others]}
    order = {Role.cto: 0, Role.manager: 1, Role.landlord: 2, Role.trade: 3}
    return sorted(users.values(), key=lambda u: (order[u.role], u.name.lower())), links


@router.get("/accounts", response_model=Accounts)
def accounts(me: User = Depends(cto), db: Session = Depends(get_db)) -> Accounts:
    users, links = _in_scope(db, me)
    return Accounts(can_manage=not me.is_demo, accounts=[_row(db, me, u, links) for u in users])


def _target(db: Session, me: User, account_id: int) -> tuple[User, dict[int, list[str]]]:
    if me.is_demo:
        raise DEMO_ONLY
    users, links = _in_scope(db, me)
    target = next((u for u in users if u.id == account_id), None)
    if target is None:
        raise NOT_FOUND
    if target.role == Role.cto:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="A CTO account can't be suspended")
    if target.is_demo:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="The demo accounts can't be suspended")
    return target, links


@router.post("/accounts/{account_id}/suspend", response_model=AccountRow)
def suspend(account_id: int, me: User = Depends(cto), db: Session = Depends(get_db)) -> AccountRow:
    """Blocks sign-in for everyone, everywhere, until reactivated. Their work and history stay."""
    target, links = _target(db, me, account_id)
    if target.suspended_at is None:
        target.suspended_at = datetime.now(UTC)
        db.commit()
    return _row(db, me, target, links)


@router.post("/accounts/{account_id}/reactivate", response_model=AccountRow)
def reactivate(account_id: int, me: User = Depends(cto), db: Session = Depends(get_db)) -> AccountRow:
    target, links = _target(db, me, account_id)
    target.suspended_at = None
    db.commit()
    return _row(db, me, target, links)


@router.post("/managers", response_model=ManagerCreated, status_code=status.HTTP_201_CREATED)
def add_manager(body: ManagerIn, me: User = Depends(cto), db: Session = Depends(get_db)) -> ManagerCreated:
    """A new property manager with a one-time link to set their password (like the People page)."""
    if me.is_demo:
        raise DEMO_ONLY
    email = body.email.lower()
    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="This email already has a PandaView account")
    person = User(
        email=email,
        password_hash="",
        name=body.name.strip(),
        role=Role.manager,
        phone=(body.phone or "").strip() or None,
        created_by=me.id,
    )
    db.add(person)
    db.flush()
    # The column defaults to "now" for seeded accounts; a new manager can't sign in until they set a password.
    db.execute(update(User).where(User.id == person.id).values(activated_at=None))
    link = _new_invite(db, me, person)
    db.commit()
    db.refresh(person)
    return ManagerCreated(
        account=_row(db, me, person, {}), invite_token=link.invite_token, invite_expires_at=link.invite_expires_at
    )
