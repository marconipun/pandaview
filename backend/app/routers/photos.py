from typing import Annotated

import mimetypes

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.access import NOT_FOUND, get_property
from app.config import get_settings
from app.db import get_db
from app.deps import require_roles
from app.images import InvalidImage, process_image
from app.models import Photo, Role, Room, User
from app.photos import delete_files, photo_out, store_photo
from app.schemas.property import PhotoOut
from app.storage import LocalStorage, get_storage, verify_signature

router = APIRouter(tags=["photos"])

manager = require_roles(Role.manager)
MAX_FILES_PER_UPLOAD = 20
MEDIA_TYPES = {".jpg": "image/jpeg", ".mp4": "video/mp4", ".mov": "video/mp4", ".webm": "video/webm"}
# iPhone .mov files are MP4-compatible; browsers play them when served as video/mp4.


def _get_photo(db: Session, user: User, photo_id: int, *, write: bool) -> Photo:
    photo = db.get(Photo, photo_id)
    if photo is None:
        raise NOT_FOUND
    get_property(db, user, photo.property_id, write=write)
    return photo


@router.post("/properties/{property_id}/photos", response_model=list[PhotoOut], status_code=status.HTTP_201_CREATED)
async def upload_photos(
    property_id: int,
    files: Annotated[list[UploadFile], File(description="One or more photos")],
    room_id: Annotated[int | None, Form()] = None,
    user: User = Depends(manager),
    db: Session = Depends(get_db),
) -> list[PhotoOut]:
    """Upload photos of the property, or of one room when room_id is given. All or nothing."""
    prop = get_property(db, user, property_id, write=True)
    if room_id is not None:
        room = db.get(Room, room_id)
        if room is None or room.property_id != prop.id:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Room is not in this property")
    if not files:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="No files uploaded")
    if len(files) > MAX_FILES_PER_UPLOAD:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"Upload at most {MAX_FILES_PER_UPLOAD} photos at once"
        )

    max_bytes = get_settings().max_upload_mb * 1024 * 1024
    processed = []
    for f in files:
        data = await f.read(max_bytes + 1)
        if len(data) > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"{f.filename} is larger than {get_settings().max_upload_mb} MB",
            )
        try:
            processed.append((f.filename, process_image(data)))
        except InvalidImage as e:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"{f.filename}: {e}") from None

    has_cover = any(p.is_cover for p in prop.photos)
    photos: list[Photo] = []
    for name, img in processed:
        photo = store_photo(
            prop.id,
            img,
            room_id=room_id,
            original_name=name,
            uploaded_by=user.id,
            is_cover=not has_cover and not photos,  # first photo ever becomes the cover
        )
        db.add(photo)
        photos.append(photo)
    try:
        db.commit()
    except Exception:
        delete_files(photos)
        raise
    for p in photos:
        db.refresh(p)
    return [photo_out(p) for p in photos]


@router.post("/photos/{photo_id}/cover", response_model=PhotoOut)
def set_cover(photo_id: int, user: User = Depends(manager), db: Session = Depends(get_db)) -> PhotoOut:
    photo = _get_photo(db, user, photo_id, write=True)
    db.execute(update(Photo).where(Photo.property_id == photo.property_id).values(is_cover=False))
    photo.is_cover = True
    db.commit()
    db.refresh(photo)
    return photo_out(photo)


@router.delete("/photos/{photo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_photo(photo_id: int, user: User = Depends(manager), db: Session = Depends(get_db)) -> Response:
    photo = _get_photo(db, user, photo_id, write=True)
    db.delete(photo)
    db.commit()
    delete_files([photo])
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/media/{key:path}", include_in_schema=False)
def serve_media(key: str, exp: int = Query(...), sig: str = Query(...)) -> Response:
    """Serve a locally stored file to anyone holding a valid, unexpired signed link.

    Supports Range requests, so videos can be played and seeked in the browser.
    """
    storage = get_storage()
    if not isinstance(storage, LocalStorage) or not verify_signature(key, exp, sig):
        raise NOT_FOUND
    try:
        path = storage.path_of(key)
    except ValueError:
        raise NOT_FOUND from None
    if not path.is_file():
        raise NOT_FOUND
    media_type = MEDIA_TYPES.get(path.suffix.lower()) or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return FileResponse(
        path,
        media_type=media_type,
        headers={"Cache-Control": "private, max-age=3600", "X-Content-Type-Options": "nosniff"},
    )
