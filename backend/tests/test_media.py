"""Inspection evidence: chunked photo and video uploads."""

import subprocess
from functools import cache
from urllib.parse import urlparse

import imageio_ffmpeg
import pytest
from fastapi.testclient import TestClient

from tests.test_photos import image_bytes

CHUNK = 8 * 1024 * 1024


@cache
def make_video(seconds: float, size: str = "160x120", fmt: str = "mp4") -> bytes:
    """A small test-pattern video made with the bundled ffmpeg."""
    args = [imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-f", "lavfi",
            "-i", f"testsrc=duration={seconds}:size={size}:rate={2 if seconds > 60 else 10}"]
    if fmt == "webm":
        args += ["-c:v", "libvpx-vp9", "-b:v", "50k", "-f", "webm"]
    else:
        args += ["-pix_fmt", "yuv420p", "-movflags", "frag_keyframe+empty_moov", "-f", "mp4"]
    return subprocess.run([*args, "pipe:1"], capture_output=True, check=True).stdout


def setup_inspection(client: TestClient, headers: dict, **prop_extra) -> tuple[dict, dict]:
    prop = client.post("/properties", json={"name": "Flat", "address": "1 St", **prop_extra}, headers=headers).json()
    insp = client.post(f"/properties/{prop['id']}/inspections", json={"type": "check_in"}, headers=headers).json()
    return prop, insp


def start(client, headers, iid, name, data: bytes, content_type="", room_id=None):
    body = {"filename": name, "size": len(data), "content_type": content_type, "room_id": room_id}
    return client.post(f"/inspections/{iid}/uploads", json=body, headers=headers)


def send_chunks(client, headers, session: dict, data: bytes, skip: set[int] = frozenset()):
    for i in range(session["chunk_count"]):
        if i in skip:
            continue
        piece = data[i * session["chunk_size"] : (i + 1) * session["chunk_size"]]
        res = client.put(f"/uploads/{session['media_id']}/chunks/{i}", content=piece, headers=headers)
        assert res.status_code == 204, res.text


def upload(client, headers, iid, name, data: bytes, content_type="", room_id=None):
    res = start(client, headers, iid, name, data, content_type, room_id)
    assert res.status_code == 201, res.text
    session = res.json()
    send_chunks(client, headers, session, data)
    return client.post(f"/uploads/{session['media_id']}/complete", headers=headers)


def media_path(url: str) -> str:
    u = urlparse(url)
    return f"{u.path}?{u.query}"


def test_upload_photo_and_video(client, manager):
    prop, insp = setup_inspection(client, manager)
    kitchen = prop["rooms"][2]["id"]
    photo = upload(client, manager, insp["id"], "sink.jpg", image_bytes("JPEG", (3000, 2000)), "image/jpeg", kitchen)
    assert photo.status_code == 200, photo.text
    p = photo.json()
    assert (p["kind"], p["room_id"], p["width"], p["height"]) == ("photo", kitchen, 2000, 1333)

    video = upload(client, manager, insp["id"], "walkthrough.mp4", make_video(3), "video/mp4")
    assert video.status_code == 200, video.text
    v = video.json()
    assert v["kind"] == "video" and v["room_id"] is None
    assert v["duration_s"] == pytest.approx(3, abs=0.2)
    assert (v["width"], v["height"]) == (160, 120)

    detail = client.get(f"/inspections/{insp['id']}", headers=manager).json()
    assert [m["id"] for m in detail["media"]] == [p["id"], v["id"]]
    assert detail["limits"] == {"max_photo_mb": 15, "max_video_mb": 400, "max_video_seconds": 300}

    # Files are served through signed links; videos support seeking (Range requests).
    res = client.get(media_path(v["url"]))
    assert res.status_code == 200 and res.headers["content-type"] == "video/mp4"
    part = client.get(media_path(v["url"]), headers={"Range": "bytes=0-99"})
    assert part.status_code == 206 and len(part.content) == 100
    poster = client.get(media_path(v["thumb_url"]))
    assert poster.status_code == 200 and poster.headers["content-type"] == "image/jpeg"


