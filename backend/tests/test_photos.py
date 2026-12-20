import io
import time
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient
from PIL import Image


def image_bytes(fmt: str = "PNG", size=(800, 600), color="green", exif_gps: bool = False) -> bytes:
    img = Image.new("RGB", size, color)
    out = io.BytesIO()
    if exif_gps:
        exif = Image.Exif()
        exif[0x8825] = {1: "N", 2: (51.0, 30.0, 0.0)}  # GPS info
        exif[0x0110] = "Test Phone"  # camera model
        img.save(out, format="JPEG", exif=exif)
    else:
        img.save(out, format=fmt)
    return out.getvalue()


def new_property(client: TestClient, headers: dict, **extra) -> dict:
    return client.post("/properties", json={"name": "Flat", "address": "1 St", **extra}, headers=headers).json()


def upload(client: TestClient, headers: dict, pid: int, files: list[tuple[str, bytes]], room_id: int | None = None):
    data = {"room_id": str(room_id)} if room_id is not None else {}
    return client.post(
        f"/properties/{pid}/photos",
        files=[("files", (name, content, "application/octet-stream")) for name, content in files],
        data=data,
        headers=headers,
    )


def media_path(url: str) -> str:
    u = urlparse(url)
    return f"{u.path}?{u.query}"


def test_upload_property_photos_and_first_becomes_cover(client, manager):
    pid = new_property(client, manager)["id"]
    res = upload(client, manager, pid, [("a.png", image_bytes()), ("b.jpg", image_bytes("JPEG"))])
    assert res.status_code == 201, res.text
    photos = res.json()
    assert [p["is_cover"] for p in photos] == [True, False]
    assert all(p["room_id"] is None for p in photos)

    detail = client.get(f"/properties/{pid}", headers=manager).json()
    assert len(detail["photos"]) == 2
    assert detail["cover"]["id"] == photos[0]["id"]
    listed = client.get("/properties", headers=manager).json()[0]
    assert (listed["photo_count"], listed["cover"]["id"]) == (2, photos[0]["id"])


def test_room_photos(client, manager):
    prop = new_property(client, manager)
    room_id = prop["rooms"][2]["id"]
    res = upload(client, manager, prop["id"], [("k.png", image_bytes())], room_id=room_id)
    assert res.status_code == 201
    assert res.json()[0]["room_id"] == room_id


def test_room_from_another_property_rejected(client, manager):
    a = new_property(client, manager)
    b = new_property(client, manager)
    res = upload(client, manager, a["id"], [("x.png", image_bytes())], room_id=b["rooms"][0]["id"])
    assert res.status_code == 422


def test_images_are_resized_reencoded_and_have_thumbnails(client, manager):
    pid = new_property(client, manager)["id"]
    photo = upload(client, manager, pid, [("big.png", image_bytes(size=(4000, 3000)))]).json()[0]
    assert (photo["width"], photo["height"]) == (2000, 1500)

    full = client.get(media_path(photo["url"]))
    thumb = client.get(media_path(photo["thumb_url"]))
    assert full.headers["content-type"] == "image/jpeg"
    assert Image.open(io.BytesIO(full.content)).size == (2000, 1500)
    assert max(Image.open(io.BytesIO(thumb.content)).size) == 480


def test_location_metadata_is_removed(client, manager):
    pid = new_property(client, manager)["id"]
    photo = upload(client, manager, pid, [("gps.jpg", image_bytes(exif_gps=True))]).json()[0]
    stored = Image.open(io.BytesIO(client.get(media_path(photo["url"])).content))
    assert 0x8825 not in stored.getexif()
    assert 0x0110 not in stored.getexif()


@pytest.mark.parametrize("content", [b"not an image at all", b"%PDF-1.4 fake", image_bytes("GIF")])
def test_non_photos_rejected(client, manager, content):
    pid = new_property(client, manager)["id"]
    res = upload(client, manager, pid, [("file.jpg", content)])
    assert res.status_code == 422


def test_one_bad_file_rejects_whole_upload(client, manager, media_dir):
    pid = new_property(client, manager)["id"]
    res = upload(client, manager, pid, [("good.png", image_bytes()), ("bad.png", b"nope")])
    assert res.status_code == 422
    assert client.get(f"/properties/{pid}", headers=manager).json()["photos"] == []
    assert not any(media_dir.rglob("*.jpg"))


def test_too_large_rejected(client, manager, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "max_upload_mb", 0)
    pid = new_property(client, manager)["id"]
    assert upload(client, manager, pid, [("a.png", image_bytes())]).status_code == 413


