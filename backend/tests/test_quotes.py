"""Trade quotes (M8): request, quote, compare, message, accept, resolve, and who may do what."""

import pytest

from tests.conftest import auth, login
from tests.test_analysis import detail
from tests.test_findings import analysed, complete  # noqa: F401  (fixture)


@pytest.fixture
def electrician(client):
    return auth(login(client, "electrician@pandaview.demo"))


@pytest.fixture
def trades(client, manager):
    got = client.get("/trades", headers=manager).json()
    return {t["trade_type"]: t["id"] for t in got}


@pytest.fixture
def job(client, manager, analysed, trades):  # noqa: F811
    """A completed inspection whose first finding has a quote request sent to both demo tradespeople."""
    _, d = analysed
    complete(client, manager, d["id"])
    finding = detail(client, manager, d["id"])["findings"][0]
    res = client.post(
        f"/findings/{finding['id']}/quote-request",
        json={"trade_ids": [trades["plumbing"], trades["electrical"]], "note": "Tenant home after 3pm", "needed_by": "2027-01-15"},
        headers=manager,
    )
    assert res.status_code == 200, res.text
    return res.json()


def quote(client, headers, rid, pounds, days=2, **extra):
    res = client.put(f"/quote-requests/{rid}/my-quote", json={"amount_pence": pounds * 100, "days": days, **extra}, headers=headers)
    assert res.status_code == 200, res.text
    return res.json()


def test_request_needs_a_completed_inspection_and_the_manager(client, manager, landlord, trade, analysed, trades):  # noqa: F811
    _, d = analysed
    fid = d["findings"][0]["id"]
    body = {"trade_ids": [trades["plumbing"]]}
    assert client.post(f"/findings/{fid}/quote-request", json=body, headers=manager).status_code == 409
    complete(client, manager, d["id"])
    assert client.post(f"/findings/{fid}/quote-request", json=body, headers=landlord).status_code == 403
    assert client.post(f"/findings/{fid}/quote-request", json=body, headers=trade).status_code == 403
    manager_id = client.get("/auth/me", headers=manager).json()["id"]
    bad = client.post(f"/findings/{fid}/quote-request", json={"trade_ids": [manager_id]}, headers=manager)
    assert bad.status_code == 422
    assert client.get("/trades", headers=landlord).status_code == 403


def test_request_marks_the_finding_and_shows_on_the_inspection(client, manager, job):
    assert job["status"] == "open" and job["finding_status"] == "quote_requested"
    assert len(job["invites"]) == 2 and all(i["quote"] is None for i in job["invites"])
    assert job["can_manage"] is True and job["can_accept"] is False
    f = next(x for x in detail(client, manager, job["inspection_id"])["findings"] if x["id"] == job["finding"]["id"])
    assert f["status"] == "quote_requested" and f["quote_request_id"] == job["id"]
    # Asking again with the same people adds nobody.
    again = client.post(f"/findings/{f['id']}/quote-request", json={"trade_ids": [job["invites"][0]["trade"]["id"]]}, headers=manager)
    assert again.json()["id"] == job["id"] and len(again.json()["invites"]) == 2


def test_only_invited_trades_see_the_job_and_never_other_prices(client, manager, trade, electrician, other_manager, job):
    rid = job["id"]
    seen = client.get(f"/quote-requests/{rid}", headers=trade).json()
    assert seen["address"] is None and seen["quote"] is None and seen["outcome"] == "waiting"
    assert seen["manager"]["name"] == "Maya Manager" and seen["manager"]["phone"]
    assert seen["note"] == "Tenant home after 3pm" and seen["finding"]["item"]
    assert client.get("/dashboard/stats", headers=trade).json()["quote_requests"] == 1

    quote(client, trade, rid, 180, message="Can come Monday")
    mine = quote(client, electrician, rid, 150)
    assert mine["quote"]["amount_pence"] == 15000 and "invites" not in mine
    # The plumber sees only their own quote.
    seen = client.get(f"/quote-requests/{rid}", headers=trade).json()
    assert seen["quote"]["amount_pence"] == 18000 and "15000" not in str(seen)
    assert client.get("/dashboard/stats", headers=trade).json() == {**client.get("/dashboard/stats", headers=trade).json(), "quote_requests": 0, "quotes_sent": 1}
    assert client.get(f"/quote-requests/{rid}", headers=other_manager).status_code == 404
    listed = client.get("/quote-requests", headers=trade).json()
    assert [x["label"] for x in listed] == ["Quote sent"] and listed[0]["lowest_pence"] == 18000


def test_uninvited_trade_gets_nothing(client, manager, trades, analysed, trade):  # noqa: F811
    _, d = analysed
    complete(client, manager, d["id"])
    fid = d["findings"][0]["id"]
    req = client.post(f"/findings/{fid}/quote-request", json={"trade_ids": [trades["electrical"]]}, headers=manager).json()
    assert client.get(f"/quote-requests/{req['id']}", headers=trade).status_code == 404
    assert client.put(f"/quote-requests/{req['id']}/my-quote", json={"amount_pence": 100, "days": 1}, headers=trade).status_code == 404
    assert client.get("/quote-requests", headers=trade).json() == []


