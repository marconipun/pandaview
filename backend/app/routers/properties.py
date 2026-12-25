from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.access import get_property, get_room, visible_properties
from app.db import get_db
from app.deps import require_roles
from app.models import InspectionStatus, Property, Role, Room, RoomKind, User
from app.media import delete_media_files
from app.people import my_people, works_with
from app.photos import cover_of, delete_files, photo_out
from app.routers.reports import signature_keys
from app.storage import get_storage
from app.schemas.property import (
    PersonOut,
    PropertyDetail,
    PropertyIn,
    PropertyListItem,
    PropertyUpdate,
    RoomIn,
    RoomOrder,
    RoomOut,
    RoomUpdate,
)

router = APIRouter(tags=["properties"])

reader = require_roles(Role.manager, Role.landlord, Role.cto)
manager = require_roles(Role.manager)

STARTER_ROOMS = [
    RoomIn(name="Hallway", kind=RoomKind.hallway),
    RoomIn(name="Living room", kind=RoomKind.living),
    RoomIn(name="Kitchen", kind=RoomKind.kitchen),
    RoomIn(name="Bathroom", kind=RoomKind.bathroom),
    RoomIn(name="Bedroom 1", kind=RoomKind.bedroom),
]

OPEN_STATUSES = {InspectionStatus.draft, InspectionStatus.in_progress, InspectionStatus.in_review}


def _landlord_or_422(db: Session, landlord_id: int, me: User) -> User:
    """Only a landlord on this manager's own list (People page, not paused)."""
    landlord = db.get(User, landlord_id)
    if landlord is None or landlord.role != Role.landlord or not works_with(db, me.id, landlord.id):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Unknown landlord")
    return landlord


def _detail(db: Session, prop: Property) -> PropertyDetail:
    manager_user = db.get(User, prop.manager_id)
    landlord = db.get(User, prop.landlord_id) if prop.landlord_id else None
    return PropertyDetail(
        id=prop.id,
        name=prop.name,
        address=prop.address,
        created_at=prop.created_at,
        manager=PersonOut.model_validate(manager_user),
        landlord=PersonOut.model_validate(landlord) if landlord else None,
        rooms=[RoomOut.model_validate(r) for r in prop.rooms],
        photos=[photo_out(p) for p in prop.photos],
        cover=photo_out(c) if (c := cover_of(prop)) else None,
        inspections=prop.inspections,
    )


# ---------- Properties ----------
@router.get("/properties", response_model=list[PropertyListItem])
def list_properties(user: User = Depends(reader), db: Session = Depends(get_db)) -> list[PropertyListItem]:
    q = visible_properties(user).options(
        selectinload(Property.rooms), selectinload(Property.inspections), selectinload(Property.photos)
    )
    props = db.scalars(q.order_by(Property.created_at.desc(), Property.id.desc())).all()
    landlord_ids = {p.landlord_id for p in props if p.landlord_id}
    landlords = {u.id: u for u in db.scalars(select(User).where(User.id.in_(landlord_ids)))} if landlord_ids else {}
    return [
        PropertyListItem(
            id=p.id,
            name=p.name,
            address=p.address,
            room_count=len(p.rooms),
            photo_count=len(p.photos),
            cover=photo_out(c) if (c := cover_of(p)) else None,
            landlord=PersonOut.model_validate(landlords[p.landlord_id]) if p.landlord_id else None,
            latest_inspection=p.inspections[0] if p.inspections else None,
            open_inspections=sum(1 for i in p.inspections if i.status in OPEN_STATUSES),
        )
        for p in props
    ]


