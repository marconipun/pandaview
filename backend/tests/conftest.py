"""Test fixtures: a fresh in-memory SQLite database per test, seeded with demo users.

Each API request gets its own session (like in production), so tests can't pass
because of objects cached in a shared session.
"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.db import Base, enable_sqlite_foreign_keys, get_db
from app.main import create_app
from app.models import Role, User
from app.security import hash_password
from app.seed import seed_demo_users


@pytest.fixture(autouse=True)
def media_dir(tmp_path, monkeypatch):
    """Every test stores uploads in its own temporary folder."""
    from app.config import get_settings
    from app.storage import get_storage

    monkeypatch.setenv("MEDIA_DIR", str(tmp_path / "media"))
    monkeypatch.setenv("ANALYSIS_WORKER", "false")  # tests run jobs themselves (run_pending)
    # Never call a real AI from tests, even with a key in backend/.env.
    monkeypatch.setenv("ANALYSIS_PROVIDER", "mock")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    get_settings.cache_clear()
    get_storage.cache_clear()
    yield tmp_path / "media"
    get_settings.cache_clear()
    get_storage.cache_clear()


@pytest.fixture
def session_factory() -> Iterator[sessionmaker[Session]]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    enable_sqlite_foreign_keys(engine)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with factory() as s:
        seed_demo_users(s)
        # A second manager, to prove managers can't see each other's properties.
        s.add(User(email="other.manager@pandaview.demo", name="Olga Other", role=Role.manager,
                   password_hash=hash_password("demo1234")))
        s.commit()
    yield factory
    engine.dispose()


@pytest.fixture
def db(session_factory: sessionmaker[Session]) -> Iterator[Session]:
    with session_factory() as s:
        yield s


@pytest.fixture
def client(session_factory: sessionmaker[Session]) -> Iterator[TestClient]:
    application = create_app()

    def override_get_db() -> Iterator[Session]:
        with session_factory() as s:
            yield s

    application.dependency_overrides[get_db] = override_get_db
    with TestClient(application) as c:
        yield c


def login(client: TestClient, email: str, password: str = "demo1234") -> str:
    res = client.post("/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def manager(client: TestClient) -> dict[str, str]:
    return auth(login(client, "manager@pandaview.demo"))


@pytest.fixture
def other_manager(client: TestClient) -> dict[str, str]:
    return auth(login(client, "other.manager@pandaview.demo"))


@pytest.fixture
def landlord(client: TestClient) -> dict[str, str]:
    return auth(login(client, "landlord@pandaview.demo"))


@pytest.fixture
def trade(client: TestClient) -> dict[str, str]:
    return auth(login(client, "plumber@pandaview.demo"))
