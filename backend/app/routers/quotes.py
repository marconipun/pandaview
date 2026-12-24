"""Trade quotes (M8, D-013, D-022).

- The property's manager turns a finding of a completed inspection into a quote request and invites tradespeople.
- An invited tradesperson sees only that job, sends or changes a quote, and never sees other quotes.
- The manager and the property's landlord compare the quotes; the manager can mark one "Recommended".
- The manager or the landlord accepts one. The first acceptance wins: the others are declined and the finding
  moves to "quote accepted". The manager marks it resolved once the work is done.
- Each tradesperson has a private message thread with the manager on the request; the landlord can read it.
Anything a user may not see returns 404.
"""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.access import NOT_FOUND, get_inspection, visible_properties
from app.db import get_db
from app.deps import get_current_user, require_roles
from app.models import (
    Finding,
    FindingStatus,
    Inspection,
    InspectionStatus,
    Media,
    MediaKind,
    Property,
    Quote,
    QuoteInvite,
    QuoteMessage,
    QuoteRequest,
    Role,
    Room,
    User,
)
from app.models.quote import (
    QUOTE_ACCEPTED,
    QUOTE_DECLINED,
    QUOTE_SUBMITTED,
    QUOTE_WITHDRAWN,
    REQUEST_ACCEPTED,
    REQUEST_OPEN,
)
from app.people import my_people, trade_request_ids, works_with
from app.schemas.property import FindingOut
from app.schemas.quote import (
    InviteOut,
    JobFinding,
    MessageIn,
    MessageOut,
    QuoteIn,
    QuoteOut,
    QuoteRequestIn,
    QuoteRequestListItem,
    QuoteRequestOut,
    TradeJobOut,
    TradeOut,
)
from app.schemas.report import ReportEvidence
from app.storage import get_storage

router = APIRouter(tags=["quotes"])
manager = require_roles(Role.manager)
trade = require_roles(Role.trade)
LIVE = (QUOTE_SUBMITTED, QUOTE_ACCEPTED)  # quotes that count; withdrawn and declined ones don't


def _now() -> datetime:
    return datetime.now(UTC)


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, detail=detail)


# ---------- Loading with access checks ----------
def _parts(db: Session, req: QuoteRequest) -> tuple[Finding, Inspection, Property]:
    finding = db.get(Finding, req.finding_id)
    insp = db.get(Inspection, finding.inspection_id)
    return finding, insp, insp.property


def _for_reader(db: Session, user: User, request_id: int, *, write: bool = False) -> QuoteRequest:
    """Manager or landlord of the property (write: the manager)."""
    req = db.get(QuoteRequest, request_id)
    if req is None:
        raise NOT_FOUND
    finding = db.get(Finding, req.finding_id)
    get_inspection(db, user, finding.inspection_id, write=write)
    return req


def _invited(req: QuoteRequest, trade_id: int) -> bool:
    return any(i.trade_id == trade_id for i in req.invites)


def _for_trade(db: Session, user: User, request_id: int) -> QuoteRequest:
    """Invited, by a manager who still has them on their list (not paused or removed)."""
    req = db.get(QuoteRequest, request_id)
    if req is None or not _invited(req, user.id):
        raise NOT_FOUND
    _, _, prop = _parts(db, req)
    if not works_with(db, prop.manager_id, user.id):
        raise NOT_FOUND
    return req


def _my_quote(req: QuoteRequest, trade_id: int) -> Quote | None:
    return next((q for q in req.quotes if q.trade_id == trade_id), None)


# ---------- Output ----------
def _evidence(db: Session, finding: Finding) -> ReportEvidence | None:
    m = db.get(Media, finding.evidence_media_id) if finding.evidence_media_id else None
    if m is None:
        return None
    thumb = m
    if m.kind == MediaKind.video:  # show the frame nearest the moment
        frames = db.scalars(select(Media).where(Media.parent_video_id == m.id)).all()
        if frames:
            thumb = min(frames, key=lambda f: abs((f.timestamp_s or 0) - (finding.evidence_timestamp_s or 0)))
    storage = get_storage()
    return ReportEvidence(
        kind=m.kind.value,
        timestamp_s=finding.evidence_timestamp_s,
        url=storage.signed_url(m.storage_key or ""),
        thumb_url=storage.signed_url(thumb.thumb_key or thumb.storage_key or ""),
    )


def _room_name(db: Session, finding: Finding) -> str:
    room = db.get(Room, finding.room_id) if finding.room_id else None
    return room.name if room else "Whole property"


def _job_finding(db: Session, finding: Finding) -> JobFinding:
    return JobFinding(
        id=finding.id,
        item=finding.item,
        condition=finding.condition,
        severity=finding.severity,
        recommended_action=finding.recommended_action,
        room_name=_room_name(db, finding),
        evidence=_evidence(db, finding),
    )


