"""Reports (M7): create, read, share, sign, revoke, and who may do what."""

import base64
import io
from datetime import UTC, datetime, timedelta

import pytest
from PIL import Image

from app.models import ShareLink, Signature
from app.routers.reports import hash_token
from tests.test_findings import analysed, complete  # noqa: F401  (fixture)


def signature_png() -> str:
    img = Image.new("RGBA", (300, 100), (0, 0, 0, 0))
    for x in range(20, 280):
        img.putpixel((x, 50), (27, 35, 48, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


@pytest.fixture
def report(client, manager, analysed):  # noqa: F811
    _, d = analysed
    complete(client, manager, d["id"])
    res = client.post(f"/inspections/{d['id']}/report", headers=manager)
    assert res.status_code == 201, res.text
    return res.json()


def share(client, manager, report_id, **body):
    res = client.post(f"/reports/{report_id}/links", json=body, headers=manager)
    assert res.status_code == 201, res.text
    return res.json()


def test_report_needs_a_completed_inspection(client, manager, analysed):  # noqa: F811
    _, d = analysed
    res = client.post(f"/inspections/{d['id']}/report", headers=manager)
    assert res.status_code == 409


def test_report_content_matches_the_reviewed_findings(client, manager, analysed, report):  # noqa: F811
    _, d = analysed
    findings = [f for r in report["rooms"] for f in r["findings"]]
    assert len(findings) == len(d["findings"])
    assert sum(report["severity_counts"].values()) == len(d["findings"])
    assert report["property_name"] and report["manager_name"] == "Maya Manager"
    assert report["landlord_name"] == "Leo Landlord"
    assert report["links"] == [] and report["signatures"] == []
    assert any(r["photos"] for r in report["rooms"])
    assert all(f["evidence"]["thumb_url"] for f in findings if f["evidence"])
    # Asking again returns the same report.
    again = client.post(f"/inspections/{d['id']}/report", headers=manager)
    assert again.status_code == 200 and again.json()["id"] == report["id"]


def test_who_can_read_the_report(client, manager, landlord, other_manager, trade, report):
    rid, iid = report["id"], report["inspection_id"]
    got = client.get(f"/reports/{rid}", headers=landlord)
    assert got.status_code == 200
    assert got.json()["links"] is None  # links are the manager's
    assert got.json()["can_sign"] is True
    assert client.get(f"/inspections/{iid}/report", headers=landlord).status_code == 200
    assert client.get(f"/reports/{rid}", headers=other_manager).status_code == 404
    assert client.get(f"/reports/{rid}", headers=trade).status_code == 403
    assert client.post(f"/reports/{rid}/links", json={}, headers=landlord).status_code == 403
    assert client.post(f"/reports/{rid}/links", json={}, headers=other_manager).status_code == 404
    assert [r["id"] for r in client.get("/reports", headers=landlord).json()] == [rid]
    assert client.get("/reports", headers=other_manager).json() == []


def test_share_link_is_read_only_and_stored_hashed(client, manager, report, db):
    link = share(client, manager, report["id"], label="Tenant", days=7)
    token = link["token"]
    assert link["status"] == "active" and len(token) >= 40
    stored = db.query(ShareLink).one()
    assert stored.token_hash == hash_token(token) and token not in stored.token_hash

    res = client.get(f"/public/reports/{token}")  # no login
    assert res.status_code == 200
    assert res.headers["x-robots-tag"].startswith("noindex") and res.headers["cache-control"] == "no-store"
    assert res.json()["links"] is None and res.json()["id"] == report["id"]
    listed = client.get(f"/reports/{report['id']}", headers=manager).json()["links"][0]
    assert listed["open_count"] == 1 and listed["last_opened_at"] and "token" not in listed
    # The link only reads: it can't reach the signed-in routes.
    assert client.get(f"/reports/{report['id']}", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_wrong_revoked_and_expired_links_show_nothing(client, manager, landlord, report, db):
    assert client.get("/public/reports/not-a-real-link-at-all-xxxxxxxx").status_code == 404
    link = share(client, manager, report["id"])
    assert client.post(f"/share-links/{link['id']}/revoke", headers=landlord).status_code == 403
    revoked = client.post(f"/share-links/{link['id']}/revoke", headers=manager)
    assert revoked.status_code == 200 and revoked.json()["status"] == "revoked"
    assert client.get(f"/public/reports/{link['token']}").status_code == 404
    sign = {"name": "Tina Tenant", "accepted": True}
    assert client.post(f"/public/reports/{link['token']}/sign", json=sign).status_code == 404

    old = share(client, manager, report["id"])
    row = db.get(ShareLink, old["id"])
    row.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    db.commit()
    assert client.get(f"/public/reports/{old['token']}").status_code == 404
    statuses = [x["status"] for x in client.get(f"/reports/{report['id']}", headers=manager).json()["links"]]
    assert statuses == ["expired", "revoked"]


def test_sign_through_a_link_with_a_drawn_signature(client, manager, report):
    link = share(client, manager, report["id"])
    url = f"/public/reports/{link['token']}/sign"
    assert client.post(url, json={"name": "Tina Tenant", "accepted": False}).status_code == 422
    assert client.post(url, json={"name": " ", "accepted": True}).status_code == 422
    bad = {"name": "Tina Tenant", "accepted": True, "signature_png": "data:image/png;base64,bm90IGFuIGltYWdl"}
    assert client.post(url, json=bad).status_code == 422

    res = client.post(url, json={"name": "  Tina   Tenant ", "accepted": True, "signature_png": signature_png()})
    assert res.status_code == 200, res.text
    sig = res.json()["signatures"][0]
    assert sig["name"] == "Tina Tenant" and sig["via"] == "link" and sig["image_url"]
    assert client.get(sig["image_url"].replace("http://localhost:8000", "")).status_code == 200
    seen = client.get(f"/reports/{report['id']}", headers=manager).json()
    assert seen["signatures"][0]["name"] == "Tina Tenant" and seen["links"][0]["signatures"] == 1
    # Revoking later keeps the signature.
    client.post(f"/share-links/{link['id']}/revoke", headers=manager)
    assert client.get(f"/reports/{report['id']}", headers=manager).json()["signatures"]


def test_landlord_signs_once_in_the_app(client, manager, landlord, report):
    rid = report["id"]
    assert client.get("/dashboard/stats", headers=landlord).json()["reports_to_sign"] == 1
    assert client.post(f"/reports/{rid}/sign", json={"name": "Leo Landlord", "accepted": True}, headers=manager).status_code == 403
    res = client.post(f"/reports/{rid}/sign", json={"name": "Leo Landlord", "accepted": True}, headers=landlord)
    assert res.status_code == 200, res.text
    assert res.json()["can_sign"] is False and res.json()["signatures"][0]["via"] == "app"
    again = client.post(f"/reports/{rid}/sign", json={"name": "Leo Landlord", "accepted": True}, headers=landlord)
    assert again.status_code == 409
    assert client.get("/dashboard/stats", headers=landlord).json()["reports_to_sign"] == 0
    assert client.get("/reports", headers=landlord).json()[0]["signed_by_me"] is True


def test_report_is_a_frozen_copy(client, manager, report, db):
    """Later changes to the property don't change a report someone may have signed."""
    prop_id = client.get(f"/inspections/{report['inspection_id']}", headers=manager).json()["property_id"]
    client.patch(f"/properties/{prop_id}", json={"name": "Renamed"}, headers=manager)
    assert client.get(f"/reports/{report['id']}", headers=manager).json()["property_name"] == report["property_name"]


def test_deleting_the_property_removes_reports_and_signature_files(client, manager, report, db, tmp_path):
    link = share(client, manager, report["id"])
    client.post(f"/public/reports/{link['token']}/sign", json={"name": "Tina Tenant", "accepted": True, "signature_png": signature_png()})
    key = db.query(Signature).one().image_key
    from app.storage import get_storage

    assert get_storage().path_of(key).is_file()
    prop_id = client.get(f"/inspections/{report['inspection_id']}", headers=manager).json()["property_id"]
    assert client.delete(f"/properties/{prop_id}", headers=manager).status_code == 204
    assert not get_storage().path_of(key).is_file()
    assert client.get(f"/public/reports/{link['token']}").status_code == 404
