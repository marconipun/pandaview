"""The manager reviews findings: edit, add, delete. Nobody else can, and not after completion."""

import pytest

from tests.test_analysis import analyse, detail, picture, run_pending_for
from tests.test_media import setup_inspection, upload

NEW = {
    "item": "Smoke alarm",
    "condition": "Missing from the hallway ceiling",
    "severity": "urgent",
    "recommended_action": "Fit a new smoke alarm",
}
FIELDS = ("room_id", "item", "condition", "severity", "recommended_action", "evidence_media_id")


@pytest.fixture
def analysed(client, manager):
    """An inspection of the landlord's property with AI findings."""
    landlord_id = client.get("/landlords", headers=manager).json()[0]["id"]
    prop, insp = setup_inspection(client, manager, landlord_id=landlord_id)
    for c in ("red", "green", "blue", "yellow", "purple", "orange"):
        upload(client, manager, insp["id"], f"{c}.jpg", picture(c), "image/jpeg")
    analyse(client, manager, insp["id"])
    run_pending_for(client)
    d = detail(client, manager, insp["id"])
    assert d["findings"]
    return prop, d


def complete(client, headers, iid):
    for s in ("in_progress", "in_review", "completed"):
        client.patch(f"/inspections/{iid}", json={"status": s}, headers=headers)
    assert detail(client, headers, iid)["status"] == "completed"


def body(finding, **changes):
    return {k: finding[k] for k in FIELDS} | changes


def test_edit_marks_the_finding_and_survives_a_rerun(client, manager, analysed):
    prop, d = analysed
    f = d["findings"][0]
    assert f["source"] == "ai" and f["edited"] is False

    # Saving without a change doesn't count as an edit.
    same = client.put(f"/findings/{f['id']}", json=body(f), headers=manager)
    assert same.status_code == 200 and same.json()["edited"] is False

    change = {"item": "  Door handle ", "severity": "high", "room_id": prop["rooms"][1]["id"]}
    res = client.put(f"/findings/{f['id']}", json=body(f, **change), headers=manager)
    assert res.status_code == 200, res.text
    assert res.json()["item"] == "Door handle" and res.json()["edited"] is True and res.json()["source"] == "ai"

    upload(client, manager, d["id"], "new.jpg", picture("pink"), "image/jpeg")
    analyse(client, manager, d["id"])
    run_pending_for(client)
    after = next(x for x in detail(client, manager, d["id"])["findings"] if x["id"] == f["id"])
    assert {k: after[k] for k in FIELDS} == {k: res.json()[k] for k in FIELDS}


def test_moving_a_picture_leaves_edited_findings_alone(client, manager, analysed):
    prop, d = analysed
    f = d["findings"][0]
    chosen, other = prop["rooms"][1]["id"], prop["rooms"][2]["id"]
    client.put(f"/findings/{f['id']}", json=body(f, room_id=chosen, item="Edited"), headers=manager)
    client.patch(f"/inspection-media/{f['evidence_media_id']}", json={"room_id": other}, headers=manager)
    after = next(x for x in detail(client, manager, d["id"])["findings"] if x["id"] == f["id"])
    assert after["room_id"] == chosen


def test_add_a_finding_with_and_without_evidence(client, manager, analysed):
    prop, d = analysed
    url = f"/inspections/{d['id']}/findings"
    plain = client.post(url, json=NEW, headers=manager)
    assert plain.status_code == 201, plain.text
    got = plain.json()
    assert (got["source"], got["edited"], got["confidence"], got["room_id"]) == ("manual", False, None, None)

    photo = d["media"][0]["id"]
    full = client.post(url, json=NEW | {"room_id": prop["rooms"][0]["id"], "evidence_media_id": photo}, headers=manager)
    assert full.status_code == 201 and full.json()["evidence_media_id"] == photo
    assert {plain.json()["id"], full.json()["id"]} <= {f["id"] for f in detail(client, manager, d["id"])["findings"]}


def test_deleted_finding_stays_deleted_after_a_rerun(client, manager, analysed):
    _, d = analysed
    fid = d["findings"][0]["id"]
    assert client.delete(f"/findings/{fid}", headers=manager).status_code == 204
    assert client.delete(f"/findings/{fid}", headers=manager).status_code == 404
    analyse(client, manager, d["id"])
    run_pending_for(client)
    left = detail(client, manager, d["id"])["findings"]
    assert len(left) == len(d["findings"]) - 1 and fid not in {f["id"] for f in left}


@pytest.mark.parametrize("bad", [{"item": "   "}, {"condition": ""}, {"severity": "awful"}, {"item": "x" * 121},
                                 {"recommended_action": None}])
def test_invalid_values_are_rejected(client, manager, analysed, bad):
    _, d = analysed
    assert client.post(f"/inspections/{d['id']}/findings", json=NEW | bad, headers=manager).status_code == 422
    f = d["findings"][0]
    assert client.put(f"/findings/{f['id']}", json=body(f, **bad), headers=manager).status_code == 422


def test_room_and_evidence_must_belong_to_the_inspection(client, manager, analysed):
    _, d = analysed
    other_prop, other = setup_inspection(client, manager)
    foreign = upload(client, manager, other["id"], "x.jpg", picture("red"), "image/jpeg").json()["id"]
    f = d["findings"][0]
    for bad in ({"room_id": other_prop["rooms"][0]["id"]}, {"evidence_media_id": foreign}, {"evidence_media_id": 99999}):
        assert client.post(f"/inspections/{d['id']}/findings", json=NEW | bad, headers=manager).status_code == 422
        assert client.put(f"/findings/{f['id']}", json=body(f, **bad), headers=manager).status_code == 422


def test_only_this_inspections_manager_can_change_findings(client, manager, other_manager, landlord, trade, analysed):
    _, d = analysed
    f = d["findings"][0]
    for headers, code in ((landlord, 403), (trade, 403), (other_manager, 404)):
        assert client.post(f"/inspections/{d['id']}/findings", json=NEW, headers=headers).status_code == code
        assert client.put(f"/findings/{f['id']}", json=body(f, item="Hacked"), headers=headers).status_code == code
        assert client.delete(f"/findings/{f['id']}", headers=headers).status_code == code


def test_completed_inspection_is_locked_and_landlord_sees_the_reviewed_version(client, manager, landlord, analysed):
    _, d = analysed
    f = d["findings"][0]
    client.put(f"/findings/{f['id']}", json=body(f, item="Reviewed item"), headers=manager)
    added = client.post(f"/inspections/{d['id']}/findings", json=NEW, headers=manager).json()
    complete(client, manager, d["id"])
    assert client.post(f"/inspections/{d['id']}/findings", json=NEW, headers=manager).status_code == 409
    assert client.put(f"/findings/{f['id']}", json=body(f, item="Late"), headers=manager).status_code == 409
    assert client.delete(f"/findings/{f['id']}", headers=manager).status_code == 409
    seen = {x["id"]: x["item"] for x in detail(client, landlord, d["id"])["findings"]}
    assert seen[f["id"]] == "Reviewed item" and added["id"] in seen
