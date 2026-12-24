"""Runs queued analysis jobs in a background thread of the API process.

Small and dependency-free for the MVP; the jobs table makes it easy to move to a separate worker
process later. Jobs left "processing" by a restart are queued again on start-up.
"""

import logging
import threading

from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker

from app.analysis.pipeline import run_job
from app.models import AnalysisJob, JobStatus

log = logging.getLogger(__name__)


def claim_next_job(db: Session) -> int | None:
    """Atomically move the oldest queued job to processing; None when there is nothing to do."""
    job_id = db.scalar(select(AnalysisJob.id).where(AnalysisJob.status == JobStatus.queued).order_by(AnalysisJob.id))
    if job_id is None:
        return None
    claimed = db.execute(
        update(AnalysisJob)
        .where(AnalysisJob.id == job_id, AnalysisJob.status == JobStatus.queued)
        .values(status=JobStatus.processing, step="Starting", progress=0)
    ).rowcount
    db.commit()
    return job_id if claimed else None


def run_pending(db: Session, provider=None) -> int:
    """Run every queued job now (used by tests and the seed script). `provider` overrides the configured one."""
    done = 0
    while (job_id := claim_next_job(db)) is not None:
        run_job(db, job_id, provider)
        done += 1
    return done


class Worker:
    def __init__(self, session_factory: sessionmaker[Session], poll_s: float = 1.0):
        self.session_factory = session_factory
        self.poll_s = poll_s
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        with self.session_factory() as db:
            db.execute(
                update(AnalysisJob)
                .where(AnalysisJob.status == JobStatus.processing)
                .values(status=JobStatus.queued, step=None, progress=0)
            )
            db.commit()
        self._thread = threading.Thread(target=self._loop, name="analysis-worker", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=5)

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                with self.session_factory() as db:
                    job_id = claim_next_job(db)
                    if job_id is not None:
                        run_job(db, job_id)
                        continue
            except Exception:
                log.exception("Analysis worker error")
            self._stop.wait(self.poll_s)
