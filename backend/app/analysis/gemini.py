"""Gemini provider (M10): a real vision model behind the same two methods as the mock.

- One call per picture answers both questions: which room (with confidence) and what issues are
  visible. The issues are kept and reused by `find_issues` when the picture stays in a room of
  that type, so most pictures cost one request, not two.
- Calls go straight to the Gemini REST API with httpx (no SDK), with JSON output forced by a schema.
- Requests are spaced out to stay under the free per-minute limit. A short "slow down" answer is
  waited out once; a used-up quota raises `GeminiQuotaError`, so the caller can fall back to the mock,
  and Gemini isn't asked again until the cool-down ends (answers already received are still used).
"""

import base64
import hashlib
import io
import json
import logging
import re
import threading
import time

import httpx
from PIL import Image
from pydantic import BaseModel, Field, ValidationError

from app.analysis.types import Allocation, FindingDraft, RoomRef
from app.models import RoomKind, Severity

log = logging.getLogger(__name__)
API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
MAX_REFERENCE_ROOMS = 12  # one reference photo per room is sent with each picture
_quota_until = 0.0  # monotonic time when the free limit may have reset; shared by all jobs in this process


def reset_quota() -> None:
    """For tests."""
    global _quota_until
    _quota_until = 0.0


class GeminiError(Exception):
    """Gemini could not answer this picture (network, server error, unreadable answer)."""


class GeminiQuotaError(GeminiError):
    """The free limit is used up; `retry_after_s` says when to try again."""

    def __init__(self, message: str, retry_after_s: float):
        super().__init__(message)
        self.retry_after_s = retry_after_s


# ---------- What the model must answer ----------
_FINDING_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "item": {"type": "STRING", "description": "The fixture or area, e.g. 'Bath sealant' (max 8 words)"},
        "condition": {"type": "STRING", "description": "What is wrong, as seen in the picture (one sentence)"},
        "severity": {"type": "STRING", "enum": [s.value for s in Severity]},
        "recommended_action": {"type": "STRING", "description": "What to do and which trade (one sentence)"},
        "confidence": {"type": "NUMBER", "description": "0 to 1: how sure you are this issue is really visible"},
    },
    "required": ["item", "condition", "severity", "recommended_action", "confidence"],
}
_FINDINGS_SCHEMA = {
    "type": "OBJECT",
    "properties": {"findings": {"type": "ARRAY", "items": _FINDING_SCHEMA, "maxItems": 4}},
    "required": ["findings"],
}
_COMBINED_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "place": {"type": "INTEGER", "description": "The number of the place this picture shows"},
        "confidence": {"type": "NUMBER", "description": "0 to 1: how sure you are about the place"},
        "findings": _FINDINGS_SCHEMA["properties"]["findings"],
    },
    "required": ["place", "confidence", "findings"],
}

_RULES = """You are a careful UK residential property inspector writing an inspection report.
Look closely at every surface: walls, ceilings, floors and carpets, doors, windows, radiators,
sockets, fittings and appliances. Report every condition issue you can see, including minor ones:
marks, scuffs, stains, chips, cracks, wear, damp, mould, leaks, loose, missing or broken fittings,
and tenant-care issues an inspector would note (clothes drying on radiators, items blocking heaters
or exits, clutter, poor cleanliness, possible fire or trip hazards).
Do not invent things you cannot see and do not report normal furniture or decor. Return an empty
list only when the area is genuinely in good order. Severity: low = cosmetic or advice,
medium = needs fixing soon, high = causing damage or a safety risk, urgent = immediate danger
(gas, exposed wiring, major leak). Write short, plain British English."""


class _Combined(BaseModel):
    place: int
    confidence: float = Field(ge=0, le=1)
    findings: list[dict] = Field(default_factory=list)


def _clamp(findings: list[dict]) -> list[FindingDraft]:
    """Trim over-long text and clamp confidence so a chatty answer still fits the contract."""
    out = []
    for f in findings[:4]:
        f = dict(f)
        for k, n in (("item", 120), ("condition", 500), ("recommended_action", 500)):
            if isinstance(f.get(k), str):
                f[k] = f[k].strip()[:n]
        if isinstance(f.get("confidence"), int | float):
            f["confidence"] = min(1.0, max(0.0, float(f["confidence"])))
        out.append(FindingDraft.model_validate(f))
    return out


def _shrink(data: bytes, longest: int = 1024) -> bytes:
    """Large enough to see small damage, small enough to keep each request light."""
    try:
        img = Image.open(io.BytesIO(data))
        if max(img.size) <= longest and img.format == "JPEG":
            return data
        img = img.convert("RGB")
        img.thumbnail((longest, longest), Image.Resampling.LANCZOS)
        out = io.BytesIO()
        img.save(out, format="JPEG", quality=85)
        return out.getvalue()
    except OSError:
        return data


def _image(data: bytes) -> dict:
    return {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(_shrink(data)).decode()}}


def _retry_after(body: str) -> float:
    m = re.search(r'"retryDelay":\s*"(\d+(?:\.\d+)?)s"', body)
    return float(m.group(1)) if m else 60.0


