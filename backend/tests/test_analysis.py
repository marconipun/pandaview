"""The analysis pipeline: video frames, room allocation, draft findings, jobs and the cache."""

import io

import pytest
from PIL import Image

from app.analysis.frames import Frame, dhash, distance, drop_near_duplicates, extract_frames
from app.analysis.mock import MockProvider
from app.analysis.types import Allocation, FindingDraft, RoomRef
from app.analysis.worker import run_pending
from app.models import AnalysisCache, RoomKind
from tests.test_media import make_video, setup_inspection, upload
from tests.test_photos import upload as upload_property_photos


def picture(color: str, pattern: str = "plain", size=(640, 480)) -> bytes:
    """Distinct test 'rooms': a colour, optionally with stripes, so similarity is meaningful."""
    img = Image.new("RGB", size, color)
    if pattern == "stripes":
        for x in range(0, size[0], 40):
            img.paste("white", (x, 0, x + 15, size[1]))
    out = io.BytesIO()
    img.save(out, format="JPEG")
    return out.getvalue()


def analyse(client, headers, iid):
    res = client.post(f"/inspections/{iid}/analysis", headers=headers)
    assert res.status_code == 202, res.text
    return res.json()


def detail(client, headers, iid):
    return client.get(f"/inspections/{iid}", headers=headers).json()


# ---------- Frames ----------
def test_frames_every_interval_with_timestamps(tmp_path):
    path = tmp_path / "v.mp4"
    path.write_bytes(make_video(6))
    frames = extract_frames(path, every_s=2.5, max_frames=50)
    assert [f.timestamp_s for f in frames] == [0.0, 2.5, 5.0]


def test_near_duplicate_frames_are_dropped():
    red, red2, blue = picture("red"), picture("#fe0000"), picture("blue", "stripes")
    assert distance(dhash(red), dhash(red2)) <= 6
    kept = drop_near_duplicates([Frame(0, red), Frame(2.5, red2), Frame(5, blue), Frame(7.5, red)])
    assert [f.timestamp_s for f in kept] == [0, 5, 7.5]  # still camera dropped; returning to a room kept


# ---------- Mock provider ----------
def test_mock_allocates_by_reference_photos_and_is_repeatable():
    mock = MockProvider()
    rooms = [
        RoomRef(id=1, name="Kitchen", kind=RoomKind.kitchen, reference_images=[picture("red")], reference_key="a"),
        RoomRef(id=2, name="Bedroom", kind=RoomKind.bedroom, reference_images=[picture("navy", "stripes")], reference_key="b"),
    ]
    kitchen_like = mock.allocate(picture("#e00000"), rooms)
    bedroom_like = mock.allocate(picture("#000070", "stripes"), rooms)
    assert kitchen_like.room_id == 1 and kitchen_like.confidence > 0.8
    assert bedroom_like.room_id == 2 and bedroom_like.confidence > 0.8
    assert mock.allocate(picture("#e00000"), rooms) == kitchen_like


def test_mock_without_reference_photos_is_never_confident():
    rooms = [RoomRef(id=i, name=f"R{i}", kind=RoomKind.other) for i in (1, 2, 3)]
    alloc = MockProvider().allocate(picture("green"), rooms)
    assert alloc.room_id in (1, 2, 3) and alloc.confidence < 0.5


def test_mock_findings_follow_the_contract():
    mock = MockProvider()
    room = RoomRef(id=1, name="Bathroom", kind=RoomKind.bathroom)
    results = [mock.find_issues(picture(c), room) for c in ("red", "green", "blue", "yellow", "purple", "orange")]
    assert any(results), "some photos should produce a finding"
    for findings in results:
        for f in findings:
            assert isinstance(f, FindingDraft) and 0 <= f.confidence <= 1
    assert mock.find_issues(picture("red"), room) == results[0]  # deterministic


