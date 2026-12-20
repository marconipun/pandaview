from fastapi.testclient import TestClient


def landlord_id(client: TestClient, manager: dict) -> int:
    return client.get("/landlords", headers=manager).json()[0]["id"]


def create(client: TestClient, headers: dict, **extra) -> dict:
    body = {"name": "Flat 1", "address": "1 High St", **extra}
    res = client.post("/properties", json=body, headers=headers)
    assert res.status_code == 201, res.text
    return res.json()


# ---------- Properties ----------
def test_create_property_adds_starter_rooms(client, manager):
    prop = create(client, manager)
    assert [r["name"] for r in prop["rooms"]] == ["Hallway", "Living room", "Kitchen", "Bathroom", "Bedroom 1"]
    assert [r["sort_order"] for r in prop["rooms"]] == [0, 1, 2, 3, 4]
    assert prop["manager"]["email"] == "manager@pandaview.demo"


def test_create_property_with_custom_or_no_rooms(client, manager):
    assert create(client, manager, rooms=[])["rooms"] == []
    custom = create(client, manager, rooms=[{"name": "Studio", "kind": "living"}])
    assert [(r["name"], r["kind"]) for r in custom["rooms"]] == [("Studio", "living")]


def test_list_shows_only_own_properties(client, manager, other_manager):
    create(client, manager, name="Mine")
    create(client, other_manager, name="Theirs")
    names = [p["name"] for p in client.get("/properties", headers=manager).json()]
    assert names == ["Mine"]


def test_other_manager_gets_404_not_403(client, manager, other_manager):
    pid = create(client, manager)["id"]
    assert client.get(f"/properties/{pid}", headers=other_manager).status_code == 404
    assert client.patch(f"/properties/{pid}", json={"name": "x"}, headers=other_manager).status_code == 404
    assert client.delete(f"/properties/{pid}", headers=other_manager).status_code == 404
    assert client.post(f"/properties/{pid}/rooms", json={"name": "x"}, headers=other_manager).status_code == 404


def test_update_and_delete_property(client, manager):
    pid = create(client, manager)["id"]
    res = client.patch(f"/properties/{pid}", json={"name": "Renamed", "address": "2 Low St"}, headers=manager)
    assert (res.json()["name"], res.json()["address"]) == ("Renamed", "2 Low St")
    assert client.delete(f"/properties/{pid}", headers=manager).status_code == 204
    assert client.get(f"/properties/{pid}", headers=manager).status_code == 404


def test_blank_name_rejected(client, manager):
    res = client.post("/properties", json={"name": "", "address": "x"}, headers=manager)
    assert res.status_code == 422


# ---------- Landlord access ----------
def test_landlord_sees_linked_property_read_only(client, manager, landlord):
    pid = create(client, manager, landlord_id=landlord_id(client, manager))["id"]
    create(client, manager, name="Not linked")

    listed = client.get("/properties", headers=landlord).json()
    assert [p["id"] for p in listed] == [pid]
    assert client.get(f"/properties/{pid}", headers=landlord).status_code == 200
    # Read-only: writes are refused at the role check.
    assert client.patch(f"/properties/{pid}", json={"name": "x"}, headers=landlord).status_code == 403
    assert client.post(f"/properties/{pid}/rooms", json={"name": "x"}, headers=landlord).status_code == 403
    assert client.post(f"/properties/{pid}/inspections", json={"type": "general"}, headers=landlord).status_code == 403


def test_landlord_cannot_see_unlinked_property(client, manager, landlord):
    pid = create(client, manager)["id"]
    assert client.get(f"/properties/{pid}", headers=landlord).status_code == 404


def test_link_and_unlink_landlord(client, manager):
    pid = create(client, manager)["id"]
    lid = landlord_id(client, manager)
    assert client.patch(f"/properties/{pid}", json={"landlord_id": lid}, headers=manager).json()["landlord"]["id"] == lid
    res = client.patch(f"/properties/{pid}", json={"clear_landlord": True}, headers=manager)
    assert res.json()["landlord"] is None


def test_linking_a_non_landlord_is_rejected(client, manager, db):
    from app.models import User

    plumber_id = db.query(User).filter_by(email="plumber@pandaview.demo").one().id
    res = client.post("/properties", json={"name": "x", "address": "y", "landlord_id": plumber_id}, headers=manager)
    assert res.status_code == 422


# ---------- Trades ----------
def test_trade_has_no_property_access(client, manager, trade):
    pid = create(client, manager)["id"]
    assert client.get("/properties", headers=trade).status_code == 403
    assert client.get(f"/properties/{pid}", headers=trade).status_code == 403
    assert client.post("/properties", json={"name": "x", "address": "y"}, headers=trade).status_code == 403


# ---------- Rooms ----------
def test_add_rename_delete_room(client, manager):
    pid = create(client, manager, rooms=[])["id"]
    room = client.post(f"/properties/{pid}/rooms", json={"name": "Loft", "kind": "other"}, headers=manager).json()
    assert room["sort_order"] == 0
    renamed = client.patch(f"/rooms/{room['id']}", json={"name": "Attic", "kind": "bedroom"}, headers=manager).json()
    assert (renamed["name"], renamed["kind"]) == ("Attic", "bedroom")
    assert client.delete(f"/rooms/{room['id']}", headers=manager).status_code == 204
    assert client.get(f"/properties/{pid}", headers=manager).json()["rooms"] == []


def test_new_room_goes_last(client, manager):
    pid = create(client, manager)["id"]
    room = client.post(f"/properties/{pid}/rooms", json={"name": "Garden", "kind": "exterior"}, headers=manager).json()
    assert room["sort_order"] == 5
    assert client.get(f"/properties/{pid}", headers=manager).json()["rooms"][-1]["name"] == "Garden"


def test_reorder_rooms(client, manager):
    prop = create(client, manager)
    ids = [r["id"] for r in prop["rooms"]]
    new_order = list(reversed(ids))
    res = client.put(f"/properties/{prop['id']}/rooms/order", json={"room_ids": new_order}, headers=manager)
    assert [r["id"] for r in res.json()] == new_order
    assert [r["id"] for r in client.get(f"/properties/{prop['id']}", headers=manager).json()["rooms"]] == new_order


def test_reorder_must_list_every_room(client, manager):
    prop = create(client, manager)
    ids = [r["id"] for r in prop["rooms"]]
    res = client.put(f"/properties/{prop['id']}/rooms/order", json={"room_ids": ids[:-1]}, headers=manager)
    assert res.status_code == 422


def test_other_manager_cannot_touch_room(client, manager, other_manager):
    room_id = create(client, manager)["rooms"][0]["id"]
    assert client.patch(f"/rooms/{room_id}", json={"name": "x"}, headers=other_manager).status_code == 404
    assert client.delete(f"/rooms/{room_id}", headers=other_manager).status_code == 404