def _trade_out(u: User, *, contact: bool) -> TradeOut:
    return TradeOut(
        id=u.id, name=u.name, trade_type=u.trade_type, phone=u.phone if contact else None, email=u.email if contact else None
    )


def _quote_out(q: Quote) -> QuoteOut:
    return QuoteOut(
        id=q.id,
        trade_id=q.trade_id,
        amount_pence=q.amount_pence,
        days=q.days,
        earliest_start=q.earliest_start,
        message=q.message,
        status=q.status,
        recommended=q.recommended,
        created_at=q.created_at,
        updated_at=q.updated_at,
    )


def _messages(db: Session, req: QuoteRequest, trade_id: int) -> list[MessageOut]:
    out = []
    for m in req.messages:
        if m.trade_id != trade_id:
            continue
        sender = db.get(User, m.sender_id) if m.sender_id else None
        out.append(
            MessageOut(
                id=m.id,
                sender_name=sender.name if sender else "Former user",
                from_trade=m.sender_id == trade_id,
                body=m.body,
                created_at=m.created_at,
            )
        )
    return out


def _can_accept(req: QuoteRequest, prop: Property, user: User) -> bool:
    if req.status != REQUEST_OPEN or not any(q.status == QUOTE_SUBMITTED for q in req.quotes):
        return False
    return (user.role == Role.manager and prop.manager_id == user.id) or (
        user.role == Role.landlord and prop.landlord_id == user.id
    )


def request_out(db: Session, req: QuoteRequest, user: User) -> QuoteRequestOut:
    finding, insp, prop = _parts(db, req)
    accepted_by = db.get(User, req.accepted_by) if req.accepted_by else None
    invites = []
    for inv in req.invites:
        t = db.get(User, inv.trade_id)
        q = _my_quote(req, inv.trade_id)
        invites.append(
            InviteOut(
                trade=_trade_out(t, contact=True),
                quote=_quote_out(q) if q else None,
                messages=_messages(db, req, inv.trade_id),
            )
        )
    # Cheapest live quote first, then the ones still waiting, withdrawn and declined last.
    rank = {QUOTE_ACCEPTED: 0, QUOTE_SUBMITTED: 0, None: 1, QUOTE_WITHDRAWN: 2, QUOTE_DECLINED: 2}
    invites.sort(key=lambda i: (rank[i.quote.status if i.quote else None], i.quote.amount_pence if i.quote else 0))
    return QuoteRequestOut(
        id=req.id,
        status=req.status,
        property_id=prop.id,
        property_name=prop.name,
        inspection_id=insp.id,
        finding=_job_finding(db, finding),
        note=req.note,
        needed_by=req.needed_by,
        created_at=req.created_at,
        accepted_by_name=accepted_by.name if accepted_by else None,
        accepted_at=req.accepted_at,
        invites=invites,
        can_manage=user.role == Role.manager and prop.manager_id == user.id,
        can_accept=_can_accept(req, prop, user),
        finding_status=finding.status.value,
    )


def job_out(db: Session, req: QuoteRequest, user: User) -> TradeJobOut:
    finding, _, prop = _parts(db, req)
    q = _my_quote(req, user.id)
    won = q is not None and q.status == QUOTE_ACCEPTED
    outcome = "accepted" if won else "declined" if req.status == REQUEST_ACCEPTED else "waiting"
    return TradeJobOut(
        id=req.id,
        status=req.status,
        property_name=prop.name,
        address=prop.address if won else None,
        finding=_job_finding(db, finding),
        note=req.note,
        needed_by=req.needed_by,
        created_at=req.created_at,
        manager=_trade_out(db.get(User, prop.manager_id), contact=True),
        quote=_quote_out(q) if q else None,
        messages=_messages(db, req, user.id),
        outcome=outcome,
    )


# ---------- Manager: tradespeople and requests ----------
@router.get("/trades", response_model=list[TradeOut])
def list_trades(user: User = Depends(manager), db: Session = Depends(get_db)) -> list[TradeOut]:
    """Tradespeople the manager can invite: their own, from the People page (not paused)."""
    return [_trade_out(u, contact=False) for u in my_people(db, user.id, Role.trade)]