# ---------- The pipeline through the API ----------
def test_analysis_sorts_photos_and_video_frames_and_drafts_findings(client, manager):
    prop, insp = setup_inspection(client, manager)
    kitchen, bedroom = prop["rooms"][2]["id"], prop["rooms"][4]["id"]
    # Reference photos on the property page teach the mock what each room looks like.
    upload_property_photos(client, manager, prop["id"], [("k.jpg", picture("red"))], room_id=kitchen)
    upload_property_photos(client, manager, prop["id"], [("b.jpg", picture("navy", "stripes"))], room_id=bedroom)

    upload(client, manager, insp["id"], "kitchen.jpg", picture("#e00000"), "image/jpeg")
    upload(client, manager, insp["id"], "tagged.jpg", picture("#e00000"), "image/jpeg", room_id=bedroom)
    upload(client, manager, insp["id"], "walk.mp4", make_video(5), "video/mp4")

    job = analyse(client, manager, insp["id"])
    assert job["status"] == "queued"
    assert detail(client, manager, insp["id"])["status"] == "in_progress"  # analysing starts the inspection
    assert run_pending_for(client) == 1

    d = detail(client, manager, insp["id"])
    assert d["analysis"]["status"] == "ready" and d["analysis"]["progress"] == 100
    assert d["unanalysed"] == 0
    by_name = {m["original_name"]: m for m in d["media"] if m["kind"] == "photo"}
    assert by_name["kitchen.jpg"]["room_id"] == kitchen
    assert by_name["kitchen.jpg"]["room_source"] == "ai" and by_name["kitchen.jpg"]["room_confidence"] > 0.8
    # The manager's own choice is kept, even though it looks like the kitchen.
    assert (by_name["tagged.jpg"]["room_id"], by_name["tagged.jpg"]["room_source"]) == (bedroom, "human")

    frames = [m for m in d["media"] if m["kind"] == "frame"]
    video = next(m for m in d["media"] if m["kind"] == "video")
    assert frames and all(f["parent_video_id"] == video["id"] for f in frames)
    assert [f["timestamp_s"] for f in frames] == sorted(f["timestamp_s"] for f in frames)
    order = [m["id"] for m in d["media"]]
    assert order.index(frames[0]["id"]) == order.index(video["id"]) + 1  # frames follow their video

    for f in d["findings"]:
        assert f["source"] == "ai" and f["status"] == "open"
        assert f["evidence_media_id"] in {m["id"] for m in d["media"]}
        evidence = next(m for m in d["media"] if m["id"] == f["evidence_media_id"])
        assert f["evidence_timestamp_s"] == evidence["timestamp_s"]


def run_pending_for(client) -> int:
    """Run queued jobs with a session from the test app."""
    from app.db import get_db

    override = client.app.dependency_overrides[get_db]
    gen = override()
    db = next(gen)
    try:
        return run_pending(db)
    finally:
        gen.close()


def test_rerun_only_processes_new_files_and_uses_the_cache(client, manager, session_factory):
    _, insp = setup_inspection(client, manager)
    upload(client, manager, insp["id"], "a.jpg", picture("red"), "image/jpeg")
    analyse(client, manager, insp["id"])
    run_pending_for(client)
    first = detail(client, manager, insp["id"])
    a = first["media"][0]

    upload(client, manager, insp["id"], "b.jpg", picture("blue"), "image/jpeg")
    assert detail(client, manager, insp["id"])["unanalysed"] == 1
    analyse(client, manager, insp["id"])
    run_pending_for(client)
    second = detail(client, manager, insp["id"])
    assert "Sorted 1 photo" in second["analysis"]["summary"]
    a_again = next(m for m in second["media"] if m["id"] == a["id"])
    assert (a_again["room_id"], a_again["room_confidence"]) == (a["room_id"], a["room_confidence"])
    assert {f["id"] for f in first["findings"]} <= {f["id"] for f in second["findings"]}  # kept, not redone

    # Same picture in another inspection: answered from the cache.
    with session_factory() as db:
        cached = db.query(AnalysisCache).count()
    _, insp2 = setup_inspection(client, manager)
    upload(client, manager, insp2["id"], "a.jpg", picture("red"), "image/jpeg")
    analyse(client, manager, insp2["id"])
    run_pending_for(client)
    with session_factory() as db:
        assert db.query(AnalysisCache).count() < cached + 2  # rooms differ, so allocation is new; findings reused


def test_failed_job_shows_reason_and_can_be_retried(client, manager, monkeypatch):
    _, insp = setup_inspection(client, manager)
    upload(client, manager, insp["id"], "a.jpg", picture("red"), "image/jpeg")

    def broken(self, image, rooms):
        raise RuntimeError("model timed out")

    monkeypatch.setattr(MockProvider, "allocate", broken)
    analyse(client, manager, insp["id"])
    run_pending_for(client)
    job = detail(client, manager, insp["id"])["analysis"]
    assert job["status"] == "failed" and "model timed out" in job["error"]

    monkeypatch.undo()
    retry = analyse(client, manager, insp["id"])
    assert retry["id"] != job["id"]
    run_pending_for(client)
    assert detail(client, manager, insp["id"])["analysis"]["status"] == "ready"


