"""People page (M6b): a manager's own landlords and tradespeople, one-time sign-in links, and the safety rules
for people who work with several managers (D-023)."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import update

from app.models import Invite
from tests.conftest import auth, login
from tests.test_quotes import job, quote, trades  # noqa: F401  (fixtures)
from tests.test_findings import analysed, complete  # noqa: F401  (fixture)


def add(client, headers, **body):
    body = {"role": "trade", "name": "Gail Gasfitter", "email": "gail@example.com", "phone": "07700 900111",
            "trade_type": "gas", **body}
    return client.post("/people", json=body, headers=headers)


def accept(client, token, password="long-enough-1"):
    return client.post(f"/public/invites/{token}", json={"password": password})


def person(client, headers, email):
    return next(p for p in client.get("/people", headers=headers).json() if p["email"] == email)


def test_each_manager_sees_only_their_own_people(client, manager, other_manager, landlord, trade):
    mine = client.get("/people", headers=manager).json()
    assert {p["email"] for p in mine} == {
        "landlord@pandaview.demo", "plumber@pandaview.demo", "electrician@pandaview.demo"}
    assert all(p["status"] == "active" and not p["added_by_me"] for p in mine)
    assert next(p for p in mine if p["role"] == "landlord")["properties"] == []
    assert client.get("/people", headers=other_manager).json() == []
    assert client.get("/landlords", headers=other_manager).json() == []
    assert client.get("/trades", headers=other_manager).json() == []
    for headers in (landlord, trade):
        assert client.get("/people", headers=headers).status_code == 403
        assert add(client, headers).status_code == 403


def test_new_person_gets_a_one_time_link_and_can_then_sign_in(client, manager):
    res = add(client, manager)
    assert res.status_code == 201, res.text
    body = res.json()
    token, row = body["invite_token"], body["person"]
    assert token and body["existing_account"] is False
    assert row["status"] == "invited" and row["added_by_me"] and row["can_edit"]
    # Can't sign in before setting a password.
    assert client.post("/auth/login", json={"email": "gail@example.com", "password": ""}).status_code == 401

    info = client.get(f"/public/invites/{token}").json()
    assert info == {"name": "Gail Gasfitter", "email": "gail@example.com", "role": "trade", "invited_by": "Maya Manager"}
    assert accept(client, token, "short").status_code == 422
    signed_in = accept(client, token)
    assert signed_in.status_code == 200 and signed_in.json()["user"]["email"] == "gail@example.com"
    assert client.get("/auth/me", headers=auth(signed_in.json()["access_token"])).status_code == 200
    assert login(client, "gail@example.com", "long-enough-1")

    # The link works once.
    assert client.get(f"/public/invites/{token}").status_code == 404
    assert accept(client, token, "another-password").status_code == 404
    gail = person(client, manager, "gail@example.com")
    assert gail["status"] == "active" and gail["can_edit"] is False
    assert gail["id"] in [t["id"] for t in client.get("/trades", headers=manager).json()]


def test_links_expire_and_a_new_link_replaces_the_old_one(client, manager, db):
    first = add(client, manager).json()
    pid = first["person"]["id"]
    second = client.post(f"/people/{pid}/invite", headers=manager)
    assert second.status_code == 200
    assert client.get(f"/public/invites/{first['invite_token']}").status_code == 404  # replaced
    token = second.json()["invite_token"]
    db.execute(update(Invite).values(expires_at=datetime.now(UTC) - timedelta(minutes=1)))
    db.commit()
    assert client.get(f"/public/invites/{token}").status_code == 404
    assert accept(client, token).status_code == 404
    assert client.get("/public/invites/not-a-real-token").status_code == 404


def test_no_new_link_or_detail_changes_once_the_person_is_active(client, manager):
    """Otherwise a manager could reset the password of someone who also works for others and take over."""
    created = add(client, manager).json()
    pid = created["person"]["id"]
    assert client.patch(f"/people/{pid}", json={"name": "Gail G."}, headers=manager).json()["name"] == "Gail G."
    accept(client, created["invite_token"])
    assert client.post(f"/people/{pid}/invite", headers=manager).status_code == 403
    assert client.patch(f"/people/{pid}", json={"email": "evil@example.com"}, headers=manager).status_code == 403
    assert client.patch(f"/people/{pid}", json={"name": "Someone else"}, headers=manager).status_code == 403
    noted = client.patch(f"/people/{pid}", json={"note": "Prefers texts"}, headers=manager)
    assert noted.status_code == 200 and noted.json()["note"] == "Prefers texts"
    # Seeded people weren't added by this manager: never editable, no links.
    plumber = person(client, manager, "plumber@pandaview.demo")
    assert client.post(f"/people/{plumber['id']}/invite", headers=manager).status_code == 403
    assert client.patch(f"/people/{plumber['id']}", json={"phone": "1"}, headers=manager).status_code == 403


def test_an_existing_account_is_linked_not_duplicated(client, manager, other_manager, trade):
    res = add(client, other_manager, name="Whatever", email="PLUMBER@pandaview.demo", trade_type="plumbing")
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["existing_account"] is True and body["invite_token"] is None
    row = body["person"]
    assert row["name"] == "Pat Plumber" and row["status"] == "active" and row["can_edit"] is False
    # Other manager can't make a sign-in link or change details for Pat.
    assert client.post(f"/people/{row['id']}/invite", headers=other_manager).status_code == 403
    assert add(client, other_manager, email="plumber@pandaview.demo").status_code == 409  # already in the list
    assert add(client, other_manager, role="landlord", email="plumber@pandaview.demo").status_code == 409
    assert add(client, other_manager, role="landlord", email="manager@pandaview.demo").status_code == 409
    # Pat's own sign-in is unchanged.
    assert login(client, "plumber@pandaview.demo")


def test_property_and_quotes_only_use_my_own_people(client, manager, other_manager, analysed, trades):  # noqa: F811
    leo = person(client, manager, "landlord@pandaview.demo")
    made = client.post("/properties", json={"name": "Elsewhere", "address": "1 Road", "landlord_id": leo["id"]},
                       headers=other_manager)
    assert made.status_code == 422  # not on Olga's list
    add(client, other_manager, role="landlord", name="L", email="landlord@pandaview.demo")
    made = client.post("/properties", json={"name": "Elsewhere", "address": "1 Road", "landlord_id": leo["id"]},
                       headers=other_manager)
    assert made.status_code == 201

    # A tradesperson who isn't on Maya's list can't be sent her job.
    stranger = add(client, other_manager, email="sam@example.com", name="Sam").json()["person"]["id"]
    _, d = analysed
    complete(client, manager, d["id"])
    fid = d["findings"][0]["id"]
    bad = client.post(f"/findings/{fid}/quote-request", json={"trade_ids": [stranger]}, headers=manager)
    assert bad.status_code == 422


def test_pause_is_per_manager_and_hides_my_jobs(client, manager, other_manager, trade, job, trades):  # noqa: F811
    pat = trades["plumbing"]
    quote(client, trade, job["id"], 80)
    assert len(client.get("/quote-requests", headers=trade).json()) == 1
    # Olga also works with Pat.
    add(client, other_manager, email="plumber@pandaview.demo")

    paused = client.post(f"/people/{pat}/pause", headers=manager)
    assert paused.status_code == 200 and paused.json()["status"] == "paused"
    assert pat not in [t["id"] for t in client.get("/trades", headers=manager).json()]
    assert client.get("/quote-requests", headers=trade).json() == []
    assert client.get(f"/quote-requests/{job['id']}", headers=trade).status_code == 404
    r = client.put(f"/quote-requests/{job['id']}/my-quote", json={"amount_pence": 100, "days": 1}, headers=trade)
    assert r.status_code == 404
    assert client.get("/dashboard/stats", headers=trade).json()["quotes_sent"] == 0
    # Not a global lockout: Pat still signs in and is still on Olga's list.
    assert login(client, "plumber@pandaview.demo")
    assert pat in [t["id"] for t in client.get("/trades", headers=other_manager).json()]

    assert client.post(f"/people/{pat}/resume", headers=manager).json()["status"] == "active"
    assert len(client.get("/quote-requests", headers=trade).json()) == 1


def test_a_linked_landlord_cant_be_paused_or_removed(client, manager, landlord):
    leo = person(client, manager, "landlord@pandaview.demo")
    prop = client.post("/properties", json={"name": "Mine", "address": "2 Road", "landlord_id": leo["id"]},
                       headers=manager).json()
    assert person(client, manager, "landlord@pandaview.demo")["properties"] == ["Mine"]
    assert client.post(f"/people/{leo['id']}/pause", headers=manager).status_code == 409
    assert client.delete(f"/people/{leo['id']}", headers=manager).status_code == 409
    client.patch(f"/properties/{prop['id']}", json={"clear_landlord": True}, headers=manager)
    assert client.delete(f"/people/{leo['id']}", headers=manager).status_code == 204
    assert client.get("/landlords", headers=manager).json() == []
    assert login(client, "landlord@pandaview.demo")  # the account itself stays
    assert client.delete(f"/people/{leo['id']}", headers=manager).status_code == 404


def test_removing_an_unused_invite_cancels_its_link(client, manager, other_manager):
    created = add(client, manager).json()
    pid = created["person"]["id"]
    assert client.delete(f"/people/{pid}", headers=other_manager).status_code == 404
    assert client.patch(f"/people/{pid}", json={"name": "x"}, headers=other_manager).status_code == 404
    assert client.delete(f"/people/{pid}", headers=manager).status_code == 204
    assert client.get(f"/public/invites/{created['invite_token']}").status_code == 404