@router.post("/findings/{finding_id}/quote-request", response_model=QuoteRequestOut)
def request_quotes(
    finding_id: int, body: QuoteRequestIn, user: User = Depends(manager), db: Session = Depends(get_db)
) -> QuoteRequestOut:
    """Create the finding's quote request, or invite more tradespeople to it."""
    finding = db.get(Finding, finding_id)
    if finding is None:
        raise NOT_FOUND
    insp = get_inspection(db, user, finding.inspection_id, write=True)
    if insp.status != InspectionStatus.completed:
        raise _conflict("Complete the inspection before requesting quotes")
    trades = db.scalars(select(User).where(User.id.in_(body.trade_ids), User.role == Role.trade)).all()
    if len(trades) != len(set(body.trade_ids)) or not all(works_with(db, user.id, t.id) for t in trades):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Choose tradespeople from the list")

    req = db.scalar(select(QuoteRequest).where(QuoteRequest.finding_id == finding.id))
    if req is None:
        if finding.status != FindingStatus.open:
            raise _conflict("This finding is already dealt with")
        req = QuoteRequest(finding_id=finding.id, created_by=user.id, note=body.note or None, needed_by=body.needed_by)
        db.add(req)
        finding.status = FindingStatus.quote_requested
    elif req.status != REQUEST_OPEN:
        raise _conflict("A quote has already been accepted")
    else:
        if body.note is not None:
            req.note = body.note or None
        if body.needed_by is not None:
            req.needed_by = body.needed_by
    for t in trades:
        if not _invited(req, t.id):
            req.invites.append(QuoteInvite(trade_id=t.id))
    db.commit()
    db.refresh(req)
    return request_out(db, req, user)