class GeminiProvider:
    name = "gemini"
    prompt_version = "g2"  # g2: inspector's checklist incl. minor and tenant-care issues; larger pictures

    # Shared by every instance in this process, so parallel jobs together respect the per-minute limit.
    _lock = threading.Lock()
    _next_call_at = 0.0

    def __init__(self, api_key: str, model: str, *, min_interval_s: float = 4.0, timeout_s: float = 60.0,
                 client: httpx.Client | None = None, sleep=time.sleep, clock=time.monotonic):
        if not api_key:
            raise GeminiError("No GEMINI_API_KEY set")
        self.model = model
        self._key = api_key
        self._interval = min_interval_s
        self._client = client or httpx.Client(timeout=timeout_s)
        self._sleep = sleep
        self._clock = clock
        # Findings from the combined call, by (picture hash, room kind or None for the whole property).
        self._kept: dict[tuple[str, RoomKind | None], list[FindingDraft]] = {}

    # ---------- HTTP ----------
    def _wait_turn(self) -> None:
        with GeminiProvider._lock:
            now = time.monotonic()
            wait = GeminiProvider._next_call_at - now
            GeminiProvider._next_call_at = max(now, GeminiProvider._next_call_at) + self._interval
        if wait > 0:
            self._sleep(wait)

    def _ask(self, parts: list[dict], schema: dict) -> dict:
        global _quota_until
        if (left := _quota_until - self._clock()) > 0:
            raise GeminiQuotaError("Gemini free limit reached", left)
        body = {
            "systemInstruction": {"parts": [{"text": _RULES}]},
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"responseMimeType": "application/json", "responseSchema": schema, "temperature": 0.2},
        }
        for attempt in range(2):
            self._wait_turn()
            try:
                res = self._client.post(
                    API.format(model=self.model), json=body, headers={"x-goog-api-key": self._key}
                )
            except httpx.HTTPError as e:
                raise GeminiError(f"Could not reach Gemini ({type(e).__name__})") from None
            if res.status_code == 429:
                delay = _retry_after(res.text)
                # A per-minute limit says "wait a few seconds": wait once. A daily one won't clear soon.
                if attempt == 0 and "PerDay" not in res.text and delay <= 60:
                    self._sleep(delay + 1)
                    continue
                _quota_until = self._clock() + max(delay, 60.0)
                raise GeminiQuotaError("Gemini free limit reached", max(delay, 60.0))
            if res.status_code >= 400:
                raise GeminiError(f"Gemini answered {res.status_code}")
            try:
                data = res.json()
                text = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
                return json.loads(text)
            except (ValueError, KeyError, IndexError, TypeError):
                raise GeminiError("Gemini's answer could not be read") from None
        _quota_until = self._clock() + 60.0
        raise GeminiQuotaError("Gemini free limit reached", 60.0)

    # ---------- The two contract methods ----------
    def allocate(self, image: bytes, rooms: list[RoomRef]) -> Allocation:
        rooms = rooms[:MAX_REFERENCE_ROOMS]
        parts: list[dict] = [{"text": "Places in this property, each with a reference photo when there is one:"}]
        for n, r in enumerate(rooms, start=1):
            label = "the property in general (outside, entrance, garden)" if r.id is None else f"{r.name} ({r.kind.value})"
            parts.append({"text": f"Place {n}: {label}"})
            if r.reference_images:
                parts.append(_image(r.reference_images[0]))
        parts += [
            {"text": "New inspection picture:"},
            _image(image),
            {"text": "Which place number does the new picture show? Compare layout, fittings, colours and "
                     "windows with the reference photos. Give a low confidence when unsure. Then list the "
                     "issues visible in the new picture."},
        ]
        try:
            answer = _Combined.model_validate(self._ask(parts, _COMBINED_SCHEMA))
            if not 1 <= answer.place <= len(rooms):
                raise GeminiError(f"Gemini chose a place that doesn't exist ({answer.place})")
            chosen = rooms[answer.place - 1]
            findings = _clamp(answer.findings)
        except ValidationError:
            raise GeminiError("Gemini's answer was not in the expected format") from None
        kind = chosen.kind if chosen.id is not None else None
        self._kept[(hashlib.sha256(image).hexdigest(), kind)] = findings
        return Allocation(room_id=chosen.id, confidence=answer.confidence)

    def find_issues(self, image: bytes, room: RoomRef | None) -> list[FindingDraft]:
        kind = room.kind if room else None
        kept = self._kept.pop((hashlib.sha256(image).hexdigest(), kind), None)
        if kept is not None:
            return kept
        where = f"a {kind.value} ({room.name})" if room else "the property in general"
        parts = [{"text": f"This inspection picture shows {where}. List the issues visible in it."}, _image(image)]
        try:
            return _clamp(self._ask(parts, _FINDINGS_SCHEMA).get("findings", []))
        except (ValidationError, AttributeError):
            raise GeminiError("Gemini's answer was not in the expected format") from None