def test_set_cover(client, manager):
    pid = new_property(client, manager)["id"]
    first, second = upload(client, manager, pid, [("a.png", image_bytes()), ("b.png", image_bytes())]).json()
    res = client.post(f"/photos/{second['id']}/cover", headers=manager)
    assert res.json()["is_cover"] is True
    detail = client.get(f"/properties/{pid}", headers=manager).json()
    assert detail["cover"]["id"] == second["id"]
    assert [p["id"] for p in detail["photos"] if p["is_cover"]] == [second["id"]]


def test_delete_photo_removes_files(client, manager, media_dir):
    pid = new_property(client, manager)["id"]
    photo = upload(client, manager, pid, [("a.png", image_bytes())]).json()[0]
    assert len(list(media_dir.rglob("*.jpg"))) == 2
    assert client.delete(f"/photos/{photo['id']}", headers=manager).status_code == 204
    assert list(media_dir.rglob("*.jpg")) == []
    assert client.get(media_path(photo["url"])).status_code == 404


def test_deleting_property_removes_photo_files(client, manager, media_dir):
    pid = new_property(client, manager)["id"]
    upload(client, manager, pid, [("a.png", image_bytes()), ("b.png", image_bytes())])
    client.delete(f"/properties/{pid}", headers=manager)
    assert list(media_dir.rglob("*.jpg")) == []


def test_deleting_room_keeps_its_photos_on_the_property(client, manager):
    prop = new_property(client, manager)
    room_id = prop["rooms"][0]["id"]
    upload(client, manager, prop["id"], [("a.png", image_bytes())], room_id=room_id)
    client.delete(f"/rooms/{room_id}", headers=manager)
    photos = client.get(f"/properties/{prop['id']}", headers=manager).json()["photos"]
    assert [p["room_id"] for p in photos] == [None]


# ---------- Permissions ----------
def test_other_manager_cannot_upload_or_change(client, manager, other_manager):
    pid = new_property(client, manager)["id"]
    photo = upload(client, manager, pid, [("a.png", image_bytes())]).json()[0]
    assert upload(client, other_manager, pid, [("x.png", image_bytes())]).status_code == 404
    assert client.post(f"/photos/{photo['id']}/cover", headers=other_manager).status_code == 404
    assert client.delete(f"/photos/{photo['id']}", headers=other_manager).status_code == 404


def test_landlord_sees_photos_but_cannot_upload(client, manager, landlord):
    lid = client.get("/landlords", headers=manager).json()[0]["id"]
    pid = new_property(client, manager, landlord_id=lid)["id"]
    upload(client, manager, pid, [("a.png", image_bytes())])
    detail = client.get(f"/properties/{pid}", headers=landlord).json()
    assert len(detail["photos"]) == 1
    assert client.get(media_path(detail["photos"][0]["thumb_url"])).status_code == 200
    assert upload(client, landlord, pid, [("x.png", image_bytes())]).status_code == 403


def test_trade_cannot_upload(client, manager, trade):
    pid = new_property(client, manager)["id"]
    assert upload(client, trade, pid, [("x.png", image_bytes())]).status_code == 403


# ---------- Signed links ----------
def test_media_needs_valid_signature(client, manager):
    pid = new_property(client, manager)["id"]
    url = upload(client, manager, pid, [("a.png", image_bytes())]).json()[0]["url"]
    u = urlparse(url)
    q = parse_qs(u.query)
    assert client.get(media_path(url)).status_code == 200
    assert client.get(u.path).status_code == 422  # no signature
    assert client.get(f"{u.path}?exp={q['exp'][0]}&sig={'0' * 64}").status_code == 404
    # A signature can't be reused for another file or a later expiry.
    assert client.get(f"{u.path}x?exp={q['exp'][0]}&sig={q['sig'][0]}").status_code == 404
    assert client.get(f"{u.path}?exp={int(q['exp'][0]) + 10}&sig={q['sig'][0]}").status_code == 404


def test_expired_link_refused(client, manager, monkeypatch):
    pid = new_property(client, manager)["id"]
    url = upload(client, manager, pid, [("a.png", image_bytes())]).json()[0]["url"]
    real_time = time.time
    monkeypatch.setattr(time, "time", lambda: real_time() + 7200)
    assert client.get(media_path(url)).status_code == 404


def test_path_traversal_refused(client):
    from app.storage import _signature

    exp = int(time.time()) + 60
    key = "../app.db"
    assert client.get(f"/media/{key}?exp={exp}&sig={_signature(key, exp)}").status_code == 404


# ---------- Demo data ----------
def test_seed_adds_demo_photos_once(db, media_dir):
    from app.models import Photo
    from app.seed import seed_demo_photos, seed_demo_properties

    seed_demo_properties(db)
    assert seed_demo_photos(db) == 10
    assert seed_demo_photos(db) == 0  # safe to run again
    photos = db.query(Photo).all()
    assert sum(p.is_cover for p in photos) == 2
    assert sum(p.room_id is not None for p in photos) == 8
    assert len(list(media_dir.rglob("*.jpg"))) == 20
