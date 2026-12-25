"""Reports (M7, D-021): create a frozen report of a completed inspection, read it, share it through
private read-only links, sign it, and revoke links.

- The manager who owns the property creates the report and manages its links.
- That property's landlord can read and sign it in the app.
- Anyone holding an active link can read and sign it, without an account.
Unknown, revoked and expired links all look the same: 404.
"""

import base64
import binascii
import hashlib
import io
import json
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Response, status
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.access import NOT_FOUND, get_inspection, visible_properties
from app.db import get_db
from app.deps import require_roles
from app.models import (
    Finding,
    Inspection,
    InspectionStatus,
    Media,
    MediaKind,
    Property,
    Report,
    Role,
    ShareLink,
    Signature,
    User,
)
from app.routers.media import ready_media
from app.schemas.report import (
    ReportEvidence,
    ReportFinding,
    ReportOut,
    ReportRoom,
    ReportSignature,
    ShareLinkCreated,
    ShareLinkIn,
    ShareLinkOut,
    SignIn,
)
from app.storage import get_storage

router = APIRouter(tags=["reports"])
reader = require_roles(Role.manager, Role.landlord, Role.cto)
manager = require_roles(Role.manager)
landlord = require_roles(Role.landlord)

SEVERITY_ORDER = {"urgent": 0, "high": 1, "medium": 2, "low": 3}
PHOTOS_PER_ROOM = 6
LINK_GONE = HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="This link is no longer available")
MAX_SIGNATURE_BYTES = 250_000
PUBLIC_HEADERS = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer", "X-Robots-Tag": "noindex, nofollow"}


def _now() -> datetime:
    return datetime.now(UTC)


def _aware(dt: datetime) -> datetime:
    """SQLite returns naive datetimes; everything is stored in UTC."""
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


# ---------- Snapshot ----------
def _nearest_frame(media: list[Media], video: Media, t: float | None) -> Media | None:
    frames = [m for m in media if m.kind == MediaKind.frame and m.parent_video_id == video.id]
    if not frames:
        return None
    return min(frames, key=lambda f: abs((f.timestamp_s or 0) - (t or 0)))


def build_snapshot(db: Session, insp: Inspection) -> dict:
    """Everything the report shows, frozen at creation. Files are referenced by storage key."""
    prop = insp.property
    media = ready_media(insp)
    by_id = {m.id: m for m in media}
    used: dict[int, dict] = {}

    def ref(m: Media, thumb: Media | None = None) -> int:
        used[m.id] = {
            "kind": m.kind.value,
            "timestamp_s": m.timestamp_s,
            "key": m.storage_key,
            # a video shows the frame nearest the moment; anything without a thumbnail shows itself
            "thumb_key": (thumb or m).thumb_key or (thumb or m).storage_key,
        }
        return m.id

    findings = sorted(
        db.scalars(select(Finding).where(Finding.inspection_id == insp.id)),
        key=lambda f: (SEVERITY_ORDER[f.severity.value], f.id),
    )
    finding_rows = []
    for f in findings:
        ev = by_id.get(f.evidence_media_id) if f.evidence_media_id else None
        ev_id = None
        if ev is not None:
            thumb = _nearest_frame(media, ev, f.evidence_timestamp_s) if ev.kind == MediaKind.video else None
            ev_id = ref(ev, thumb)
        finding_rows.append(
            {
                "room_id": f.room_id,
                "item": f.item,
                "condition": f.condition,
                "severity": f.severity.value,
                "recommended_action": f.recommended_action,
                "source": f.source.value,
                "edited": f.edited_by is not None,
                "evidence": ev_id,
                "evidence_timestamp_s": f.evidence_timestamp_s,
            }
        )

    stills = [m for m in media if m.kind in (MediaKind.photo, MediaKind.frame)]
    room_ids = [r.id for r in prop.rooms] + [None]
    photos: dict[str, list[int]] = {}
    for rid in room_ids:
        in_room = sorted((m for m in stills if m.room_id == rid), key=lambda m: m.kind != MediaKind.photo)
        photos[str(rid)] = [ref(m) for m in in_room[:PHOTOS_PER_ROOM]]

    manager_user = db.get(User, prop.manager_id)
    landlord_user = db.get(User, prop.landlord_id) if prop.landlord_id else None
    return {
        "property_name": prop.name,
        "address": prop.address,
        "inspection_type": insp.type.value,
        "started_at": insp.created_at.isoformat(),
        "completed_at": insp.updated_at.isoformat(),
        "manager_name": manager_user.name if manager_user else None,
        "landlord_name": landlord_user.name if landlord_user else None,
        "rooms": [{"id": r.id, "name": r.name, "kind": r.kind.value} for r in prop.rooms],
        "findings": finding_rows,
        "photos": photos,
        "media": {str(k): v for k, v in used.items()},
    }