def test_large_file_arrives_in_several_chunks(client, manager, media_dir):
    _, insp = setup_inspection(client, manager)
    data = make_video(2)
    padded = data + b"\0" * (CHUNK * 2 + 10 - len(data))  # trailing bytes are ignored by players
    res = start(client, manager, insp["id"], "big.mp4", padded, "video/mp4")
    session = res.json()
    assert (session["chunk_size"], session["chunk_count"]) == (CHUNK, 3)

    send_chunks(client, manager, session, padded, skip={1})
    missing = client.post(f"/uploads/{session['media_id']}/complete", headers=manager)
    assert missing.status_code == 409 and "Missing chunks: [1]" in missing.json()["detail"]

    # A wrong-sized chunk is refused; the right one can be (re)sent.
    bad = client.put(f"/uploads/{session['media_id']}/chunks/1", content=b"x" * 10, headers=manager)
    assert bad.status_code == 422
    send_chunks(client, manager, session, padded, skip={0, 2})
    done = client.post(f"/uploads/{session['media_id']}/complete", headers=manager)
    assert done.status_code == 200, done.text
    assert done.json()["size_bytes"] == len(padded)
    assert not (media_dir / "_incoming" / str(session["media_id"])).exists()


def test_unfinished_uploads_are_not_listed(client, manager):
    _, insp = setup_inspection(client, manager)
    start(client, manager, insp["id"], "a.jpg", image_bytes("JPEG"), "image/jpeg")
    assert client.get(f"/inspections/{insp['id']}", headers=manager).json()["media"] == []


def test_webm_without_duration_header(client, manager):
    _, insp = setup_inspection(client, manager)
    res = upload(client, manager, insp["id"], "clip.webm", make_video(2, fmt="webm"), "video/webm")
    assert res.status_code == 200, res.text
    assert res.json()["duration_s"] == pytest.approx(2, abs=0.3)


def test_video_longer_than_five_minutes_is_rejected(client, manager, media_dir):
    _, insp = setup_inspection(client, manager)
    res = upload(client, manager, insp["id"], "long.mp4", make_video(301, size="32x24"), "video/mp4")
    assert res.status_code == 422
    assert "up to 5 minutes" in res.json()["detail"]
    assert client.get(f"/inspections/{insp['id']}", headers=manager).json()["media"] == []
    assert not list(media_dir.rglob("inspections/**/*.*"))  # nothing left in storage
    assert not list(media_dir.rglob("_incoming/*/*"))


@pytest.mark.parametrize(
    ("name", "content_type", "size", "status", "message"),
    [
        ("notes.pdf", "application/pdf", 100, 422, "use a photo"),
        ("huge.jpg", "image/jpeg", 16 * 1024 * 1024, 413, "Photos can be up to 15 MB"),
        ("huge.mp4", "video/mp4", 401 * 1024 * 1024, 413, "Videos can be up to 400 MB"),
    ],
)
def test_type_and_size_limits(client, manager, name, content_type, size, status, message):
    _, insp = setup_inspection(client, manager)
    body = {"filename": name, "size": size, "content_type": content_type}
    res = client.post(f"/inspections/{insp['id']}/uploads", json=body, headers=manager)
    assert res.status_code == status
    assert message in res.json()["detail"]


def test_fake_files_are_rejected(client, manager):
    _, insp = setup_inspection(client, manager)
    fake_video = upload(client, manager, insp["id"], "x.mp4", b"not a video at all" * 100, "video/mp4")
    assert fake_video.status_code == 422 and "isn't a video" in fake_video.json()["detail"]
    fake_photo = upload(client, manager, insp["id"], "x.jpg", b"not a photo" * 100, "image/jpeg")
    assert fake_photo.status_code == 422
    assert client.get(f"/inspections/{insp['id']}", headers=manager).json()["media"] == []


