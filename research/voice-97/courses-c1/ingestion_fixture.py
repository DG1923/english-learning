"""Courses #97 — isolated runnable synthetic fixture (voice-97 research scope only).

Proves, with stdlib only and no routes/deps/auth/demo DB/network/real documents:

* immediate job return (state ``queued``) while input is durably staged first;
* deduplication by ``(fake owner, content sha256)``;
* one-active-job claim with bounded attempts and lease fencing;
* worker restart: recover a crashed lease from staged bytes, then delete staging.

The adapter is injected and deterministic: it only recognises explicit
``SYNTH-FIXTURE-*`` byte markers. It is NOT a PDF/PPTX parser and no real-format
verification is claimed. Owners are hard-coded fake IDs used only in this file.
Scratch SQLite + staged bytes live in a TemporaryDirectory removed on exit.

Run (from repository root, using the existing backend environment):
    uv --directory apps/backend run --frozen python \
        ../../research/voice-97/courses-c1/ingestion_fixture.py
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sqlite3
import sys
import tempfile
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

FAKE_OWNERS = frozenset({"own-c1-a", "own-c1-b"})
MAX_DOC_BYTES = 4096
MAX_STAGED_PER_OWNER = 2
MAX_ATTEMPTS = 2
LEASE_SECONDS = 60.0
JOB_ID_RE = re.compile(r"^[0-9a-f]{32}$")
TERMINAL = frozenset({"completed", "failed", "cancelled"})

PDF_DOC = ("pdf", ("Shadow one.", "Shadow two."))
PPTX_DOC = ("pptx", ("Slide one.", "Slide two."))
UNKNOWN_DOC = ("unknown", ("Not a recognised synthetic format.",))


class FixtureError(Exception):
    """Base for deterministic, typed fixture failures."""


class InvalidOwner(FixtureError):
    pass


class InvalidJobId(FixtureError):
    pass


class AdmissionBusy(FixtureError):
    pass


class TooLarge(FixtureError):
    pass


class StagingMissing(FixtureError):
    pass


class StaleLease(FixtureError):
    pass


@dataclass(frozen=True)
class FakeOwner:
    owner_id: str

    def __post_init__(self) -> None:
        if self.owner_id not in FAKE_OWNERS:
            raise InvalidOwner(f"unknown fake owner {self.owner_id!r}")


OWNER_A = FakeOwner("own-c1-a")
OWNER_B = FakeOwner("own-c1-b")


@dataclass(frozen=True)
class SyntheticDoc:
    """Opaque labelled bytes; marker only, never a real PDF/PPTX payload."""

    marker: str
    lines: tuple[str, ...]

    def to_bytes(self) -> bytes:
        head = f"SYNTH-FIXTURE-{self.marker.upper()}\n".encode("utf-8")
        return head + "\n".join(self.lines).encode("utf-8") + b"\n"


def _doc(spec: tuple[str, tuple[str, ...]]) -> SyntheticDoc:
    return SyntheticDoc(*spec)


class DeterministicAdapter:
    """Injected fake extractor. No library, no I/O, no real-format claim."""

    def __init__(self) -> None:
        self.calls = 0

    def extract(self, raw: bytes) -> tuple[str, ...]:
        self.calls += 1
        lines = raw.decode("utf-8").splitlines()
        marker = lines[0] if lines else ""
        if marker not in ("SYNTH-FIXTURE-PDF", "SYNTH-FIXTURE-PPTX"):
            raise FixtureError("invalid_format")
        items = tuple(line for line in lines[1:] if line)
        if not items:
            raise FixtureError("extraction_empty")
        return items


class Clock:
    """Manual clock: lease expiry is deterministic, never sleep-based."""

    def __init__(self, start: float = 1000.0) -> None:
        self.value = start

    def now(self) -> float:
        return self.value

    def advance(self, seconds: float) -> None:
        self.value += seconds


class StagingStore:
    """Owner-scoped durable scratch: <root>/staging/<owner>/<job_id>.bin.

    Bounded by per-file bytes and staged-file count per owner. Bytes are written
    atomically before a job is returned, survive worker-object replacement, and
    are deleted on terminal state. No production retention policy is decided.
    """

    def __init__(self, root: Path) -> None:
        self.root = root
        (self.root / "staging").mkdir(parents=True, exist_ok=True)

    def _dir(self, owner: FakeOwner) -> Path:
        path = self.root / "staging" / owner.owner_id
        path.mkdir(exist_ok=True)
        return path

    def _path(self, owner: FakeOwner, job_id: str) -> Path:
        if not JOB_ID_RE.fullmatch(job_id):
            raise InvalidJobId(f"unsafe job id {job_id!r}")
        return self._dir(owner) / f"{job_id}.bin"

    def list(self, owner: FakeOwner) -> tuple[str, ...]:
        return tuple(sorted(p.stem for p in self._dir(owner).glob("*.bin")))

    def total(self) -> int:
        return sum(len(list(d.glob("*.bin"))) for d in (self.root / "staging").iterdir() if d.is_dir())

    def stage(self, owner: FakeOwner, job_id: str, raw: bytes) -> Path:
        if len(raw) > MAX_DOC_BYTES:
            raise TooLarge(f"too_large:{len(raw)}")
        current = self.list(owner)
        if job_id not in current and len(current) >= MAX_STAGED_PER_OWNER:
            raise AdmissionBusy("admission_busy:staging_full")
        path = self._path(owner, job_id)
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(raw)
        tmp.replace(path)
        return path

    def read(self, owner: FakeOwner, job_id: str) -> bytes:
        path = self._path(owner, job_id)
        if not path.exists():
            raise StagingMissing("staging_missing")
        return path.read_bytes()

    def delete(self, owner: FakeOwner, job_id: str) -> None:
        self._path(owner, job_id).unlink(missing_ok=True)


JOB_COLUMNS = (
    "job_id", "owner_id", "content_sha256", "client_request_id", "state",
    "attempts", "lease_token", "lease_expires_at", "failure_reason",
    "item_count", "created_at", "updated_at",
)
SCHEMA = """
CREATE TABLE IF NOT EXISTS ingest_jobs (
    job_id TEXT PRIMARY KEY,
    owner_id TEXT NOT NULL,
    content_sha256 TEXT NOT NULL,
    client_request_id TEXT NOT NULL,
    state TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    lease_token TEXT,
    lease_expires_at REAL,
    failure_reason TEXT,
    item_count INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    UNIQUE (owner_id, content_sha256)
);
CREATE TABLE IF NOT EXISTS ingest_items (
    job_id TEXT NOT NULL,
    position INTEGER NOT NULL,
    text TEXT NOT NULL,
    PRIMARY KEY (job_id, position),
    FOREIGN KEY (job_id) REFERENCES ingest_jobs(job_id) ON DELETE CASCADE
);
"""


@dataclass(frozen=True)
class Claim:
    job_id: str
    token: str
    attempts: int


class JobStore:
    """Single SQLite file; UNIQUE natural key, leases, and atomic finish."""

    def __init__(self, path: Path, clock: Clock) -> None:
        self.conn = sqlite3.connect(str(path), isolation_level=None)
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.executescript(SCHEMA)
        self.clock = clock
        self.exhausted_marks = 0

    def _row(self, job_id: str) -> dict:
        cur = self.conn.execute(
            "SELECT " + ", ".join(JOB_COLUMNS) + " FROM ingest_jobs WHERE job_id=?",
            (job_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise KeyError(job_id)
        return dict(zip(JOB_COLUMNS, row))

    def lookup(self, owner_id: str, sha256: str) -> str | None:
        row = self.conn.execute(
            "SELECT job_id FROM ingest_jobs WHERE owner_id=? AND content_sha256=?",
            (owner_id, sha256),
        ).fetchone()
        return row[0] if row else None

    def count(self) -> int:
        return int(self.conn.execute("SELECT count(*) FROM ingest_jobs").fetchone()[0])

    def insert(self, job_id: str, owner_id: str, sha256: str, request_id: str) -> None:
        now = self.clock.now()
        self.conn.execute(
            "INSERT INTO ingest_jobs (job_id, owner_id, content_sha256, "
            "client_request_id, state, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, 'queued', ?, ?)",
            (job_id, owner_id, sha256, request_id, now, now),
        )

    def job(self, job_id: str, owner_id: str | None = None) -> dict:
        row = self._row(job_id)
        if owner_id is not None and row["owner_id"] != owner_id:
            raise InvalidOwner("job belongs to another fake owner")
        return row

    def items(self, job_id: str, owner_id: str | None = None) -> tuple[str, ...]:
        self.job(job_id, owner_id)
        rows = self.conn.execute(
            "SELECT text FROM ingest_items WHERE job_id=? ORDER BY position", (job_id,)
        ).fetchall()
        return tuple(row[0] for row in rows)

    def retry(self, job_id: str, owner_id: str) -> None:
        now = self.clock.now()
        self.conn.execute(
            "UPDATE ingest_jobs SET state='queued', lease_token=NULL, "
            "lease_expires_at=NULL, failure_reason=NULL, updated_at=? "
            "WHERE job_id=? AND owner_id=? AND state IN ('failed','cancelled') "
            "AND attempts < ?",
            (now, job_id, owner_id, MAX_ATTEMPTS),
        )

    def force_requeue_for_fixture(self, job_id: str, owner_id: str) -> None:
        """Fault-injection hook only: ignore the attempt cap to prove the
        claim-time exhaustion fence. Never called by production code."""
        self.conn.execute(
            "UPDATE ingest_jobs SET state='queued', lease_token=NULL, "
            "lease_expires_at=NULL, failure_reason=NULL, updated_at=? "
            "WHERE job_id=? AND owner_id=? AND state='failed'",
            (self.clock.now(), job_id, owner_id),
        )

    def claim(self, worker_id: str) -> Claim | None:
        now = self.clock.now()
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            row = self.conn.execute(
                "SELECT job_id, attempts FROM ingest_jobs WHERE state='queued' "
                "AND (lease_token IS NULL OR lease_expires_at <= ?) "
                "ORDER BY created_at, rowid LIMIT 1",
                (now,),
            ).fetchone()
            if row is None:
                self.conn.execute("COMMIT")
                return None
            job_id, attempts = row[0], row[1]
            if attempts >= MAX_ATTEMPTS:
                self.conn.execute(
                    "UPDATE ingest_jobs SET state='failed', "
                    "failure_reason='attempts_exhausted', lease_token=NULL, "
                    "lease_expires_at=NULL, updated_at=? WHERE job_id=?",
                    (now, job_id),
                )
                self.conn.execute("COMMIT")
                self.exhausted_marks += 1
                return None
            token = f"{worker_id}:{attempts + 1}"
            self.conn.execute(
                "UPDATE ingest_jobs SET state='processing', attempts=?, "
                "lease_token=?, lease_expires_at=?, updated_at=? WHERE job_id=?",
                (attempts + 1, token, now + LEASE_SECONDS, now, job_id),
            )
            self.conn.execute("COMMIT")
            return Claim(job_id, token, attempts + 1)
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def _verify_lease(self, claim: Claim) -> None:
        row = self._row(claim.job_id)
        if row["lease_token"] != claim.token or row["state"] != "processing":
            raise StaleLease("stale_lease")

    def finish(self, claim: Claim, items: tuple[str, ...]) -> None:
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            self._verify_lease(claim)
            self.conn.execute("DELETE FROM ingest_items WHERE job_id=?", (claim.job_id,))
            for position, text in enumerate(items):
                self.conn.execute(
                    "INSERT INTO ingest_items (job_id, position, text) VALUES (?, ?, ?)",
                    (claim.job_id, position, text),
                )
            self.conn.execute(
                "UPDATE ingest_jobs SET state='completed', item_count=?, "
                "failure_reason=NULL, lease_token=NULL, lease_expires_at=NULL, "
                "updated_at=? WHERE job_id=?",
                (len(items), self.clock.now(), claim.job_id),
            )
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def fail(self, claim: Claim, reason: str) -> None:
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            self._verify_lease(claim)
            self.conn.execute(
                "UPDATE ingest_jobs SET state='failed', failure_reason=?, "
                "lease_token=NULL, lease_expires_at=NULL, updated_at=? WHERE job_id=?",
                (reason, self.clock.now(), claim.job_id),
            )
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise

    def recover(self, staging: StagingStore) -> dict:
        now = self.clock.now()
        result: dict = {"requeued": [], "failed_staging": []}
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            rows = self.conn.execute(
                "SELECT job_id, owner_id, content_sha256 FROM ingest_jobs "
                "WHERE state='processing' AND "
                "(lease_token IS NULL OR lease_expires_at <= ?)",
                (now,),
            ).fetchall()
            for job_id, owner_id, expected_sha in rows:
                try:
                    raw = staging.read(FakeOwner(owner_id), job_id)
                    if hashlib.sha256(raw).hexdigest() != expected_sha:
                        raise StagingMissing("staging_missing:sha_mismatch")
                except StagingMissing:
                    self.conn.execute(
                        "UPDATE ingest_jobs SET state='failed', "
                        "failure_reason='staging_missing', lease_token=NULL, "
                        "lease_expires_at=NULL, updated_at=? WHERE job_id=?",
                        (now, job_id),
                    )
                    result["failed_staging"].append(job_id)
                    continue
                self.conn.execute(
                    "UPDATE ingest_jobs SET state='queued', lease_token=NULL, "
                    "lease_expires_at=NULL, updated_at=? WHERE job_id=?",
                    (now, job_id),
                )
                result["requeued"].append(job_id)
            self.conn.execute("COMMIT")
        except Exception:
            self.conn.execute("ROLLBACK")
            raise
        return result


class IngestionWorker:
    """Private fixture worker: one active job, staged bytes, bounded retry."""

    def __init__(
        self,
        staging: StagingStore,
        jobs: JobStore,
        adapter: DeterministicAdapter,
        worker_id: str,
        id_factory=None,
    ) -> None:
        self.staging = staging
        self.jobs = jobs
        self.adapter = adapter
        self.worker_id = worker_id
        self._ids = id_factory or (lambda: uuid.uuid4().hex)
        self.active: Claim | None = None

    def enqueue(self, owner: FakeOwner, doc: SyntheticDoc, request_id: str) -> tuple[str, bool]:
        raw = doc.to_bytes()
        if len(raw) > MAX_DOC_BYTES:
            raise TooLarge(f"too_large:{len(raw)}")
        sha = hashlib.sha256(raw).hexdigest()
        existing = self.jobs.lookup(owner.owner_id, sha)
        if existing is not None:
            return existing, False
        job_id = self._ids()
        # Durable owner-scoped staging happens BEFORE the job is returned.
        self.staging.stage(owner, job_id, raw)
        self.jobs.insert(job_id, owner.owner_id, sha, request_id)
        return job_id, True

    def claim_only(self) -> Claim | None:
        if self.active is not None:  # bounded: one active job per worker
            return None
        claim = self.jobs.claim(self.worker_id)
        if claim is not None:
            self.active = claim
        return claim

    def abandon(self) -> None:
        """Simulate process death: drop the in-memory claim, keep DB lease."""
        self.active = None

    def run_once(self) -> dict | None:
        claim = self.claim_only()
        if claim is None:
            self.cleanup_terminal_staging()
            return None
        owner: FakeOwner | None = None
        outcome = "completed"
        try:
            owner = FakeOwner(self.jobs.job(claim.job_id)["owner_id"])
            raw = self.staging.read(owner, claim.job_id)
            if hashlib.sha256(raw).hexdigest() != self.jobs.job(claim.job_id)["content_sha256"]:
                raise StagingMissing("staging_missing:sha_mismatch")
            items = self.adapter.extract(raw)
            self.jobs.finish(claim, items)
        except FixtureError as exc:
            outcome = str(exc)
            self.jobs.fail(claim, outcome)
        finally:
            self.active = None
            # Staging is deleted only for TERMINAL jobs; a retryable failure
            # keeps the staged bytes so retry needs no re-upload.
            self.cleanup_terminal_staging()
        return {
            "job_id": claim.job_id,
            "outcome": outcome,
            "attempts": claim.attempts,
        }

    def cleanup_terminal_staging(self) -> int:
        """Delete staged bytes once a job cannot be retried (bounded scratch)."""
        removed = 0
        rows = self.jobs.conn.execute(
            "SELECT job_id, owner_id, state, attempts, failure_reason FROM ingest_jobs"
        ).fetchall()
        for job_id, owner_id, state, attempts, reason in rows:
            terminal = state in ("completed", "cancelled") or (
                state == "failed"
                and (attempts >= MAX_ATTEMPTS or reason in ("attempts_exhausted", "staging_missing"))
            )
            if terminal and job_id in self.staging.list(FakeOwner(owner_id)):
                self.staging.delete(FakeOwner(owner_id), job_id)
                removed += 1
        return removed

    def recover(self, advance_seconds: float) -> dict:
        self.jobs.clock.advance(advance_seconds)
        return self.jobs.recover(self.staging)


@dataclass
class Ctx:
    scratch: Path
    staging: StagingStore
    jobs: JobStore
    adapter: DeterministicAdapter
    clock: Clock
    counter: int = 0

    def worker(self, worker_id: str) -> IngestionWorker:
        self.counter += 1

        def ids() -> str:
            self.counter += 1
            return f"{self.counter:032x}"

        return IngestionWorker(self.staging, self.jobs, self.adapter, worker_id, ids)


def new_ctx(tmp: str) -> Ctx:
    root = Path(tmp)
    clock = Clock()
    return Ctx(
        scratch=root,
        staging=StagingStore(root),
        jobs=JobStore(root / "fixture.sqlite", clock),
        adapter=DeterministicAdapter(),
        clock=clock,
    )


@contextmanager
def scratch_ctx(prefix: str):
    """Temp scratch with the SQLite connection closed before Windows cleanup."""
    with tempfile.TemporaryDirectory(prefix=prefix) as tmp:
        ctx = new_ctx(tmp)
        try:
            yield ctx
        finally:
            ctx.jobs.conn.close()


# --- scenarios: every one returns a deterministic evidence dict --------------


def scenario_immediate_return() -> dict:
    with scratch_ctx("c1-97-immediate-") as ctx:
        worker = ctx.worker("w1")
        job_id, created = worker.enqueue(OWNER_A, _doc(PDF_DOC), "req-immediate")
        job = worker.jobs.job(job_id)
        staged = ctx.staging.list(OWNER_A)
        assert created is True
        assert job["state"] == "queued"
        assert ctx.adapter.calls == 0
        assert staged == (job_id,)
        assert hashlib.sha256(ctx.staging.read(OWNER_A, job_id)).hexdigest() == job["content_sha256"]
    return {
        "scenario": "immediate_return", "pass": True, "state": "queued",
        "adapter_calls": 0, "staged_files": 1,
    }


def scenario_deduplication() -> dict:
    with scratch_ctx("c1-97-dedup-") as ctx:
        worker = ctx.worker("w1")
        first, created_a = worker.enqueue(OWNER_A, _doc(PDF_DOC), "req-1")
        replay, created_b = worker.enqueue(OWNER_A, _doc(PDF_DOC), "req-2")
        other, created_c = worker.enqueue(OWNER_B, _doc(PDF_DOC), "req-3")
        assert (created_a, created_b, created_c) == (True, False, True)
        assert first == replay and other != first
        assert worker.jobs.count() == 2
        assert worker.run_once() is not None
        assert worker.run_once() is not None
        assert worker.jobs.items(first, OWNER_A.owner_id) == worker.jobs.items(other, OWNER_B.owner_id)
    return {
        "scenario": "deduplication", "pass": True, "same_job_replayed": True,
        "job_rows": 2, "duplicate_items": 0,
    }


def scenario_owner_isolation() -> dict:
    with scratch_ctx("c1-97-owners-") as ctx:
        worker = ctx.worker("w1")
        job_id, _ = worker.enqueue(OWNER_A, _doc(PPTX_DOC), "req-owner")
        try:
            worker.jobs.items(job_id, OWNER_B.owner_id)
            raise AssertionError("cross-owner item read was allowed")
        except InvalidOwner:
            pass
        try:
            ctx.staging.read(OWNER_B, job_id)
            raise AssertionError("cross-owner staged read was allowed")
        except StagingMissing:
            pass
        assert ctx.staging.list(OWNER_B) == ()
        assert worker.jobs.job(job_id)["owner_id"] == OWNER_A.owner_id
    return {
        "scenario": "owner_isolation", "pass": True,
        "cross_owner_item": "InvalidOwner", "cross_owner_staging": "StagingMissing",
    }


def scenario_bounded_claim() -> dict:
    with scratch_ctx("c1-97-claim-") as ctx:
        w1 = ctx.worker("w1")
        first, _ = w1.enqueue(OWNER_A, _doc(PDF_DOC), "req-a")
        second, _ = w1.enqueue(OWNER_A, _doc(PPTX_DOC), "req-b")
        claim = w1.claim_only()
        assert claim is not None and claim.job_id == first
        assert w1.claim_only() is None  # one active job, second claim refused
        assert w1.jobs.job(first)["state"] == "processing"
        assert w1.jobs.job(second)["state"] == "queued"
        w1.abandon()
        w2 = ctx.worker("w2")
        recovered = w2.recover(LEASE_SECONDS + 1.0)
        assert recovered["requeued"] == [first]
        assert w2.run_once() is not None
        assert w2.run_once() is not None
        assert w2.jobs.job(first)["state"] == "completed"
        assert w2.jobs.job(second)["state"] == "completed"
        assert ctx.staging.total() == 0
    return {
        "scenario": "bounded_claim", "pass": True, "second_claim": "refused",
        "requeued": 1, "completed": 2, "staged_after": 0,
    }


def scenario_bounded_retry() -> dict:
    with scratch_ctx("c1-97-retry-") as ctx:
        worker = ctx.worker("w1")
        job_id, _ = worker.enqueue(OWNER_A, _doc(UNKNOWN_DOC), "req-bad")
        first = worker.run_once()
        assert first is not None and first["outcome"] == "invalid_format"
        assert ctx.staging.list(OWNER_A) == (job_id,)  # retained for bounded retry
        worker.jobs.retry(job_id, OWNER_A.owner_id)
        second = worker.run_once()
        assert second is not None and second["outcome"] == "invalid_format"
        assert ctx.staging.total() == 0  # terminal after the capped failure
        worker.jobs.retry(job_id, OWNER_A.owner_id)
        assert worker.jobs.job(job_id)["state"] == "failed"  # cap blocks retry
        worker.jobs.force_requeue_for_fixture(job_id, OWNER_A.owner_id)
        assert worker.run_once() is None  # attempts exhausted at claim time
        job = worker.jobs.job(job_id)
        assert job["state"] == "failed" and job["failure_reason"] == "attempts_exhausted"
        assert job["attempts"] == MAX_ATTEMPTS
        assert ctx.adapter.calls == MAX_ATTEMPTS
        assert ctx.staging.total() == 0
    return {
        "scenario": "bounded_retry", "pass": True, "attempts": MAX_ATTEMPTS,
        "final_reason": "attempts_exhausted", "adapter_calls": MAX_ATTEMPTS,
    }


def scenario_worker_restart() -> dict:
    with scratch_ctx("c1-97-restart-") as ctx:
        w1 = ctx.worker("w1")
        job_id, created = w1.enqueue(OWNER_B, _doc(PDF_DOC), "req-restart")
        sha = w1.jobs.job(job_id)["content_sha256"]
        claim = w1.claim_only()
        assert created and claim is not None
        w1.abandon()  # crash: lease held, staged bytes stay on scratch disk
        assert w1.jobs.job(job_id)["state"] == "processing"
        assert w1.jobs.job(job_id)["lease_token"] is not None
        assert ctx.staging.list(OWNER_B) == (job_id,)

        w2 = ctx.worker("w2")  # same scratch root + same SQLite file
        recovered = w2.recover(LEASE_SECONDS + 1.0)
        assert recovered == {"requeued": [job_id], "failed_staging": []}
        result = w2.run_once()
        assert result is not None and result["outcome"] == "completed"
        assert w2.jobs.job(job_id)["content_sha256"] == sha  # no re-upload/swap
        assert w2.jobs.items(job_id, OWNER_B.owner_id) == ("Shadow one.", "Shadow two.")
        assert ctx.staging.total() == 0
        assert ctx.adapter.calls == 1  # extraction happened once, after restart
    return {
        "scenario": "worker_restart", "pass": True, "requeued": 1,
        "completed": 1, "adapter_calls": 1, "staged_after": 0,
    }


def scenario_staging_missing() -> dict:
    with scratch_ctx("c1-97-missing-") as ctx:
        w1 = ctx.worker("w1")
        job_id, _ = w1.enqueue(OWNER_A, _doc(PDF_DOC), "req-missing")
        assert w1.claim_only() is not None
        w1.abandon()
        ctx.staging.delete(OWNER_A, job_id)  # simulate lost scratch file
        w2 = ctx.worker("w2")
        recovered = w2.recover(LEASE_SECONDS + 1.0)
        assert recovered == {"requeued": [], "failed_staging": [job_id]}
        assert w2.run_once() is None
        job = w2.jobs.job(job_id)
        assert job["state"] == "failed" and job["failure_reason"] == "staging_missing"
        assert ctx.adapter.calls == 0
    return {
        "scenario": "staging_missing", "pass": True, "final_reason": "staging_missing",
        "adapter_calls": 0, "silent_success": False,
    }


def scenario_staging_bounds() -> dict:
    with scratch_ctx("c1-97-bounds-") as ctx:
        worker = ctx.worker("w1")
        worker.enqueue(OWNER_A, _doc(PDF_DOC), "req-1")
        worker.enqueue(OWNER_A, _doc(PPTX_DOC), "req-2")
        try:
            worker.enqueue(OWNER_A, SyntheticDoc("pdf", ("third",)), "req-3")
            raise AssertionError("third staged file was admitted")
        except AdmissionBusy:
            pass
        try:
            worker.enqueue(OWNER_A, SyntheticDoc("pdf", ("x" * (MAX_DOC_BYTES + 1),)), "req-big")
            raise AssertionError("oversize document was admitted")
        except TooLarge:
            pass
        assert worker.jobs.count() == MAX_STAGED_PER_OWNER
        assert ctx.staging.total() == MAX_STAGED_PER_OWNER
    return {
        "scenario": "staging_bounds", "pass": True, "max_per_owner": MAX_STAGED_PER_OWNER,
        "rejected": "admission_busy,too_large", "job_rows": MAX_STAGED_PER_OWNER,
    }


SCENARIOS = (
    scenario_immediate_return,
    scenario_deduplication,
    scenario_owner_isolation,
    scenario_bounded_claim,
    scenario_bounded_retry,
    scenario_worker_restart,
    scenario_staging_missing,
    scenario_staging_bounds,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit evidence as one JSON object")
    args = parser.parse_args(argv)
    results = [scenario() for scenario in SCENARIOS]
    if args.json:
        import json

        print(json.dumps({"all_pass": all(r["pass"] for r in results), "scenarios": results}, sort_keys=True))
    else:
        for result in results:
            detail = " ".join(f"{k}={v}" for k, v in result.items() if k not in ("scenario", "pass"))
            print(f"{result['scenario']} {'PASS' if result['pass'] else 'FAIL'} {detail}")
        print(f"ALL {'PASS' if all(r['pass'] for r in results) else 'FAIL'} scenarios={len(results)}")
    return 0 if all(result["pass"] for result in results) else 1


if __name__ == "__main__":
    sys.exit(main())
