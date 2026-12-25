import pytest
from fastapi.testclient import TestClient

from tests.conftest import auth, login


def test_health(client: TestClient):
    assert client.get("/health").json() == {"status": "ok"}


@pytest.mark.parametrize(
    ("email", "role"),
    [
        ("manager@pandaview.demo", "manager"),
        ("landlord@pandaview.demo", "landlord"),
        ("plumber@pandaview.demo", "trade"),
    ],
)
def test_each_demo_role_can_log_in_and_read_me(client: TestClient, email: str, role: str):
    res = client.post("/auth/login", json={"email": email, "password": "demo1234"})
    assert res.status_code == 200
    body = res.json()
    assert body["user"]["role"] == role
    assert "password_hash" not in body["user"]

    me = client.get("/auth/me", headers=auth(body["access_token"]))
    assert me.status_code == 200
    assert me.json()["email"] == email


def test_email_is_case_insensitive(client: TestClient):
    res = client.post("/auth/login", json={"email": "Manager@PandaView.demo", "password": "demo1234"})
    assert res.status_code == 200


def test_wrong_password_rejected(client: TestClient):
    res = client.post("/auth/login", json={"email": "manager@pandaview.demo", "password": "nope"})
    assert res.status_code == 401
    assert res.json()["detail"] == "Incorrect email or password"


def test_unknown_email_gives_same_error(client: TestClient):
    res = client.post("/auth/login", json={"email": "ghost@pandaview.demo", "password": "demo1234"})
    assert res.status_code == 401
    assert res.json()["detail"] == "Incorrect email or password"


def test_me_requires_token(client: TestClient):
    assert client.get("/auth/me").status_code == 401


def test_me_rejects_bad_token(client: TestClient):
    assert client.get("/auth/me", headers=auth("not-a-jwt")).status_code == 401


def test_role_check_allows_manager(client: TestClient):
    token = login(client, "manager@pandaview.demo")
    assert client.get("/manager-only", headers=auth(token)).status_code == 200


@pytest.mark.parametrize("email", ["landlord@pandaview.demo", "plumber@pandaview.demo"])
def test_role_check_blocks_other_roles(client: TestClient, email: str):
    token = login(client, email)
    assert client.get("/manager-only", headers=auth(token)).status_code == 403


def test_demo_accounts_listed(client: TestClient):
    roles = {a["role"] for a in client.get("/auth/demo-accounts").json()}
    assert roles == {"manager", "landlord", "trade", "cto"}
