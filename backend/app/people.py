"""Who is on a manager's list of people (D-015, D-023).

A paused or removed person is out of that manager's pickers, and a tradesperson can't see or quote on that
manager's jobs. It never affects their account or their work with other managers.
"""

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.models import ManagerPerson, Role, User


def link_of(db: Session, manager_id: int, person_id: int) -> ManagerPerson | None:
    return db.scalar(
        select(ManagerPerson).where(ManagerPerson.manager_id == manager_id, ManagerPerson.person_id == person_id)
    )


def works_with(db: Session, manager_id: int, person_id: int) -> bool:
    """On the manager's list and not paused."""
    link = link_of(db, manager_id, person_id)
    return link is not None and link.paused_at is None


def my_people(db: Session, manager_id: int, role: Role) -> list[User]:
    """The manager's active (not paused) people of one role who can sign in, for pickers."""
    return list(
        db.scalars(
            select(User)
            .join(ManagerPerson, ManagerPerson.person_id == User.id)
            .where(
                ManagerPerson.manager_id == manager_id,
                ManagerPerson.paused_at.is_(None),
                User.role == role,
            )
            .order_by(User.trade_type, User.name)
        )
    )


def trade_request_ids(trade_id: int) -> Select[tuple[int]]:
    """Quote requests a tradesperson may see: invited, by a manager who still works with them."""
    from app.models import Finding, Inspection, Property, QuoteInvite, QuoteRequest

    return (
        select(QuoteRequest.id)
        .join(QuoteInvite, QuoteInvite.request_id == QuoteRequest.id)
        .join(Finding, QuoteRequest.finding_id == Finding.id)
        .join(Inspection, Finding.inspection_id == Inspection.id)
        .join(Property, Inspection.property_id == Property.id)
        .join(
            ManagerPerson,
            (ManagerPerson.manager_id == Property.manager_id) & (ManagerPerson.person_id == QuoteInvite.trade_id),
        )
        .where(QuoteInvite.trade_id == trade_id, ManagerPerson.paused_at.is_(None))
    )