@router.post("/properties", response_model=PropertyDetail, status_code=status.HTTP_201_CREATED)
def create_property(body: PropertyIn, user: User = Depends(manager), db: Session = Depends(get_db)) -> PropertyDetail:
    if body.landlord_id is not None:
        _landlord_or_422(db, body.landlord_id, user)
    prop = Property(name=body.name.strip(), address=body.address.strip(), manager_id=user.id, landlord_id=body.landlord_id)
    rooms = STARTER_ROOMS if body.rooms is None else body.rooms
    prop.rooms = [Room(name=r.name.strip(), kind=r.kind, sort_order=i) for i, r in enumerate(rooms)]
    db.add(prop)
    db.commit()
    db.refresh(prop)
    return _detail(db, prop)


@router.get("/properties/{property_id}", response_model=PropertyDetail)
def read_property(property_id: int, user: User = Depends(reader), db: Session = Depends(get_db)) -> PropertyDetail:
    return _detail(db, get_property(db, user, property_id))


@router.patch("/properties/{property_id}", response_model=PropertyDetail)
def update_property(
    property_id: int, body: PropertyUpdate, user: User = Depends(manager), db: Session = Depends(get_db)
) -> PropertyDetail:
    prop = get_property(db, user, property_id, write=True)
    if body.name is not None:
        prop.name = body.name.strip()
    if body.address is not None:
        prop.address = body.address.strip()
    if body.clear_landlord:
        prop.landlord_id = None
    elif body.landlord_id is not None:
        prop.landlord_id = _landlord_or_422(db, body.landlord_id, user).id
    db.commit()
    db.refresh(prop)
    return _detail(db, prop)


@router.delete("/properties/{property_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_property(property_id: int, user: User = Depends(manager), db: Session = Depends(get_db)) -> Response:
    prop = get_property(db, user, property_id, write=True)
    photos = list(prop.photos)
    media = [m for insp in prop.inspections for m in insp.media]
    signatures = signature_keys(db, [insp.id for insp in prop.inspections])
    db.delete(prop)
    db.commit()
    delete_files(photos)  # remove stored files only once the rows are gone
    delete_media_files(media)
    storage = get_storage()
    for key in signatures:
        storage.delete(key)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/landlords", response_model=list[PersonOut])
def list_landlords(user: User = Depends(manager), db: Session = Depends(get_db)) -> list[User]:
    """Landlords a manager can link to a property: their own, from the People page."""
    return my_people(db, user.id, Role.landlord)


# ---------- Rooms ----------
@router.post("/properties/{property_id}/rooms", response_model=RoomOut, status_code=status.HTTP_201_CREATED)
def add_room(property_id: int, body: RoomIn, user: User = Depends(manager), db: Session = Depends(get_db)) -> Room:
    prop = get_property(db, user, property_id, write=True)
    next_order = max((r.sort_order for r in prop.rooms), default=-1) + 1
    room = Room(property_id=prop.id, name=body.name.strip(), kind=body.kind, sort_order=next_order)
    db.add(room)
    db.commit()
    db.refresh(room)
    return room


@router.patch("/rooms/{room_id}", response_model=RoomOut)
def update_room(room_id: int, body: RoomUpdate, user: User = Depends(manager), db: Session = Depends(get_db)) -> Room:
    room = get_room(db, user, room_id, write=True)
    if body.name is not None:
        room.name = body.name.strip()
    if body.kind is not None:
        room.kind = body.kind
    db.commit()
    db.refresh(room)
    return room


@router.delete("/rooms/{room_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_room(room_id: int, user: User = Depends(manager), db: Session = Depends(get_db)) -> Response:
    db.delete(get_room(db, user, room_id, write=True))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/properties/{property_id}/rooms/order", response_model=list[RoomOut])
def reorder_rooms(
    property_id: int, body: RoomOrder, user: User = Depends(manager), db: Session = Depends(get_db)
) -> list[Room]:
    prop = get_property(db, user, property_id, write=True)
    by_id = {r.id: r for r in prop.rooms}
    if sorted(body.room_ids) != sorted(by_id):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="room_ids must list every room of the property once"
        )
    for i, rid in enumerate(body.room_ids):
        by_id[rid].sort_order = i
    db.commit()
    db.refresh(prop)
    return list(prop.rooms)
