"""Smallest default-off lifecycle for the private Courses worker.

The loop is constructed in the composition root but started only from the app
lifespan when the Courses flag is enabled. It performs one synchronous recovery
scan at startup, then bounded single-active passes separated by a short wait.
No queue service, extra process, OCR or model call is introduced; stopping the
app stops the thread, and a later restart replays recovery from staged bytes.
"""
from __future__ import annotations

import logging
import threading

from english_learning_api.application.courses_ingestion_worker_application import (
    ApplicationCoursesIngestionWorker,
)

logger = logging.getLogger(__name__)


class CoursesWorkerLoop:
    """Own one daemon thread; never started unless the flag is enabled."""

    def __init__(
        self,
        worker: ApplicationCoursesIngestionWorker,
        poll_seconds: float,
    ) -> None:
        self._worker = worker
        self._poll_seconds = poll_seconds
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        """Recover expired leases, then begin bounded polling."""
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._worker.recover()
        self._thread = threading.Thread(
            target=self._run, name='courses-worker-loop', daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        """Signal the loop and wait briefly for its current pass to finish."""
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=self._poll_seconds + 2.0)
            self._thread = None

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                self._worker.run_once()
            except Exception:  # keep the loop alive; surface the cause
                logger.exception('courses worker pass failed')
            self._stop.wait(self._poll_seconds)


__all__ = ['CoursesWorkerLoop']