def test_invalid_provider_output_fails_cleanly(client, manager, monkeypatch):
    _, insp = setup_inspection(client, manager)
    upload(client, manager, insp["id"], "a.jpg", picture("red"), "image/jpeg")
    monkeypatch.setattr(MockProvider, "allocate", lambda self, image, rooms: {"room_id": None, "confidence": 7})
    analyse(client, manager, insp["id"])
    run_pending_for(client)
    job = detail(client, manager, insp["id"])["analysis"]
    assert job["status"] == "failed" and "unexpected format" in job["error"]
    assert detail(client, manager, insp["id"])["findings"] == []


def test_start_rules(client, manager, landlord):
    landlord_id = client.get("/landlords", headers=manager).json()[0]["id"]
    _, insp = setup_inspection(client, manager, landlord_id=landlord_id)
    empty = client.post(f"/inspections/{insp['id']}/analysis", headers=manager)
    assert empty.status_code == 422
    upload(client, manager, insp["id"], "a.jpg", picture("red"), "image/jpeg")
    assert client.post(f"/inspections/{insp['id']}/analysis", headers=landlord).status_code == 403
    analyse(client, manager, insp["id"])
    again = client.post(f"/inspections/{insp['id']}/analysis", headers=manager)
    assert again.status_code == 409 and "already running" in again.json()["detail"]
    run_pending_for(client)


def test_landlord_sees_ai_results_only_after_completion(client, manager, landlord):
    landlord_id = client.get("/landlords", headers=manager).json()[0]["id"]
    _, insp = setup_inspection(client, manager, landlord_id=landlord_id)
    for c in ("red", "green", "blue", "yellow", "purple", "orange"):
        upload(client, manager, insp["id"], f"{c}.jpg", picture(c), "image/jpeg")
    upload(client, manager, insp["id"], "walk.mp4", make_video(3), "video/mp4")
    analyse(client, manager, insp["id"])
    run_pending_for(client)
    assert detail(client, manager, insp["id"])["findings"]

    def move(status):
        return client.patch(f"/inspections/{insp['id']}", json={"status": status}, headers=manager)

    for status in (None, "in_review"):  # in progress, then in review
        if status:
            assert move(status).status_code == 200
        d = detail(client, landlord, insp["id"])
        assert (d["findings"], d["analysis"], d["unanalysed"]) == ([], None, 0)
        assert len(d["media"]) == 7  # the evidence itself, without frames or room guesses
        assert all(m["kind"] != "frame" and m["room_source"] is None and m["room_id"] is None for m in d["media"])
        assert client.get("/dashboard/stats", headers=landlord).json()["findings_to_review"] == 0
    assert move("completed").status_code == 200
    d = detail(client, landlord, insp["id"])
    assert d["findings"] and d["analysis"]["status"] == "ready"


def test_nothing_changes_under_a_running_analysis(client, manager):
    _, insp = setup_inspection(client, manager)
    m = upload(client, manager, insp["id"], "a.jpg", picture("red"), "image/jpeg").json()
    analyse(client, manager, insp["id"])
    url = f"/inspections/{insp['id']}"
    assert client.patch(url, json={"status": "in_review"}, headers=manager).status_code == 200
    assert client.patch(url, json={"status": "completed"}, headers=manager).status_code == 409
    assert client.patch(f"/inspection-media/{m['id']}", json={"room_id": None}, headers=manager).status_code == 409
    body = {"media_ids": [m["id"]], "confirm": True}
    assert client.post(f"{url}/media/rooms", json=body, headers=manager).status_code == 409


