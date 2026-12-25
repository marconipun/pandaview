"""CTO (D-025): company insights, read-only access to everything, accounts, and the demo safety rules."""

import pytest

from app.models import Role, User
from app.security import hash_password
from tests.conftest import auth, login
from tests.test_findings import analysed  # noqa: F401  (fixture)
from tests.test_media import setup_inspection


@pytest.fixture
def demo_cto(client):
    return auth(login(client, "cto@pandaview.demo"))


@pytest.fixture
def real(client, session_factory):
    """A real company next to the demo one: a CTO and a manager with their own property."""
    with session_factory() as s:
        s.add_all([
            User(email="cto@acme.example", name="Ada Admin", role=Role.cto, password_hash=hash_password("pw-12345")),
            User(email="rex@acme.example", name="Rex Real", role=Role.manager, password_hash=hash_password("pw-12345")),
        ])
        s.commit()
    rex = auth(login(client, "rex@acme.example", "pw-12345"))
    setup_inspection(client, rex, name="Real House")
    return auth(login(client, "cto@acme.example", "pw-12345")), rex


def test_cto_is_a_demo_login(client):
    roles = {a["role"] for a in client.get("/auth/demo-accounts").json()}
    assert "cto" in roles


def test_insights_cover_the_company(client, manager, demo_cto, analysed):
    prop, d = analysed
    data = client.get("/admin/insights", headers=demo_cto).json()
    assert data["demo"] is True
    assert data["properties"] >= 1
    assert sum(c["count"] for c in data["findings_by_severity"]) == len(d["findings"])
    assert {c["label"] for c in data["inspections_by_status"]} == {"draft", "in_progress", "in_review", "completed"}
    assert data["ai_jobs"] == [{"label": "mock", "count": 1}] and data["pictures_analysed"] == 6
    maya = next(m for m in data["managers"] if m["name"] == "Maya Manager")
    assert maya["findings_to_review"] == len(d["findings"])
    roles = {p["role"]: p for p in data["people"]}
    assert roles["trade"]["active"] == 2 and roles["landlord"]["active"] == 1
    assert len(data["months"]) == 6 and data["months"][-1]["findings"] == len(d["findings"])
    # Only the CTO.
    for headers in (manager,):
        assert client.get("/admin/insights", headers=headers).status_code == 403


def test_cto_reads_everything_but_changes_nothing(client, manager, landlord, demo_cto, analysed):
    prop, d = analysed
    # Sees AI drafts before completion (the landlord doesn't).
    assert client.get(f"/inspections/{d['id']}", headers=demo_cto).json()["findings"]
    assert client.get(f"/inspections/{d['id']}", headers=landlord).json()["findings"] == []
    assert prop["id"] in {p["id"] for p in client.get("/properties", headers=demo_cto).json()}
    assert client.get(f"/properties/{prop['id']}", headers=demo_cto).status_code == 200
    assert client.get("/quote-requests", headers=demo_cto).status_code == 200
    f = d["findings"][0]
    for method, url, body in [
        ("post", "/properties", {"name": "X", "address": "Y"}),
        ("patch", f"/properties/{prop['id']}", {"name": "Hacked"}),
        ("post", f"/inspections/{d['id']}/findings", {}),
        ("delete", f"/findings/{f['id']}", None),
        ("post", f"/inspections/{d['id']}/analysis", None),
        ("post", "/people", {"role": "trade", "name": "A", "email": "a@example.com"}),
    ]:
        res = client.request(method, url, json=body, headers=demo_cto)
        assert res.status_code in (403, 422), (url, res.status_code)
        assert res.status_code == 403 or method == "post"
    assert client.get(f"/properties/{prop['id']}", headers=manager).json()["name"] != "Hacked"


def test_demo_cto_sees_only_the_demo_company_and_cannot_change_accounts(client, demo_cto, real):
    real_cto, rex = real
    names = {p["name"] for p in client.get("/properties", headers=demo_cto).json()}
    assert "Real House" not in names
    real_house = next(p for p in client.get("/properties", headers=real_cto).json() if p["name"] == "Real House")
    assert client.get(f"/properties/{real_house['id']}", headers=demo_cto).status_code == 404
    assert "Rex Real" not in {m["name"] for m in client.get("/admin/insights", headers=demo_cto).json()["managers"]}

    accounts = client.get("/admin/accounts", headers=demo_cto).json()
    assert accounts["can_manage"] is False
    emails = {a["email"] for a in accounts["accounts"]}
    assert "rex@acme.example" not in emails and "cto@acme.example" not in emails
    assert not any(a["can_suspend"] for a in accounts["accounts"])
    maya = next(a for a in accounts["accounts"] if a["email"] == "manager@pandaview.demo")
    res = client.post(f"/admin/accounts/{maya['id']}/suspend", headers=demo_cto)
    assert res.status_code == 403 and "demo" in res.json()["detail"]
    res = client.post("/admin/managers", json={"name": "N", "email": "n@example.com"}, headers=demo_cto)
    assert res.status_code == 403


def test_real_cto_suspends_and_reactivates(client, real):
    real_cto, rex = real
    accounts = client.get("/admin/accounts", headers=real_cto).json()
    assert accounts["can_manage"] is True
    by_email = {a["email"]: a for a in accounts["accounts"]}
    assert by_email["rex@acme.example"]["can_suspend"] is True
    assert by_email["manager@pandaview.demo"]["can_suspend"] is False  # demo accounts stay usable
    assert by_email["cto@acme.example"]["can_suspend"] is False

    rid = by_email["rex@acme.example"]["id"]
    assert client.post(f"/admin/accounts/{rid}/suspend", headers=real_cto).json()["status"] == "suspended"
    assert client.get("/properties", headers=rex).status_code == 401  # signed out everywhere
    res = client.post("/auth/login", json={"email": "rex@acme.example", "password": "pw-12345"})
    assert res.status_code == 403 and "suspended" in res.json()["detail"]
    assert client.post(f"/admin/accounts/{rid}/reactivate", headers=real_cto).json()["status"] == "active"
    login(client, "rex@acme.example", "pw-12345")

    for email in ("manager@pandaview.demo", "cto@acme.example", "cto@pandaview.demo"):
        target = by_email.get(email)
        if target:
            assert client.post(f"/admin/accounts/{target['id']}/suspend", headers=real_cto).status_code == 403


def test_real_cto_adds_a_manager_with_a_sign_in_link(client, real):
    real_cto, _ = real
    res = client.post("/admin/managers", json={"name": "Nina New", "email": "Nina@Acme.example"}, headers=real_cto)
    assert res.status_code == 201, res.text
    created = res.json()
    assert created["account"]["status"] == "invited" and created["account"]["role"] == "manager"
    res = client.post("/auth/login", json={"email": "nina@acme.example", "password": ""})
    assert res.status_code in (401, 422)
    signed_in = client.post(f"/public/invites/{created['invite_token']}", json={"password": "long-enough-1"})
    assert signed_in.status_code == 200 and signed_in.json()["user"]["role"] == "manager"
    assert client.post("/admin/managers", json={"name": "N", "email": "nina@acme.example"},
                       headers=real_cto).status_code == 409
