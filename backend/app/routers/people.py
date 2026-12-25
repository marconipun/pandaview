"""People page (M6b): a manager's own landlords and tradespeople, and one-time 'set your password' links.

Safety rules (D-023), because one person can be on several managers' lists:
- details (name, email, phone, trade) can be changed only by the manager who added the person, and only until
  the person sets a password; after that the account is theirs (the manager keeps a private note);
- a new sign-in link can be made only for such a not-yet-active account, never for an active one;
- pausing or removing only affects this manager's list, never the person's account.
"""

import secrets
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.access import NOT_FOUND
from app.db import get_db
from app.deps import require_roles
from app.models import Invite, ManagerPerson, Property, Role, User
from app.people import link_of
from app.routers.reports import hash_token
from app.schemas.auth import TokenResponse, UserOut
from app.schemas.people import (
    InviteAccept,
    InviteInfo,
    InviteLink,
    PersonCreated,
    PersonIn,
    PersonRow,
    PersonUpdate,
)
from app.security import create_access_token, hash_password

router = APIRouter(tags=["people"])
manager = require_roles(Role.manager)

INVITE_DAYS = 7
LINK_GONE = HTTPException(status.HTTP_404_NOT_FOUND, detail="This link is no longer valid")


def _now() -> datetime:
    return datetime.now(UTC)


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, detail=detail)


def _can_edit(person: User, me: User) -> bool:
    return person.created_by == me.id and person.activated_at is None


def _my_properties(db: Session, me: User, person: User) -> list[str]:
    if person.role != Role.landlord:
        return []
    return list(
        db.scalars(
            select(Property.name)
            .where(Property.manager_id == me.id, Property.landlord_id == person.id)
            .order_by(Property.name)
        )
    )


def _row(db: Session, me: User, person: User, link: ManagerPerson) -> PersonRow:
    if link.paused_at is not None:
        state = "paused"
    elif person.activated_at is None:
        state = "invited"
    else:
        state = "active"
    return PersonRow(
        id=person.id,
        name=person.name,
        email=person.email,
        role=person.role,
        phone=person.phone,
        trade_type=person.trade_type,
        note=link.note,
        status=state,
        added_by_me=person.created_by == me.id,
        can_edit=_can_edit(person, me),
        properties=_my_properties(db, me, person),
        added_at=link.created_at,
    )


def _mine(db: Session, me: User, person_id: int) -> tuple[User, ManagerPerson]:
    link = link_of(db, me.id, person_id)
    person = db.get(User, person_id) if link else None
    if link is None or person is None:
        raise NOT_FOUND
    return person, link


def _new_invite(db: Session, me: User, person: User) -> InviteLink:
    """A fresh one-time link; any earlier unused link for this person stops working."""
    db.execute(delete(Invite).where(Invite.user_id == person.id, Invite.used_at.is_(None)))
    token = secrets.token_urlsafe(32)  # 256 bits
    expires = _now() + timedelta(days=INVITE_DAYS)
    db.add(Invite(user_id=person.id, token_hash=hash_token(token), created_by=me.id, expires_at=expires))
    return InviteLink(invite_token=token, invite_expires_at=expires)


# ---------- Manager ----------
@router.get("/people", response_model=list[PersonRow])
def list_people(me: User = Depends(manager), db: Session = Depends(get_db)) -> list[PersonRow]:
    rows = db.execute(
        select(User, ManagerPerson)
        .join(ManagerPerson, ManagerPerson.person_id == User.id)
        .where(ManagerPerson.manager_id == me.id)
        .order_by(User.role, User.name)
    ).all()
    return [_row(db, me, person, link) for person, link in rows]


@router.post("/people", response_model=PersonCreated, status_code=status.HTTP_201_CREATED)
def add_person(body: PersonIn, me: User = Depends(manager), db: Session = Depends(get_db)) -> PersonCreated:
    email = body.email.lower()
    role = Role(body.role)
    person = db.scalar(select(User).where(User.email == email))
    invite: InviteLink | None = None
    if person is not None:
        if person.role in (Role.manager, Role.cto):
            raise _conflict("This email belongs to a manager or admin, who can't be added as a person")
        if person.role != role:
            other = "landlord" if person.role == Role.landlord else "tradesperson"
            raise _conflict(f"This email already has a PandaView {other} account")
        if link_of(db, me.id, person.id):
            raise _conflict(f"{person.name} is already in your people")
        existing = True
    else:
        person = User(
            email=email,
            password_hash="",  # no password until they open their link
            name=body.name.strip(),
            role=role,
            phone=(body.phone or "").strip() or None,
            trade_type=((body.trade_type or "").strip() or None) if role == Role.trade else None,
            created_by=me.id,
        )
        db.add(person)
        db.flush()
        # The column defaults to "now" (everyone else is active); an invited account has no date yet.
        db.execute(update(User).where(User.id == person.id).values(activated_at=None))
        db.refresh(person)
        invite = _new_invite(db, me, person)
        existing = False
    link = ManagerPerson(manager_id=me.id, person_id=person.id, note=(body.note or "").strip() or None)
    db.add(link)
    try:
        db.commit()
    except IntegrityError:  # the same email added twice at once
        db.rollback()
        raise _conflict("That person was just added; refresh the page") from None
    db.refresh(link)
    return PersonCreated(
        person=_row(db, me, person, link),
        invite_token=invite.invite_token if invite else None,
        invite_expires_at=invite.invite_expires_at if invite else None,
        existing_account=existing,
    )


