import pytest
from fastapi.testclient import TestClient


def new_property(client: TestClient, headers: dict, **extra) -> dict:
    return client.post("/properties", json={"name": "Flat", "address": "1 St", **extra}, headers=headers).json()


def start(client: TestClient, headers: dict, pid: int, type_: str = "check_in") -> dict:
    res = client.post(f"/properties/{pid}/inspections", json={"type": type_}, headers=headers)
    assert res.status_code == 201, res.text
    return res.json()


@pytest.mark.parametrize("type_", ["check_in", "check_out", "mid_term", "general"])
def test_start_each_inspection_type(client, manager, type_):
    pid = new_property(client, manager)["id"]
    insp = start(client, manager, pid, type_)
    assert (insp["type"], insp["status"]) == (type_, "draft")


def test_unknown_type_rejected(client, manager):
    pid = new_property(client, manager)["id"]
    assert client.post(f"/properties/{pid}/inspections", json={"type": "party"}, headers=manager).status_code == 422


def test_inspection_detail_includes_property_rooms(client, manager):
    prop = new_property(client, manager)
    insp = start(client, manager, prop["id"])
    detail = client.get(f"/inspections/{insp['id']}", headers=manager).json()
    assert detail["property"]["name"] == "Flat"
    assert [r["name"] for r in detail["rooms"]] == [r["name"] for r in prop["rooms"]]


def test_status_moves_forward_through_workflow(client, manager):
    iid = start(client, manager, new_property(client, manager)["id"])["id"]
    for status in ["in_progress", "in_review", "in_progress", "in_review", "completed"]:
        res = client.patch(f"/inspections/{iid}", json={"status": status}, headers=manager)
        assert res.status_code == 200, res.text
        assert res.json()["status"] == status


@pytest.mark.parametrize(("path", "bad"), [([], "completed"), ([], "in_review"), (["in_progress"], "draft")])
def test_invalid_status_moves_rejected(client, manager, path, bad):
    iid = start(client, manager, new_property(client, manager)["id"])["id"]
    for s in path:
        client.patch(f"/inspections/{iid}", json={"status": s}, headers=manager)
    assert client.patch(f"/inspections/{iid}", json={"status": bad}, headers=manager).status_code == 409


def test_completed_is_final(client, manager):
    iid = start(client, manager, new_property(client, manager)["id"])["id"]
    for s in ["in_progress", "in_review", "completed"]:
        client.patch(f"/inspections/{iid}", json={"status": s}, headers=manager)
    assert client.patch(f"/inspections/{iid}", json={"status": "in_progress"}, headers=manager).status_code == 409


def test_only_draft_can_be_deleted(client, manager):
    pid = new_property(client, manager)["id"]
    draft = start(client, manager, pid)["id"]
    assert client.delete(f"/inspections/{draft}", headers=manager).status_code == 204
    started = start(client, manager, pid)["id"]
    client.patch(f"/inspections/{started}", json={"status": "in_progress"}, headers=manager)
    assert client.delete(f"/inspections/{started}", headers=manager).status_code == 409


def test_newest_inspection_listed_first(client, manager):
    pid = new_property(client, manager)["id"]
    first = start(client, manager, pid, "check_in")["id"]
    second = start(client, manager, pid, "mid_term")["id"]
    ids = [i["id"] for i in client.get(f"/properties/{pid}", headers=manager).json()["inspections"]]
    assert ids == [second, first]
    listed = client.get("/properties", headers=manager).json()[0]
    assert listed["latest_inspection"]["id"] == second
    assert listed["open_inspections"] == 2


def test_other_manager_cannot_see_inspection(client, manager, other_manager):
    iid = start(client, manager, new_property(client, manager)["id"])["id"]
    assert client.get(f"/inspections/{iid}", headers=other_manager).status_code == 404
    assert client.patch(f"/inspections/{iid}", json={"status": "in_progress"}, headers=other_manager).status_code == 404


def test_landlord_reads_but_cannot_change_inspection(client, manager, landlord):
    lid = client.get("/landlords", headers=manager).json()[0]["id"]
    iid = start(client, manager, new_property(client, manager, landlord_id=lid)["id"])["id"]
    assert client.get(f"/inspections/{iid}", headers=landlord).status_code == 200
    assert client.patch(f"/inspections/{iid}", json={"status": "in_progress"}, headers=landlord).status_code == 403


def test_trade_cannot_see_inspection(client, manager, trade):
    iid = start(client, manager, new_property(client, manager)["id"])["id"]
    assert client.get(f"/inspections/{iid}", headers=trade).status_code == 403


def test_deleting_property_removes_its_inspections(client, manager):
    pid = new_property(client, manager)["id"]
    iid = start(client, manager, pid)["id"]
    client.delete(f"/properties/{pid}", headers=manager)
    assert client.get(f"/inspections/{iid}", headers=manager).status_code == 404


# ---------- Dashboard ----------
def test_dashboard_stats_per_role(client, manager, landlord, trade, other_manager):
    lid = client.get("/landlords", headers=manager).json()[0]["id"]
    linked = new_property(client, manager, landlord_id=lid)["id"]
    new_property(client, manager)
    new_property(client, other_manager)
    iid = start(client, manager, linked)["id"]
    for s in ["in_progress", "in_review", "completed"]:
        client.patch(f"/inspections/{iid}", json={"status": s}, headers=manager)
    start(client, manager, linked)

    m = client.get("/dashboard/stats", headers=manager).json()
    assert (m["properties"], m["open_inspections"]) == (2, 1)
    l_ = client.get("/dashboard/stats", headers=landlord).json()
    assert (l_["properties"], l_["open_inspections"]) == (1, 1)
    t = client.get("/dashboard/stats", headers=trade).json()
    assert (t["properties"], t["open_inspections"]) == (0, 0)
