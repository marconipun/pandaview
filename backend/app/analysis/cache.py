"""Wrap any provider so a file already analysed (same provider, model, prompt version and context)
is answered from the database instead of being sent again (decision D-007)."""

import hashlib

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.analysis.types import Allocation, AnalysisProvider, FindingDraft, FindingList, RoomRef
from app.models import AnalysisCache


class CachedProvider:
    def __init__(self, inner: AnalysisProvider, db: Session):
        self.inner = inner
        self.db = db
        self.name, self.model, self.prompt_version = inner.name, inner.model, inner.prompt_version
        self.hits = 0

    def _key(self, task: str, image: bytes, context: str) -> str:
        parts = [task, self.name, self.model, self.prompt_version, hashlib.sha256(image).hexdigest(), context]
        return hashlib.sha256("|".join(parts).encode()).hexdigest()

    def _get(self, key: str) -> str | None:
        hit = self.db.scalar(select(AnalysisCache.result_json).where(AnalysisCache.key == key))
        if hit is not None:
            self.hits += 1
        return hit

    def _put(self, key: str, value: str) -> None:
        try:
            with self.db.begin_nested():
                self.db.add(AnalysisCache(key=key, provider=self.name, result_json=value))
        except IntegrityError:
            pass  # someone stored it first

    def allocate(self, image: bytes, rooms: list[RoomRef]) -> Allocation:
        context = ";".join(f"{r.id}:{r.kind.value}:{r.reference_key}" for r in rooms)
        key = self._key("allocate", image, context)
        if (hit := self._get(key)) is not None:
            return Allocation.model_validate_json(hit)
        result = Allocation.model_validate(self.inner.allocate(image, rooms))
        self._put(key, result.model_dump_json())
        return result

    def find_issues(self, image: bytes, room: RoomRef | None) -> list[FindingDraft]:
        # Findings depend on what the room is, not which property it is in.
        context = room.kind.value if room else "general"
        key = self._key("find_issues", image, context)
        if (hit := self._get(key)) is not None:
            return FindingList.model_validate_json(hit).findings
        raw = self.inner.find_issues(image, room)
        # Re-validate whatever the provider returned (objects or plain dicts from a model's JSON).
        result = FindingList.model_validate({"findings": [f.model_dump() if isinstance(f, FindingDraft) else f for f in raw]})
        self._put(key, result.model_dump_json())
        return result.findings


def provider_name() -> str:
    """The provider new jobs will use: "gemini" only when it is chosen and has a key, else "mock"."""
    from app.config import get_settings

    s = get_settings()
    if s.analysis_provider == "mock":
        return "mock"
    if s.analysis_provider == "gemini":
        return "gemini" if s.gemini_api_key else "mock"
    raise RuntimeError(f"Unknown ANALYSIS_PROVIDER: {s.analysis_provider}")


def build_provider(db: Session):
    """The cached provider for one job. Gemini always comes with the mock as fallback (D-024)."""
    from app.analysis.mock import MockProvider
    from app.config import get_settings

    mock = CachedProvider(MockProvider(), db)
    if provider_name() == "mock":
        return mock
    from app.analysis.fallback import FallbackProvider
    from app.analysis.gemini import GeminiProvider

    s = get_settings()
    gemini = GeminiProvider(s.gemini_api_key, s.gemini_model, min_interval_s=s.gemini_min_interval_s)
    return FallbackProvider(CachedProvider(gemini, db), mock)