# ---------- Output ----------
def _link_status(link: ShareLink) -> str:
    if link.revoked_at is not None:
        return "revoked"
    if _aware(link.expires_at) <= _now():
        return "expired"
    return "active"


def _link_out(link: ShareLink) -> dict:
    return {
        "id": link.id,
        "label": link.label,
        "created_at": link.created_at,
        "expires_at": link.expires_at,
        "revoked_at": link.revoked_at,
        "last_opened_at": link.last_opened_at,
        "open_count": link.open_count,
        "status": _link_status(link),
        "signatures": sum(1 for s in link.report.signatures if s.share_link_id == link.id),
    }


def report_out(report: Report, *, user: User | None = None, can_sign: bool = False) -> ReportOut:
    snap = json.loads(report.snapshot_json)
    storage = get_storage()

    def evidence(media_id: int | None, t: float | None = None) -> ReportEvidence | None:
        m = snap["media"].get(str(media_id)) if media_id is not None else None
        if not m:
            return None
        return ReportEvidence(
            kind=m["kind"],
            timestamp_s=t if t is not None else m["timestamp_s"],
            url=storage.signed_url(m["key"]),
            thumb_url=storage.signed_url(m["thumb_key"]),
        )

    def room(rid: int | None, name: str, kind: str | None) -> ReportRoom:
        return ReportRoom(
            id=rid,
            name=name,
            kind=kind,
            findings=[
                ReportFinding(**{k: f[k] for k in ("item", "condition", "severity", "recommended_action", "source", "edited")},
                              evidence=evidence(f["evidence"], f["evidence_timestamp_s"]))
                for f in snap["findings"]
                if f["room_id"] == rid
            ],
            photos=[e for e in (evidence(mid) for mid in snap["photos"].get(str(rid), [])) if e],
        )

    known = {r["id"] for r in snap["rooms"]}
    rooms = [room(r["id"], r["name"], r["kind"]) for r in snap["rooms"]]
    # Findings whose room was later removed, and whole-property findings, go under "Whole property".
    for f in snap["findings"]:
        if f["room_id"] is not None and f["room_id"] not in known:
            f["room_id"] = None
    whole = room(None, "Whole property", None)
    if whole.findings or whole.photos:
        rooms.append(whole)

    counts = {s: 0 for s in SEVERITY_ORDER}
    for f in snap["findings"]:
        counts[f["severity"]] += 1

    is_owner = user is not None and user.role == Role.manager
    return ReportOut(
        id=report.id,
        inspection_id=report.inspection_id,
        created_at=report.created_at,
        property_name=snap["property_name"],
        address=snap["address"],
        inspection_type=snap["inspection_type"],
        started_at=snap["started_at"],
        completed_at=snap["completed_at"],
        manager_name=snap["manager_name"],
        landlord_name=snap["landlord_name"],
        severity_counts=counts,
        rooms=rooms,
        signatures=[
            ReportSignature(
                name=s.name,
                signed_at=s.signed_at,
                via="app" if s.user_id is not None and s.share_link_id is None else "link",
                image_url=storage.signed_url(s.image_key) if s.image_key else None,
            )
            for s in report.signatures
        ],
        links=[ShareLinkOut(**_link_out(link)) for link in report.links] if is_owner else None,
        can_sign=can_sign,
    )


