"""The Gemini provider and its fallback to the mock (M10, D-024), with a fake Gemini: no internet, no key."""

import json

import httpx
import pytest

from app.analysis import gemini as gemini_module
from app.analysis.cache import CachedProvider, build_provider, provider_name
from app.analysis.fallback import FallbackProvider
from app.analysis.gemini import GeminiError, GeminiProvider, GeminiQuotaError
from app.analysis.mock import MockProvider
from app.analysis.types import RoomRef
from app.analysis.worker import run_pending
from app.config import get_settings
from app.models import AnalysisJob, RoomKind
from tests.test_analysis import analyse, detail, picture
from tests.test_media import setup_inspection, upload

ROOMS = [
    RoomRef(id=None, name="Whole property", kind=RoomKind.exterior, reference_images=[picture("green")]),
    RoomRef(id=11, name="Kitchen", kind=RoomKind.kitchen, reference_images=[picture("white")]),
    RoomRef(id=12, name="Bathroom", kind=RoomKind.bathroom),
]
LEAK = {"item": "Under-sink pipe", "condition": "Water dripping from the trap", "severity": "high",
        "recommended_action": "Plumber to replace the trap seal", "confidence": 0.8}


def answer(payload: dict) -> httpx.Response:
    return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": json.dumps(payload)}]}}]})


def fake(*responses):
    """A Gemini that gives these answers in turn, and remembers what it was sent."""
    sent: list[dict] = []
    queue = list(responses)

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append({"url": str(request.url), "key": request.headers.get("x-goog-api-key"),
                     "body": json.loads(request.content)})
        r = queue.pop(0)
        return r(request) if callable(r) else r

    provider = GeminiProvider("test-key", "gemini-test", min_interval_s=0,
                              client=httpx.Client(transport=httpx.MockTransport(handler)), sleep=lambda s: None)
    return provider, sent


@pytest.fixture(autouse=True)
def fresh_quota():
    gemini_module.reset_quota()
    yield
    gemini_module.reset_quota()


def test_one_call_gives_room_and_findings():
    gemini, sent = fake(answer({"place": 2, "confidence": 0.9, "findings": [LEAK]}))
    image = picture("white")
    alloc = gemini.allocate(image, ROOMS)
    assert (alloc.room_id, alloc.confidence) == (11, 0.9)
    # The findings came with the room: no second request for the same picture in a kitchen.
    found = gemini.find_issues(image, ROOMS[1])
    assert [f.item for f in found] == ["Under-sink pipe"] and found[0].severity.value == "high"
    assert len(sent) == 1
    assert sent[0]["key"] == "test-key" and "gemini-test:generateContent" in sent[0]["url"]
    images = [p for p in sent[0]["body"]["contents"][0]["parts"] if "inline_data" in p]
    assert len(images) == 3  # two reference photos (the bathroom has none) + the picture
    assert sent[0]["body"]["generationConfig"]["responseMimeType"] == "application/json"


def test_moved_picture_is_asked_again_for_its_new_room():
    gemini, sent = fake(answer({"place": 2, "confidence": 0.4, "findings": []}), answer({"findings": [LEAK]}))
    image = picture("white")
    gemini.allocate(image, ROOMS)
    assert [f.item for f in gemini.find_issues(image, ROOMS[2])] == ["Under-sink pipe"]
    assert len(sent) == 2 and "bathroom" in json.dumps(sent[1]["body"])


def test_long_answers_are_trimmed_and_bad_ones_rejected():
    wordy = dict(LEAK, item="x" * 300, confidence=3)
    gemini, _ = fake(answer({"findings": [wordy]}), answer({"place": 9, "confidence": 0.5, "findings": []}),
                     answer({"findings": [dict(LEAK, severity="catastrophic")]}),
                     httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "not json"}]}}]}),
                     httpx.Response(500, text="oops"))
    f = gemini.find_issues(picture("red"), ROOMS[1])[0]
    assert len(f.item) == 120 and f.confidence == 1.0
    for _ in range(4):
        with pytest.raises(GeminiError):
            gemini.allocate(picture("red"), ROOMS) if _ == 0 else gemini.find_issues(picture("red"), None)


def test_per_minute_limit_is_waited_out_once_but_daily_limit_raises():
    slow = httpx.Response(429, text='{"error": {"details": [{"retryDelay": "7s"}]}}')
    daily = httpx.Response(429, text='{"error": {"details": [{"quotaId": "GenerateRequestsPerDayPerProject"}, {"retryDelay": "20s"}]}}')
    waits: list[float] = []
    gemini, sent = fake(slow, answer({"findings": []}), daily)
    gemini._sleep = waits.append
    assert gemini.find_issues(picture("red"), None) == []
    assert waits == [8] and len(sent) == 2
    with pytest.raises(GeminiQuotaError) as e:
        gemini.find_issues(picture("blue"), None)
    assert e.value.retry_after_s >= 60 and len(sent) == 3  # not retried


