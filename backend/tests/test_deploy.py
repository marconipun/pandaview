"""Settings and storage used by the online deployment (D-020), tested without any network."""

import json

import httpx
import pytest

from app.config import Settings
from app.storage import StorageError, SupabaseStorage


class FakeSupabase:
    """Just enough of the Supabase Storage REST API, in memory."""

    def __init__(self, bucket_exists: bool = False):
        self.buckets: dict[str, bool] = {"pandaview-media": False} if bucket_exists else {}
        self.objects: dict[str, bytes] = {}
        self.signs = 0
        self.seen_headers: list[httpx.Headers] = []

    def __call__(self, req: httpx.Request) -> httpx.Response:
        self.seen_headers.append(req.headers)
        path = req.url.path.removeprefix("/storage/v1")
        if path.startswith("/bucket"):
            name = path.removeprefix("/bucket").strip("/")
            if req.method == "GET":
                return httpx.Response(200 if name in self.buckets else 404, json={})
            body = json.loads(req.content)
            self.buckets[body["name"]] = body["public"]
            return httpx.Response(200, json={"name": body["name"]})
        if path.startswith("/object/sign/"):
            self.signs += 1
            key = path.removeprefix("/object/sign/")
            return httpx.Response(200, json={"signedURL": f"/object/sign/{key}?token=t{self.signs}"})
        if req.method == "DELETE":
            for prefix in json.loads(req.content)["prefixes"]:
                self.objects.pop(prefix, None)
            return httpx.Response(200, json=[])
        key = path.removeprefix("/object/pandaview-media/")
        if req.method == "POST":
            self.objects[key] = req.read()
            return httpx.Response(200, json={"Key": key})
        if key in self.objects:
            return httpx.Response(200, content=self.objects[key])
        return httpx.Response(400, json={"error": "not_found"})


def make(fake: FakeSupabase, key: str = "sb_secret_abc") -> SupabaseStorage:
    client = httpx.Client(transport=httpx.MockTransport(fake))
    return SupabaseStorage("https://proj.supabase.co/", key, "pandaview-media", client=client)


def test_creates_the_private_bucket_on_first_start():
    fake = FakeSupabase()
    make(fake)
    assert fake.buckets == {"pandaview-media": False}  # False = not public


def test_keeps_an_existing_bucket():
    fake = FakeSupabase(bucket_exists=True)
    make(fake)
    assert fake.buckets == {"pandaview-media": False}


def test_save_read_delete(tmp_path):
    fake = FakeSupabase()
    s = make(fake)
    s.save("photos/1/a.jpg", b"jpeg", "image/jpeg")
    assert s.read("photos/1/a.jpg") == b"jpeg"
    big = tmp_path / "walkthrough.mp4"
    big.write_bytes(b"x" * 100_000)
    s.save_file("media/2/v.mp4", big, "video/mp4")
    assert fake.objects["media/2/v.mp4"] == b"x" * 100_000
    assert not big.exists()  # the local copy is removed once it is in the bucket
    s.delete("photos/1/a.jpg")
    with pytest.raises(StorageError):
        s.read("photos/1/a.jpg")


def test_signed_links_are_reused_until_near_expiry():
    fake = FakeSupabase()
    s = make(fake)
    url = s.signed_url("photos/1/a.jpg")
    assert url == "https://proj.supabase.co/storage/v1/object/sign/pandaview-media/photos/1/a.jpg?token=t1"
    assert s.signed_url("photos/1/a.jpg") == url
    assert fake.signs == 1
    assert s.signed_url("") == ""


def test_rejects_unsafe_keys():
    s = make(FakeSupabase())
    for bad in ("../secret", "/abs", "a/../b"):
        with pytest.raises(ValueError):
            s.save(bad, b"", "image/jpeg")


def test_key_headers():
    fake = FakeSupabase()
    make(fake, key="sb_secret_abc")
    assert fake.seen_headers[0]["apikey"] == "sb_secret_abc"
    assert "authorization" not in fake.seen_headers[0]
    fake = FakeSupabase()
    make(fake, key="eyJlegacy")
    assert fake.seen_headers[0]["authorization"] == "Bearer eyJlegacy"


def test_needs_url_and_key():
    with pytest.raises(RuntimeError):
        SupabaseStorage("", "", "pandaview-media")


def test_settings_for_the_online_demo():
    s = Settings(_env_file=None, database_url="postgres://u:p@host:5432/db", frontend_origin="https://a.app, https://b.app/")
    assert s.sqlalchemy_url == "postgresql+psycopg://u:p@host:5432/db"
    assert s.allowed_origins == ["https://a.app", "https://b.app"]
    assert Settings(_env_file=None, database_url="sqlite:///x.db").sqlalchemy_url == "sqlite:///x.db"
    assert Settings(_env_file=None, environment="production").demo_accounts_visible is False
    assert Settings(_env_file=None, environment="production", show_demo_accounts=True).demo_accounts_visible is True
    assert Settings(_env_file=None).demo_accounts_visible is True


def test_demo_accounts_route_follows_the_switch(client, monkeypatch):
    from app.config import get_settings

    monkeypatch.setenv("ENVIRONMENT", "production")
    get_settings.cache_clear()
    assert client.get("/auth/demo-accounts").json() == []
    monkeypatch.setenv("SHOW_DEMO_ACCOUNTS", "true")
    get_settings.cache_clear()
    assert len(client.get("/auth/demo-accounts").json()) == 4