def _landlord_can_sign(report: Report, user: User, prop: Property) -> bool:
    return (
        user.role == Role.landlord
        and prop.landlord_id == user.id
        and not any(s.user_id == user.id for s in report.signatures)
    )


def _get_report(db: Session, user: User, report_id: int, *, write: bool = False) -> tuple[Report, Inspection]:
    report = db.get(Report, report_id)
    if report is None:
        raise NOT_FOUND
    insp = get_inspection(db, user, report.inspection_id, write=write)
    return report, insp


def _out_for(report: Report, insp: Inspection, user: User) -> ReportOut:
    return report_out(report, user=user, can_sign=_landlord_can_sign(report, user, insp.property))


# ---------- Signed-in routes ----------
class ReportListItem(BaseModel):
    id: int
    inspection_id: int
    property_id: int
    property_name: str
    inspection_type: str
    created_at: datetime
    signed_by_me: bool
    signatures: int


@router.get("/reports", response_model=list[ReportListItem])
def list_reports(user: User = Depends(reader), db: Session = Depends(get_db)) -> list[ReportListItem]:
    prop_ids = visible_properties(user).with_only_columns(Property.id).scalar_subquery()
    q = (
        select(Report, Inspection, Property)
        .join(Inspection, Report.inspection_id == Inspection.id)
        .join(Property, Inspection.property_id == Property.id)
        .where(Property.id.in_(prop_ids))
        .order_by(Report.created_at.desc(), Report.id.desc())
    )
    return [
        ReportListItem(
            id=r.id,
            inspection_id=i.id,
            property_id=p.id,
            property_name=p.name,
            inspection_type=i.type.value,
            created_at=r.created_at,
            signed_by_me=any(s.user_id == user.id for s in r.signatures),
            signatures=len(r.signatures),
        )
        for r, i, p in db.execute(q)
    ]


@router.post("/inspections/{inspection_id}/report", response_model=ReportOut)
def create_report(
    inspection_id: int, response: Response, user: User = Depends(manager), db: Session = Depends(get_db)
) -> ReportOut:
    """Create the report once the inspection is completed. Asking again returns the same report."""
    insp = get_inspection(db, user, inspection_id, write=True)
    if insp.status != InspectionStatus.completed:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Complete the inspection before creating its report")
    report = db.scalar(select(Report).where(Report.inspection_id == insp.id))
    if report is None:
        report = Report(inspection_id=insp.id, snapshot_json=json.dumps(build_snapshot(db, insp)), created_by=user.id)
        db.add(report)
        db.commit()
        db.refresh(report)
        response.status_code = status.HTTP_201_CREATED
    return _out_for(report, insp, user)


@router.get("/inspections/{inspection_id}/report", response_model=ReportOut)
def report_for_inspection(inspection_id: int, user: User = Depends(reader), db: Session = Depends(get_db)) -> ReportOut:
    insp = get_inspection(db, user, inspection_id)
    report = db.scalar(select(Report).where(Report.inspection_id == insp.id))
    if report is None:
        raise NOT_FOUND
    return _out_for(report, insp, user)


@router.get("/reports/{report_id}", response_model=ReportOut)
def read_report(report_id: int, user: User = Depends(reader), db: Session = Depends(get_db)) -> ReportOut:
    report, insp = _get_report(db, user, report_id)
    return _out_for(report, insp, user)


@router.post("/reports/{report_id}/links", response_model=ShareLinkCreated, status_code=status.HTTP_201_CREATED)
def create_link(
    report_id: int, body: ShareLinkIn, user: User = Depends(manager), db: Session = Depends(get_db)
) -> ShareLinkCreated:
    report, _ = _get_report(db, user, report_id, write=True)
    token = secrets.token_urlsafe(32)  # 256 bits of randomness
    link = ShareLink(
        report_id=report.id,
        token_hash=hash_token(token),
        label=(body.label or "").strip() or None,
        expires_at=_now() + timedelta(days=body.days),
        created_by=user.id,
        open_count=0,
    )
    db.add(link)
    db.commit()
    db.refresh(link)
    return ShareLinkCreated(**_link_out(link), token=token)