@router.get("/quote-requests", response_model=list[QuoteRequestListItem])
def list_requests(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[QuoteRequestListItem]:
    if user.role == Role.trade:
        reqs = db.scalars(
            select(QuoteRequest)
            .where(QuoteRequest.id.in_(trade_request_ids(user.id)))
            .order_by(QuoteRequest.created_at.desc(), QuoteRequest.id.desc())
        ).all()
    else:
        prop_ids = visible_properties(user).with_only_columns(Property.id).scalar_subquery()
        reqs = db.scalars(
            select(QuoteRequest)
            .join(Finding, QuoteRequest.finding_id == Finding.id)
            .join(Inspection, Finding.inspection_id == Inspection.id)
            .where(Inspection.property_id.in_(prop_ids))
            .order_by(QuoteRequest.created_at.desc(), QuoteRequest.id.desc())
        ).all()

    out = []
    for req in reqs:
        finding, _, prop = _parts(db, req)
        if user.role == Role.trade:
            mine = _my_quote(req, user.id)
            live = [mine] if mine and mine.status in LIVE else []
            if mine and mine.status == QUOTE_ACCEPTED:
                label = "Accepted"
            elif req.status == REQUEST_ACCEPTED:
                label = "Not chosen"
            elif live:
                label = "Quote sent"
            else:
                label = "Quote needed"
            needs_you = req.status == REQUEST_OPEN and not live
        else:
            live = [q for q in req.quotes if q.status in LIVE]
            if req.status == REQUEST_ACCEPTED:
                label = "Resolved" if finding.status == FindingStatus.resolved else "Accepted"
            else:
                label = f"{len(live)} quote{'' if len(live) == 1 else 's'}" if live else "Waiting for quotes"
            needs_you = req.status == REQUEST_OPEN and bool(live) and _can_accept(req, prop, user)
        out.append(
            QuoteRequestListItem(
                id=req.id,
                status=req.status,
                property_name=prop.name,
                item=finding.item,
                severity=finding.severity,
                room_name=_room_name(db, finding),
                created_at=req.created_at,
                quotes=len(live),
                lowest_pence=min((q.amount_pence for q in live), default=None),
                needs_you=needs_you,
                label=label,
            )
        )
    return out


@router.get("/quote-requests/{request_id}", response_model=QuoteRequestOut | TradeJobOut)
def read_request(
    request_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> QuoteRequestOut | TradeJobOut:
    if user.role == Role.trade:
        return job_out(db, _for_trade(db, user, request_id), user)
    return request_out(db, _for_reader(db, user, request_id), user)


# ---------- Tradesperson: quote ----------
@router.put("/quote-requests/{request_id}/my-quote", response_model=TradeJobOut)
def send_quote(
    request_id: int, body: QuoteIn, user: User = Depends(trade), db: Session = Depends(get_db)
) -> TradeJobOut:
    req = _for_trade(db, user, request_id)
    if req.status != REQUEST_OPEN:
        raise _conflict("A quote has already been accepted for this job")
    q = _my_quote(req, user.id)
    if q is None:
        q = Quote(request_id=req.id, trade_id=user.id, recommended=False)
        req.quotes.append(q)
    elif q.status == QUOTE_WITHDRAWN:
        q.recommended = False
    q.amount_pence = body.amount_pence
    q.days = body.days
    q.earliest_start = body.earliest_start
    q.message = body.message or None
    q.status = QUOTE_SUBMITTED
    q.updated_at = _now()
    db.commit()
    db.refresh(req)
    return job_out(db, req, user)


@router.post("/quote-requests/{request_id}/my-quote/withdraw", response_model=TradeJobOut)
def withdraw_quote(request_id: int, user: User = Depends(trade), db: Session = Depends(get_db)) -> TradeJobOut:
    req = _for_trade(db, user, request_id)
    q = _my_quote(req, user.id)
    if q is None or q.status != QUOTE_SUBMITTED or req.status != REQUEST_OPEN:
        raise _conflict("There is no open quote to withdraw")
    q.status = QUOTE_WITHDRAWN
    q.recommended = False
    q.updated_at = _now()
    db.commit()
    db.refresh(req)
    return job_out(db, req, user)


# ---------- Manager and landlord: recommend, accept, resolve ----------
def _quote_for_reader(db: Session, user: User, quote_id: int, *, write: bool = False) -> tuple[Quote, QuoteRequest]:
    q = db.get(Quote, quote_id)
    if q is None:
        raise NOT_FOUND
    return q, _for_reader(db, user, q.request_id, write=write)


@router.post("/quotes/{quote_id}/recommend", response_model=QuoteRequestOut)
def recommend(quote_id: int, user: User = Depends(manager), db: Session = Depends(get_db)) -> QuoteRequestOut:
    """Mark this quote as the manager's recommendation (again to unmark). One per request."""
    q, req = _quote_for_reader(db, user, quote_id, write=True)
    if req.status != REQUEST_OPEN or q.status != QUOTE_SUBMITTED:
        raise _conflict("Only an open quote can be recommended")
    turn_on = not q.recommended
    for other in req.quotes:
        other.recommended = False
    q.recommended = turn_on
    db.commit()
    db.refresh(req)
    return request_out(db, req, user)


@router.post("/quotes/{quote_id}/accept", response_model=QuoteRequestOut)
def accept(
    quote_id: int,
    user: User = Depends(require_roles(Role.manager, Role.landlord)),
    db: Session = Depends(get_db),
) -> QuoteRequestOut:
    """The manager or the property's landlord accepts a quote. The first acceptance wins."""
    q, req = _quote_for_reader(db, user, quote_id)  # read access: the manager or the linked landlord
    if q.status != QUOTE_SUBMITTED:
        raise _conflict("This quote can't be accepted")
    # Claim the request in one statement, so two people accepting at once can't both win.
    claimed = db.execute(
        update(QuoteRequest)
        .where(QuoteRequest.id == req.id, QuoteRequest.status == REQUEST_OPEN)
        .values(status=REQUEST_ACCEPTED, accepted_by=user.id, accepted_at=_now())
    ).rowcount
    if not claimed:
        db.rollback()
        raise _conflict("A quote has already been accepted")
    for other in req.quotes:
        if other.id == q.id:
            other.status = QUOTE_ACCEPTED
        elif other.status == QUOTE_SUBMITTED:
            other.status = QUOTE_DECLINED
    db.get(Finding, req.finding_id).status = FindingStatus.quote_accepted
    db.commit()
    db.refresh(req)
    return request_out(db, req, user)


@router.post("/findings/{finding_id}/resolve", response_model=FindingOut)
def resolve(finding_id: int, user: User = Depends(manager), db: Session = Depends(get_db)) -> Finding:
    """The work is done: the manager marks the finding resolved."""
    finding = db.get(Finding, finding_id)
    if finding is None:
        raise NOT_FOUND
    get_inspection(db, user, finding.inspection_id, write=True)
    if finding.status != FindingStatus.quote_accepted:
        raise _conflict("Accept a quote before marking the finding resolved")
    finding.status = FindingStatus.resolved
    db.commit()
    db.refresh(finding)
    return finding


# ---------- Messages ----------
@router.post("/quote-requests/{request_id}/messages", response_model=list[MessageOut], status_code=201)
def send_message(
    request_id: int, body: MessageIn, user: User = Depends(require_roles(Role.manager, Role.trade)),
    db: Session = Depends(get_db),
) -> list[MessageOut]:
    """The manager writes to one invited tradesperson; a tradesperson writes to the manager. Returns the thread."""
    if user.role == Role.trade:
        req = _for_trade(db, user, request_id)
        thread = user.id
    else:
        req = _for_reader(db, user, request_id, write=True)
        if body.trade_id is None or not _invited(req, body.trade_id):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Choose an invited tradesperson")
        thread = body.trade_id
    req.messages.append(QuoteMessage(trade_id=thread, sender_id=user.id, body=body.body))
    db.commit()
    db.refresh(req)
    return _messages(db, req, thread)