@router.patch("/people/{person_id}", response_model=PersonRow)
def update_person(
    person_id: int, body: PersonUpdate, me: User = Depends(manager), db: Session = Depends(get_db)
) -> PersonRow:
    person, link = _mine(db, me, person_id)
    fields = body.model_dump(exclude_unset=True)
    if "note" in fields:
        link.note = (fields.pop("note") or "").strip() or None
    if fields:
        if not _can_edit(person, me):
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                detail="Only their own account can change these details now; you can keep a note instead",
            )
        if "email" in fields and fields["email"]:
            email = fields["email"].lower()
            if email != person.email and db.scalar(select(User.id).where(User.email == email)):
                raise _conflict("Another PandaView account already uses this email")
            person.email = email
        if fields.get("name"):
            person.name = fields["name"].strip()
        if "phone" in fields:
            person.phone = (fields["phone"] or "").strip() or None
        if "trade_type" in fields and person.role == Role.trade:
            person.trade_type = (fields["trade_type"] or "").strip() or None
    db.commit()
    return _row(db, me, person, link)


@router.post("/people/{person_id}/invite", response_model=InviteLink)
def new_invite_link(person_id: int, me: User = Depends(manager), db: Session = Depends(get_db)) -> InviteLink:
    person, _ = _mine(db, me, person_id)
    if not _can_edit(person, me):
        # Never for an active account: that would let a manager take it over.
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, detail="Only for people you added who haven't set a password yet"
        )
    invite = _new_invite(db, me, person)
    db.commit()
    return invite


def _not_linked_landlord(db: Session, me: User, person: User, action: str) -> None:
    names = _my_properties(db, me, person)
    if names:
        raise _conflict(f"Unlink {person.name} from {', '.join(names)} before you {action} them")


@router.post("/people/{person_id}/pause", response_model=PersonRow)
def pause_person(person_id: int, me: User = Depends(manager), db: Session = Depends(get_db)) -> PersonRow:
    person, link = _mine(db, me, person_id)
    _not_linked_landlord(db, me, person, "pause")
    link.paused_at = link.paused_at or _now()
    db.commit()
    return _row(db, me, person, link)


@router.post("/people/{person_id}/resume", response_model=PersonRow)
def resume_person(person_id: int, me: User = Depends(manager), db: Session = Depends(get_db)) -> PersonRow:
    person, link = _mine(db, me, person_id)
    link.paused_at = None
    db.commit()
    return _row(db, me, person, link)


@router.delete("/people/{person_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_person(person_id: int, me: User = Depends(manager), db: Session = Depends(get_db)) -> Response:
    """Take someone off my list. Their account stays (they may work with other managers)."""
    person, link = _mine(db, me, person_id)
    _not_linked_landlord(db, me, person, "remove")
    db.delete(link)
    if _can_edit(person, me):  # an account I made that was never used: its link should stop working too
        db.execute(delete(Invite).where(Invite.user_id == person.id, Invite.used_at.is_(None)))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- Public: the one-time link ----------
def _valid_invite(db: Session, token: str) -> tuple[Invite, User]:
    invite = db.scalar(select(Invite).where(Invite.token_hash == hash_token(token)))
    if invite is None or invite.used_at is not None or _aware(invite.expires_at) <= _now():
        raise LINK_GONE
    person = db.get(User, invite.user_id)
    if person is None or person.activated_at is not None:
        raise LINK_GONE
    return invite, person


@router.get("/public/invites/{token}", response_model=InviteInfo)
def read_invite(token: str, db: Session = Depends(get_db)) -> InviteInfo:
    invite, person = _valid_invite(db, token)
    by = db.get(User, invite.created_by) if invite.created_by else None
    return InviteInfo(name=person.name, email=person.email, role=person.role, invited_by=by.name if by else None)


@router.post("/public/invites/{token}", response_model=TokenResponse)
def accept_invite(token: str, body: InviteAccept, db: Session = Depends(get_db)) -> TokenResponse:
    """Set a password from the link and sign in. The link then stops working."""
    invite, person = _valid_invite(db, token)
    now = _now()
    person.password_hash = hash_password(body.password)
    person.activated_at = now
    invite.used_at = now
    db.commit()
    return TokenResponse(
        access_token=create_access_token(person.id, person.role.value), user=UserOut.model_validate(person)
    )