@router.post("/share-links/{link_id}/revoke", response_model=ShareLinkOut)
def revoke_link(link_id: int, user: User = Depends(manager), db: Session = Depends(get_db)) -> ShareLinkOut:
    link = db.get(ShareLink, link_id)
    if link is None:
        raise NOT_FOUND
    _get_report(db, user, link.report_id, write=True)
    if link.revoked_at is None:
        link.revoked_at = _now()
        db.commit()
        db.refresh(link)
    return ShareLinkOut(**_link_out(link))


def _save_signature_image(report: Report, data_url: str | None) -> str | None:
    if not data_url:
        return None
    prefix = "data:image/png;base64,"
    if not data_url.startswith(prefix):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="The signature must be a PNG image")
    try:
        raw = base64.b64decode(data_url[len(prefix):], validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="The signature image is damaged") from None
    if len(raw) > MAX_SIGNATURE_BYTES:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="The signature image is too large")
    try:
        img = Image.open(io.BytesIO(raw))
        if img.format != "PNG" or img.width > 2000 or img.height > 1000:
            raise ValueError
        img.load()
    except (UnidentifiedImageError, ValueError, OSError):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="The signature must be a PNG image") from None
    out = io.BytesIO()
    img.convert("RGBA").save(out, format="PNG", optimize=True)  # re-encode: drops anything hidden in the file
    key = f"reports/{report.id}/signatures/{uuid.uuid4().hex}.png"
    get_storage().save(key, out.getvalue(), "image/png")
    return key


def _sign(db: Session, report: Report, body: SignIn, *, user: User | None, link: ShareLink | None) -> None:
    name = " ".join(body.name.split())
    if len(name) < 2:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Type your full name")
    key = _save_signature_image(report, body.signature_png)
    db.add(
        Signature(
            report_id=report.id,
            share_link_id=link.id if link else None,
            user_id=user.id if user else None,
            name=name,
            image_key=key,
            signed_at=_now(),
        )
    )
    db.commit()
    db.refresh(report)


@router.post("/reports/{report_id}/sign", response_model=ReportOut)
def sign_in_app(report_id: int, body: SignIn, user: User = Depends(landlord), db: Session = Depends(get_db)) -> ReportOut:
    """The property's landlord acknowledges the report (once)."""
    report, insp = _get_report(db, user, report_id)
    if not _landlord_can_sign(report, user, insp.property):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="You have already signed this report")
    _sign(db, report, body, user=user, link=None)
    return _out_for(report, insp, user)


def signature_keys(db: Session, inspection_ids: list[int]) -> list[str]:
    """Stored signature images of these inspections' reports, to remove with them."""
    q = (
        select(Signature.image_key)
        .join(Report, Signature.report_id == Report.id)
        .where(Report.inspection_id.in_(inspection_ids), Signature.image_key.is_not(None))
    )
    return [k for k in db.scalars(q) if k]


# ---------- Public (share link) routes ----------
def _active_link(db: Session, token: str) -> ShareLink:
    if not 20 <= len(token) <= 100:
        raise LINK_GONE
    link = db.scalar(select(ShareLink).where(ShareLink.token_hash == hash_token(token)))
    if link is None or _link_status(link) != "active":
        raise LINK_GONE
    return link


@router.get("/public/reports/{token}", response_model=ReportOut)
def read_shared(token: str, response: Response, db: Session = Depends(get_db)) -> ReportOut:
    link = _active_link(db, token)
    link.open_count += 1
    link.last_opened_at = _now()
    db.commit()
    response.headers.update(PUBLIC_HEADERS)
    return report_out(link.report, can_sign=True)


@router.post("/public/reports/{token}/sign", response_model=ReportOut)
def sign_shared(token: str, body: SignIn, response: Response, db: Session = Depends(get_db)) -> ReportOut:
    link = _active_link(db, token)
    _sign(db, link.report, body, user=None, link=link)
    response.headers.update(PUBLIC_HEADERS)
    return report_out(link.report, can_sign=False)
