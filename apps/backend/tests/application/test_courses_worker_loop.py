"""Default-off worker lifecycle: recovery on start, bounded passes, clean stop."""
from __future__ import annotations

import time

from english_learning_api.application.courses_worker_loop import CoursesWorkerLoop


class FakeWorker:
    def __init__(self) -> None:
        self.recover_calls = 0
        self.passes = 0

    def recover(self) -> None:
        self.recover_calls += 1

    def run_once(self) -> None:
        self.passes += 1


def test_start_recovers_then_polls_and_stop_halts() -> None:
    worker = FakeWorker()
    loop = CoursesWorkerLoop(worker=worker, poll_seconds=0.01)  # type: ignore[arg-type]
    loop.start()
    time.sleep(0.1)
    loop.stop()
    assert worker.recover_calls == 1
    assert worker.passes >= 1
    stopped = worker.passes
    time.sleep(0.05)
    assert worker.passes == stopped
    loop.stop()


def test_start_is_idempotent() -> None:
    worker = FakeWorker()
    loop = CoursesWorkerLoop(worker=worker, poll_seconds=0.01)  # type: ignore[arg-type]
    try:
        loop.start()
        loop.start()
        assert worker.recover_calls == 1
    finally:
        loop.stop()