def test_room_tag_and_delete(client, manager, media_dir):
    prop, insp = setup_inspection(client, manager)
    m = upload(client, manager, insp["id"], "a.png", image_bytes(), "image/png").json()
    bedroom = prop["rooms"][4]["id"]
    res = client.patch(f"/inspection-media/{m['id']}", json={"room_id": bedroom}, headers=manager)
    assert res.json()["room_id"] == bedroom
    other_prop, _ = setup_inspection(client, manager)
    res = client.patch(f"/inspection-media/{m['id']}", json={"room_id": other_prop["rooms"][0]["id"]}, headers=manager)
    assert res.status_code == 422

    assert len(list((media_dir / "inspections").rglob("*.jpg"))) == 2
    assert client.delete(f"/inspection-media/{m['id']}", headers=manager).status_code == 204
    assert list((media_dir / "inspections").rglob("*.jpg")) == []


def test_completed_inspection_is_locked(client, manager):
    _, insp = setup_inspection(client, manager)
    m = upload(client, manager, insp["id"], "a.png", image_bytes(), "image/png").json()
    for s in ("in_progress", "in_review", "completed"):
        client.patch(f"/inspections/{insp['id']}", json={"status": s}, headers=manager)
    res = start(client, manager, insp["id"], "b.png", image_bytes(), "image/png")
    assert res.status_code == 409 and "locked" in res.json()["detail"]
    assert client.delete(f"/inspection-media/{m['id']}", headers=manager).status_code == 409
    assert client.patch(f"/inspection-media/{m['id']}", json={"room_id": None}, headers=manager).status_code == 409


def test_who_can_see_and_upload(client, manager, other_manager, landlord, trade):
    landlord_id = client.get("/landlords", headers=manager).json()[0]["id"]
    _, insp = setup_inspection(client, manager, landlord_id=landlord_id)
    m = upload(client, manager, insp["id"], "a.png", image_bytes(), "image/png").json()

    # The linked landlord can view the evidence but not change it.
    assert [x["id"] for x in client.get(f"/inspections/{insp['id']}", headers=landlord).json()["media"]] == [m["id"]]
    assert start(client, landlord, insp["id"], "b.png", image_bytes()).status_code == 403
    assert client.delete(f"/inspection-media/{m['id']}", headers=landlord).status_code == 403

    # Other managers and tradespeople can't reach it at all.
    assert client.get(f"/inspections/{insp['id']}", headers=other_manager).status_code == 404
    assert start(client, other_manager, insp["id"], "b.png", image_bytes()).status_code == 404
    assert client.delete(f"/inspection-media/{m['id']}", headers=other_manager).status_code == 404
    assert client.get(f"/inspections/{insp['id']}", headers=trade).status_code == 403


def test_deleting_inspection_or_property_removes_files(client, manager, media_dir):
    prop, insp = setup_inspection(client, manager)
    upload(client, manager, insp["id"], "a.png", image_bytes(), "image/png")
    assert client.delete(f"/inspections/{insp['id']}", headers=manager).status_code == 204
    assert list((media_dir / "inspections").rglob("*.jpg")) == []

    insp2 = client.post(f"/properties/{prop['id']}/inspections", json={"type": "general"}, headers=manager).json()
    upload(client, manager, insp2["id"], "v.mp4", make_video(1), "video/mp4")
    assert len(list((media_dir / "inspections").rglob("*.*"))) == 2
    assert client.delete(f"/properties/{prop['id']}", headers=manager).status_code == 204
    assert list((media_dir / "inspections").rglob("*.*")) == []


def test_seed_adds_demo_evidence_once(db, media_dir):
    from app.models import Media, MediaKind
    from app.seed import seed_demo_evidence, seed_demo_properties

    seed_demo_properties(db)
    assert seed_demo_evidence(db) == 4
    assert seed_demo_evidence(db) == 0
    media = db.query(Media).all()
    assert sorted(m.kind.value for m in media) == ["photo", "photo", "photo", "video"]
    video = next(m for m in media if m.kind == MediaKind.video)
    assert video.duration_s == pytest.approx(25, abs=0.5) and video.room_id is None
    assert len(list((media_dir / "inspections").rglob("*.*"))) == 8