def test_bulk_move_and_confirm(client, manager, other_manager, landlord):
    landlord_id = client.get("/landlords", headers=manager).json()[0]["id"]
    prop, insp = setup_inspection(client, manager, landlord_id=landlord_id)
    colours = ("red", "green", "blue", "yellow", "purple", "orange")
    ids = [upload(client, manager, insp["id"], f"{c}.jpg", picture(c), "image/jpeg").json()["id"] for c in colours]
    url = f"/inspections/{insp['id']}/media/rooms"
    assert client.post(url, json={"media_ids": ids, "confirm": True}, headers=manager).status_code == 422  # not sorted
    analyse(client, manager, insp["id"])
    run_pending_for(client)
    before = {m["id"]: m["room_id"] for m in detail(client, manager, insp["id"])["media"]}

    # Confirm two (rooms unchanged), move two to the hallway, one to the whole property.
    hallway = prop["rooms"][0]["id"]
    for body in ({"media_ids": ids[:2], "confirm": True}, {"media_ids": ids[2:4], "room_id": hallway},
                 {"media_ids": ids[4:5], "room_id": None}):
        assert client.post(url, json=body, headers=manager).status_code == 204
    expected = {ids[0]: before[ids[0]], ids[1]: before[ids[1]], ids[2]: hallway, ids[3]: hallway, ids[4]: None}

    # New files and a re-run don't touch any of them.
    upload(client, manager, insp["id"], "new.jpg", picture("pink"), "image/jpeg")
    analyse(client, manager, insp["id"])
    run_pending_for(client)
    d = detail(client, manager, insp["id"])
    after = {m["id"]: m for m in d["media"]}
    for mid, room in expected.items():
        assert (after[mid]["room_id"], after[mid]["room_source"], after[mid]["room_confidence"]) == (room, "human", 1.0)
    assert after[ids[5]]["room_source"] == "ai"
    # Findings are in the same room as their evidence.
    assert d["findings"] and all(f["room_id"] == after[f["evidence_media_id"]]["room_id"] for f in d["findings"])

    # Only the manager of this inspection, only its files, only its rooms.
    other_prop, other = setup_inspection(client, manager)
    foreign = upload(client, manager, other["id"], "x.jpg", picture("red"), "image/jpeg").json()["id"]
    ok = {"media_ids": ids[:1], "room_id": hallway}
    assert client.post(url, json=ok, headers=landlord).status_code == 403
    assert client.post(url, json=ok, headers=other_manager).status_code == 404
    assert client.post(url, json={"media_ids": [ids[0], foreign], "room_id": hallway}, headers=manager).status_code == 404
    wrong_room = {"media_ids": ids[:1], "room_id": other_prop["rooms"][0]["id"]}
    assert client.post(url, json=wrong_room, headers=manager).status_code == 422
    for s in ("in_review", "completed"):
        client.patch(f"/inspections/{insp['id']}", json={"status": s}, headers=manager)
    assert client.post(url, json=ok, headers=manager).status_code == 409


def test_manager_correction_sticks(client, manager):
    prop, insp = setup_inspection(client, manager)
    m = upload(client, manager, insp["id"], "a.jpg", picture("red"), "image/jpeg").json()
    analyse(client, manager, insp["id"])
    run_pending_for(client)
    hallway = prop["rooms"][0]["id"]
    res = client.patch(f"/inspection-media/{m['id']}", json={"room_id": hallway}, headers=manager).json()
    assert (res["room_id"], res["room_source"], res["room_confidence"]) == (hallway, "human", 1.0)


def test_deleting_a_video_removes_its_frames(client, manager, media_dir):
    _, insp = setup_inspection(client, manager)
    video = upload(client, manager, insp["id"], "walk.mp4", make_video(6), "video/mp4").json()
    analyse(client, manager, insp["id"])
    run_pending_for(client)
    assert any(m["kind"] == "frame" for m in detail(client, manager, insp["id"])["media"])
    assert client.delete(f"/inspection-media/{video['id']}", headers=manager).status_code == 204
    assert detail(client, manager, insp["id"])["media"] == []
    assert list((media_dir / "inspections").rglob("*.*")) == []


def test_dashboard_counts_findings_to_review(client, manager):
    _, insp = setup_inspection(client, manager)
    for c in ("red", "green", "blue", "yellow", "purple", "orange", "pink", "teal"):
        upload(client, manager, insp["id"], f"{c}.jpg", picture(c), "image/jpeg")
    analyse(client, manager, insp["id"])
    run_pending_for(client)
    n = len(detail(client, manager, insp["id"])["findings"])
    assert n > 0
    assert client.get("/dashboard/stats", headers=manager).json()["findings_to_review"] == n


@pytest.mark.parametrize("bad", [{"room_id": None, "confidence": 1.5}])
def test_allocation_contract_rejects_bad_values(bad):
    with pytest.raises(ValueError):
        Allocation.model_validate(bad)


def test_seed_analyses_the_demo_check_in(db):
    from app.models import Finding, Media, MediaKind
    from app.seed import seed_demo_analysis, seed_demo_evidence, seed_demo_photos, seed_demo_properties

    seed_demo_properties(db)
    seed_demo_photos(db)
    seed_demo_evidence(db)
    assert seed_demo_analysis(db) == 1
    assert seed_demo_analysis(db) == 0
    frames = db.query(Media).filter_by(kind=MediaKind.frame).all()
    assert len(frames) >= 4
    # The demo video is made from the room reference photos, so its frames are matched confidently.
    assert sum(1 for f in frames if f.room_id is not None and f.room_confidence >= 0.6) >= 3
    assert db.query(Finding).count() >= 1

    # M8: the completed demo check-in gets one quote request with two quotes, once.
    from app.models import QuoteRequest
    from app.seed import seed_demo_quotes

    assert seed_demo_quotes(db) == 1
    assert seed_demo_quotes(db) == 0
    req = db.query(QuoteRequest).one()
    assert len(req.invites) == 2 and len(req.quotes) == 2
