"""Helpers shared by the photo routes, the property routes and the seed script."""

import uuid

from app.images import ProcessedImage
from app.models import Photo, Property
from app.schemas.property import PhotoOut
from app.storage import get_storage


def photo_out(photo: Photo) -> PhotoOut:
    storage = get_storage()
    return PhotoOut(
        id=photo.id,
        room_id=photo.room_id,
        width=photo.width,
        height=photo.height,
        is_cover=photo.is_cover,
        created_at=photo.created_at,
        url=storage.signed_url(photo.storage_key),
        thumb_url=storage.signed_url(photo.thumb_key),
    )


def cover_of(prop: Property) -> Photo | None:
    """The chosen cover, else the first photo."""
    return next((p for p in prop.photos if p.is_cover), prop.photos[0] if prop.photos else None)


def store_photo(
    property_id: int,
    img: ProcessedImage,
    *,
    room_id: int | None = None,
    original_name: str | None = None,
    uploaded_by: int | None = None,
    is_cover: bool = False,
) -> Photo:
    """Save the image files and return an (unsaved) Photo row for them."""
    storage = get_storage()
    base = f"properties/{property_id}/{uuid.uuid4().hex}"
    storage.save(f"{base}.jpg", img.full, "image/jpeg")
    storage.save(f"{base}_thumb.jpg", img.thumb, "image/jpeg")
    return Photo(
        property_id=property_id,
        room_id=room_id,
        storage_key=f"{base}.jpg",
        thumb_key=f"{base}_thumb.jpg",
        width=img.width,
        height=img.height,
        size_bytes=len(img.full),
        original_name=(original_name or "")[:255] or None,
        is_cover=is_cover,
        uploaded_by=uploaded_by,
    )


def delete_files(photos: list[Photo]) -> None:
    storage = get_storage()
    for p in photos:
        storage.delete(p.storage_key)
        storage.delete(p.thumb_key)