def test_compare_recommend_and_landlord_accepts_first(client, manager, landlord, trade, electrician, job):
    rid = job["id"]
    quote(client, trade, rid, 180)
    quote(client, electrician, rid, 150, days=1, earliest_start="2027-01-05")
    seen = client.get(f"/quote-requests/{rid}", headers=landlord).json()
    assert [i["quote"]["amount_pence"] for i in seen["invites"]] == [15000, 18000]  # cheapest first
    assert seen["can_accept"] is True and seen["can_manage"] is False
    assert client.get("/dashboard/stats", headers=manager).json()["quotes_waiting"] == 1
    assert client.get("/dashboard/stats", headers=landlord).json()["quotes_waiting"] == 1

    plumber_quote = seen["invites"][1]["quote"]["id"]
    assert client.post(f"/quotes/{plumber_quote}/recommend", headers=landlord).status_code == 403
    rec = client.post(f"/quotes/{plumber_quote}/recommend", headers=manager).json()
    assert [i["quote"]["recommended"] for i in rec["invites"]] == [False, True]

    accepted = client.post(f"/quotes/{plumber_quote}/accept", headers=landlord)
    assert accepted.status_code == 200, accepted.text
    got = accepted.json()
    assert got["status"] == "accepted" and got["accepted_by_name"] == "Leo Landlord" and got["accepted_at"]
    assert got["finding_status"] == "quote_accepted" and got["can_accept"] is False
    assert sorted(i["quote"]["status"] for i in got["invites"]) == ["accepted", "declined"]
    # Second acceptance loses; quotes can't change any more.
    other = next(i["quote"]["id"] for i in got["invites"] if i["quote"]["status"] == "declined")
    assert client.post(f"/quotes/{other}/accept", headers=manager).status_code == 409
    assert client.put(f"/quote-requests/{rid}/my-quote", json={"amount_pence": 100, "days": 1}, headers=electrician).status_code == 409
    # The winner now sees the address; the other tradesperson sees "not chosen".
    won = client.get(f"/quote-requests/{rid}", headers=trade).json()
    assert won["outcome"] == "accepted" and won["address"]
    lost = client.get(f"/quote-requests/{rid}", headers=electrician).json()
    assert lost["outcome"] == "declined" and lost["address"] is None
    assert [x["label"] for x in client.get("/quote-requests", headers=electrician).json()] == ["Not chosen"]
    assert client.get("/dashboard/stats", headers=manager).json()["quotes_waiting"] == 0

    # Resolve: manager only, after acceptance.
    fid = got["finding"]["id"]
    assert client.post(f"/findings/{fid}/resolve", headers=landlord).status_code == 403
    done = client.post(f"/findings/{fid}/resolve", headers=manager)
    assert done.status_code == 200 and done.json()["status"] == "resolved"
    assert client.get("/quote-requests", headers=manager).json()[0]["label"] == "Resolved"


def test_withdraw_and_requote(client, manager, trade, job):
    rid = job["id"]
    sent = quote(client, trade, rid, 200)
    qid = sent["quote"]["id"]
    out = client.post(f"/quote-requests/{rid}/my-quote/withdraw", headers=trade).json()
    assert out["quote"]["status"] == "withdrawn"
    assert client.post(f"/quotes/{qid}/accept", headers=manager).status_code == 409
    assert client.post(f"/quote-requests/{rid}/my-quote/withdraw", headers=trade).status_code == 409
    again = quote(client, trade, rid, 190)
    assert again["quote"]["status"] == "submitted" and again["quote"]["id"] == qid
    assert client.post(f"/quotes/{qid}/accept", headers=manager).json()["accepted_by_name"] == "Maya Manager"


def test_quote_validation(client, trade, job):
    url = f"/quote-requests/{job['id']}/my-quote"
    assert client.put(url, json={"amount_pence": 0, "days": 1}, headers=trade).status_code == 422
    assert client.put(url, json={"amount_pence": 100, "days": 0}, headers=trade).status_code == 422
    assert client.put(url, json={"amount_pence": 100, "days": 1, "message": "x" * 1001}, headers=trade).status_code == 422


def test_messages_are_private_to_each_tradesperson(client, manager, landlord, trade, electrician, trades, job):
    rid = job["id"]
    url = f"/quote-requests/{rid}/messages"
    assert client.post(url, json={"body": "Hi"}, headers=manager).status_code == 422  # which tradesperson?
    sent = client.post(url, json={"body": "Is the leak still active?", "trade_id": trades["plumbing"]}, headers=manager)
    assert sent.status_code == 201 and sent.json()[0]["from_trade"] is False
    reply = client.post(url, json={"body": "Yes, I'll bring parts"}, headers=trade).json()
    assert [m["body"] for m in reply] == ["Is the leak still active?", "Yes, I'll bring parts"] and reply[1]["from_trade"]
    assert client.get(f"/quote-requests/{rid}", headers=electrician).json()["messages"] == []
    assert client.post(url, json={"body": "Hello"}, headers=landlord).status_code == 403
    threads = {i["trade"]["trade_type"]: len(i["messages"]) for i in client.get(f"/quote-requests/{rid}", headers=landlord).json()["invites"]}
    assert threads == {"plumbing": 2, "electrical": 0}