def test_fallback_uses_mock_until_the_limit_resets():
    now = [0.0]
    gemini, sent = fake(answer({"findings": [LEAK]}),
                        httpx.Response(429, text='{"quotaId": "PerDay", "retryDelay": "100s"}'),
                        answer({"findings": []}))
    gemini._clock = lambda: now[0]
    p = FallbackProvider(gemini, MockProvider())
    assert p.find_issues(picture("red"), ROOMS[1])[0].item == "Under-sink pipe"
    mock_answer = p.find_issues(picture("blue"), ROOMS[1])  # limit reached: the mock answers
    assert mock_answer == MockProvider().find_issues(picture("blue"), ROOMS[1])
    p.find_issues(picture("teal"), ROOMS[1])  # still cooling down: Gemini not even asked
    assert len(sent) == 2
    now[0] = 101
    p.find_issues(picture("navy"), ROOMS[1])  # cool-down over: Gemini again
    assert len(sent) == 3
    assert (p.used_primary, p.used_backup) == (2, 2)
    assert p.note() == "Gemini free limit reached: the demo AI answered 2 of 4 questions"


def test_one_bad_answer_only_affects_that_picture():
    gemini, sent = fake(httpx.Response(503), answer({"findings": []}))
    p = FallbackProvider(gemini, MockProvider())
    p.find_issues(picture("red"), None)
    p.find_issues(picture("blue"), None)
    assert (p.used_primary, p.used_backup, p.quota_hit) == (1, 1, False)
    assert p.note().startswith("Gemini couldn't answer")


def test_no_key_means_mock(monkeypatch, db):
    monkeypatch.setenv("ANALYSIS_PROVIDER", "gemini")
    get_settings.cache_clear()
    assert provider_name() == "mock"
    assert isinstance(build_provider(db), CachedProvider)
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    get_settings.cache_clear()
    assert provider_name() == "gemini" and isinstance(build_provider(db), FallbackProvider)


def test_whole_analysis_with_gemini_then_limit(client, manager, monkeypatch, session_factory):
    """End to end: Gemini answers the first picture, then hits the limit; the job still finishes."""
    monkeypatch.setenv("ANALYSIS_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    get_settings.cache_clear()
    calls = {"n": 0}

    seen_sizes: list[int] = []

    def handler(request):
        import base64
        import io

        from PIL import Image

        calls["n"] += 1
        for part in json.loads(request.content)["contents"][0]["parts"][-2:]:
            if "inline_data" in part:
                seen_sizes.append(max(Image.open(io.BytesIO(base64.b64decode(part["inline_data"]["data"]))).size))
        if calls["n"] == 1:
            body = json.loads(request.content)
            n_places = sum(1 for p in body["contents"][0]["parts"] if p.get("text", "").startswith("Place "))
            return answer({"place": n_places, "confidence": 0.95, "findings": [LEAK]})
        return httpx.Response(429, text='{"quotaId": "PerDay", "retryDelay": "3600s"}')

    real_init = GeminiProvider.__init__

    def init(self, key, model, **kw):
        real_init(self, key, model, min_interval_s=0, sleep=lambda s: None,
                  client=httpx.Client(transport=httpx.MockTransport(handler)))

    monkeypatch.setattr(GeminiProvider, "__init__", init)
    _, insp = setup_inspection(client, manager)
    iid = insp["id"]
    for color in ("red", "blue", "yellow"):
        upload(client, manager, iid, f"{color}.jpg", picture(color), "image/jpeg")
    job = analyse(client, manager, iid)
    assert job["provider"] == "gemini"
    with session_factory() as s:
        assert run_pending(s) == 1
    insp = detail(client, manager, iid)
    assert insp["analysis"]["status"] == "ready", insp["analysis"]
    assert "Gemini free limit reached: the demo AI answered" in insp["analysis"]["summary"]
    assert any(f["item"] == "Under-sink pipe" for f in insp["findings"])
    assert seen_sizes and max(seen_sizes) > 480  # Gemini was sent the full picture, not the 480 px thumbnail
    with session_factory() as s:
        assert s.get(AnalysisJob, job["id"]).provider == "gemini+mock"


def test_gemini_gets_the_full_picture_shrunk_to_1024():
    import base64
    import io

    from PIL import Image

    gemini, sent = fake(answer({"findings": []}))
    gemini.find_issues(picture("red", size=(3000, 2000)), None)
    data = next(p for p in sent[0]["body"]["contents"][0]["parts"] if "inline_data" in p)["inline_data"]["data"]
    assert Image.open(io.BytesIO(base64.b64decode(data))).size == (1024, 683)
