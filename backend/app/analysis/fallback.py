"""Use a real model when it can answer, and the mock when it can't (M10, decision D-024).

Each call goes to the primary provider first. If the free limit is reached, Gemini itself refuses
further requests until the cool-down ends (answers it already gave are still used), and the mock
answers instead; any other failure (timeout, server error, unreadable answer) uses the mock for that
one picture. So an analysis never fails because of the model. Both providers sit behind their own
cache, so a mock answer is never stored as a Gemini one.
"""

import logging

from app.analysis.gemini import GeminiError, GeminiQuotaError
from app.analysis.types import Allocation, FindingDraft, RoomRef

log = logging.getLogger(__name__)


class FallbackProvider:
    def __init__(self, primary, backup):
        self.primary, self.backup = primary, backup
        self.name, self.model, self.prompt_version = primary.name, primary.model, primary.prompt_version
        self.used_primary = 0
        self.used_backup = 0
        self.quota_hit = False

    def _call(self, method: str, *args):
        try:
            result = getattr(self.primary, method)(*args)
            self.used_primary += 1
            return result
        except GeminiQuotaError as e:
            if not self.quota_hit:
                log.warning("Gemini free limit reached; using the mock for about %.0f s", e.retry_after_s)
            self.quota_hit = True
        except GeminiError as e:
            log.warning("Gemini failed for one picture (%s); using the mock for it", e)
        self.used_backup += 1
        return getattr(self.backup, method)(*args)

    def allocate(self, image: bytes, rooms: list[RoomRef]) -> Allocation:
        return self._call("allocate", image, rooms)

    def find_issues(self, image: bytes, room: RoomRef | None) -> list[FindingDraft]:
        return self._call("find_issues", image, room)

    def note(self) -> str:
        """A short line for the job summary: which AI did the work."""
        if not self.used_backup:
            return "Analysed by Gemini" if self.used_primary else ""
        why = "Gemini free limit reached" if self.quota_hit else "Gemini couldn't answer"
        if not self.used_primary:
            return f"{why}: the demo AI was used"
        return f"{why}: the demo AI answered {self.used_backup} of {self.used_primary + self.used_backup} questions"
