"""#100 C1 — fresh synthetic integration checks for private course ingestion.

Two local-OIDC fake accounts, an isolated SQLite file and a temp staging root.
No real document, vendor, provider, shared PostgreSQL or demo DB is used; the
bytes are labelled synthetic fixtures and extraction is not wired in this slice.
"""
from __future__ import annotations

import hashlib
import sqlite3
import threading
from dataclasses import replace
from pathlib import Path
from urllib.parse import urlparse

import pytest
from fastapi.testclient import TestClient

from english_learning_api.api.app import create_app
from english_learning_api.domain.courses import CourseOwner
from english_learning_api.infra.db import reset_db_engine_for_tests

from tests.fixtures.local_issuer import (
    IssuerConfig,
    create_issuer_app,
    free_port,
    start_issuer,
    stop_issuer,
)

PATH = '/api/v1/courses/ingestions'
ORIGIN = 'http://127.0.0.1:8000'
MAX_DOC_BYTES = 4096
PDF_BYTES = b'SYNTH-FIXTURE-PDF\nShadow one.\nShadow two.\n'
PDF_OTHER = b'SYNTH-FIXTURE-PDF\nAnother lesson.\n'
PPTX_BYTES = b'SYNTH-FIXTURE-PPTX\nSlide one.\n'


@pytest.fixture
def harness(tmp_path, monkeypatch):
    """Isolated app + synthetic issuer + file DB + temp staging root."""
    port = free_port()
    issuer_url = f'http://127.0.0.1:{port}'
    issuer = create_issuer_app(
        replace(
            IssuerConfig(),
            issuer=issuer_url,
            redirect_uri=f'{ORIGIN}/api/v1/auth/callback',
        )
    )
    server, thread = start_issuer(issuer, port)
    issuer_client = TestClient(issuer, follow_redirects=False)
    db_path = str(tmp_path / 'courses-ingestion-http.db')
    staging_dir = tmp_path / 'staging'
    values = {
        'IDENTITY_ENABLED': 'true',
        'IDENTITY_ISSUER': issuer_url,
        'IDENTITY_CLIENT_ID': 's01-app',
        'IDENTITY_CLIENT_SECRET': 'synthetic-fixture-secret',
        'IDENTITY_REDIRECT_URI': f'{ORIGIN}/api/v1/auth/callback',
        'IDENTITY_COOKIE_SECURE': 'false',
        'DATABASE_URL': f'sqlite:///{db_path}',
        'COURSES_ENABLED': 'true',
        'COURSES_STAGING_DIR': str(staging_dir),
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    reset_db_engine_for_tests(f'sqlite:///{db_path}')
    app = create_app()
    yield app, issuer_client, db_path, staging_dir
    stop_issuer(server, thread)


def _client(app) -> TestClient:
    return TestClient(app, base_url=ORIGIN, follow_redirects=False)


def _login(client: TestClient, issuer: TestClient, account: str) -> None:
    start = client.get('/api/v1/auth/login')
    assert start.status_code == 302
    location = urlparse(start.headers['location'])
    chosen = issuer.get(f'{location.path}?{location.query}&account={account}')
    assert chosen.status_code == 302
    callback = urlparse(chosen.headers['location'])
    done = client.get(f'{callback.path}?{callback.query}')
    assert done.status_code == 302
    assert client.get('/api/v1/auth/me').status_code == 200


def _upload(
    client: TestClient,
    content: bytes = PDF_BYTES,
    filename: str = 'shadow.pdf',
    request_id: str = 'req-1',
    title: str | None = None,
    **headers: str,
):
    request_headers = {'Origin': ORIGIN}
    request_headers.update(headers)
    data = {'client_request_id': request_id}
    if title is not None:
        data['title'] = title
    return client.post(
        PATH,
        files={'file': (filename, content, 'application/octet-stream')},
        data=data,
        headers=request_headers,
    )


def _job_rows(db_path: str) -> list[tuple[str, str, str]]:
    connection = sqlite3.connect(db_path)
    try:
        return connection.execute(
            'SELECT job_id, owner_id, content_sha256 FROM courses_ingestion_jobs'
        ).fetchall()
    finally:
        connection.close()


def _staged(staging_dir: Path, owner_id: str) -> list[Path]:
    directory = staging_dir / owner_id
    return sorted(directory.glob('*.bin')) if directory.exists() else []


def test_routes_are_default_off(harness, monkeypatch) -> None:
    """No upload/read route exists until the flag is explicitly enabled."""
    app, _, _, _ = harness
    assert app.state.courses_worker_loop is not None
    monkeypatch.delenv('COURSES_ENABLED', raising=False)
    dark = create_app()
    assert dark.state.courses_worker_loop is None
    client = _client(dark)
    assert client.get(f'{PATH}/{"0" * 32}').status_code == 404
    response = client.post(PATH, files={'file': ('shadow.pdf', PDF_BYTES)})
    assert response.status_code == 404


def test_queued_before_extraction(harness) -> None:
    """Admission returns queued, stages bytes first and never extracts inline."""
    app, issuer, db_path, staging_dir = harness
    client = _client(app)
    assert client.get(PATH.replace('/ingestions', '/ingestions/x')).status_code == 401
    assert _upload(client, Origin='https://attacker.example').status_code in (401, 422)

    _login(client, issuer, 'a')
    owner_id = client.get('/api/v1/auth/me').json()['owner_id']
    created = _upload(client, request_id='req-immediate', title='Shadow one')
    assert created.status_code == 201
    body = created.json()
    assert body['state'] == 'queued' and body['replayed'] is False
    job_id = body['job_id']

    staged = _staged(staging_dir, owner_id)
    assert [path.stem for path in staged] == [job_id]
    assert hashlib.sha256(staged[0].read_bytes()).hexdigest() == hashlib.sha256(
        PDF_BYTES
    ).hexdigest()

    job = client.get(f'{PATH}/{job_id}')
    assert job.status_code == 200
    assert job.json() == {
        'job_id': job_id,
        'state': 'queued',
        'attempts': 0,
        'created_at': job.json()['created_at'],
        'updated_at': job.json()['updated_at'],
        'failure_reason': None,
        'item_count': 0,
    }
    assert job.json()['created_at'].endswith('Z')
    # No worker is wired: the job cannot advance past queued in this slice.
    assert _job_rows(db_path)[0][0] == job_id


def test_two_owners_are_isolated(harness) -> None:
    """Identical content for two verified owners yields two private jobs."""
    app, issuer, db_path, staging_dir = harness
    client_a = _client(app)
    client_b = _client(app)
    _login(client_a, issuer, 'a')
    _login(client_b, issuer, 'b')
    owner_a = client_a.get('/api/v1/auth/me').json()['owner_id']
    owner_b = client_b.get('/api/v1/auth/me').json()['owner_id']
    assert owner_a != owner_b

    job_a = _upload(client_a, request_id='req-a').json()['job_id']
    job_b = _upload(client_b, request_id='req-b', filename='slides.pptx').json()['job_id']
    assert job_a != job_b
    assert client_a.get(f'{PATH}/{job_a}').status_code == 200
    assert client_b.get(f'{PATH}/{job_b}').status_code == 200
    assert client_a.get(f'{PATH}/{job_b}').status_code == 404
    assert client_b.get(f'{PATH}/{job_a}').status_code == 404
    # A caller-supplied owner selector cannot widen the visible account.
    assert client_b.get(f'{PATH}/{job_a}?owner_id={owner_a}').status_code == 404
    assert len(_staged(staging_dir, owner_a)) == 1
    assert len(_staged(staging_dir, owner_b)) == 1
    assert len(_job_rows(db_path)) == 2


def test_invalid_inputs_are_rejected_without_a_job(harness) -> None:
    """Empty, oversize, wrong-kind and malformed inputs admit nothing."""
    app, issuer, db_path, _ = harness
    client = _client(app)
    _login(client, issuer, 'a')

    assert _upload(client, content=b'').status_code == 422
    assert _upload(client, content=b'x' * (MAX_DOC_BYTES + 1)).status_code == 422
    assert _upload(client, filename='payload.exe').status_code == 422
    assert _upload(client, request_id='bad request id').status_code == 422
    assert _upload(client, title='t' * 201).status_code == 422
    assert client.get(f'{PATH}/not-a-job').status_code == 422
    assert client.get(f'{PATH}/{"0" * 32}').status_code == 404
    assert _job_rows(db_path) == []


def test_duplicate_concurrency_converges_on_one_job(harness) -> None:
    """Two simultaneous identical uploads converge on one row and one file."""
    app, issuer, db_path, staging_dir = harness
    client = _client(app)
    _login(client, issuer, 'a')
    owner_id = client.get('/api/v1/auth/me').json()['owner_id']
    barrier = threading.Barrier(2)
    results: list[object] = [None, None]

    def submit(index: int) -> None:
        barrier.wait()
        response = _upload(client, request_id='req-concurrent')
        results[index] = (response.status_code, response.json()['job_id'])

    threads = [threading.Thread(target=submit, args=(i,)) for i in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted((status for status, _ in results)) == [200, 201]
    assert results[0][1] == results[1][1]  # type: ignore[index]

    replay = _upload(client, request_id='req-different-key')
    assert replay.status_code == 200
    assert replay.json()['job_id'] == results[0][1]  # type: ignore[index]
    assert replay.json()['replayed'] is True

    rows = _job_rows(db_path)
    assert len(rows) == 1
    assert len(_staged(staging_dir, owner_id)) == 1
    assert client.get(f'{PATH}/{rows[0][0]}').status_code == 200


def test_staging_bound_is_admission_busy(harness) -> None:
    """The per-owner staging cap rejects a third distinct document (409)."""
    app, issuer, db_path, staging_dir = harness
    client = _client(app)
    _login(client, issuer, 'a')
    owner_id = client.get('/api/v1/auth/me').json()['owner_id']

    assert _upload(client, PDF_BYTES, request_id='req-1').status_code == 201
    assert _upload(client, PDF_OTHER, request_id='req-2').status_code == 201
    third = _upload(client, PPTX_BYTES, request_id='req-3')
    assert third.status_code == 409
    assert 'admission_busy' in third.json()['detail']

    assert len(_staged(staging_dir, owner_id)) == 2
    assert len(_job_rows(db_path)) == 2


def test_worker_completion_is_reflected_in_owner_scoped_job_read(harness) -> None:
    """The staged upload advances only when the worker runs; output stays private."""
    app, issuer, _, staging_dir = harness
    client = _client(app)
    _login(client, issuer, 'a')
    owner = CourseOwner(owner_id=client.get('/api/v1/auth/me').json()['owner_id'])
    job_id = _upload(client, request_id='req-worker').json()['job_id']

    store = app.state.courses_ingestion_store
    worker = app.state.courses_ingestion_worker
    assert store.get(owner, job_id).state == 'queued'  # type: ignore[union-attr]
    first = worker.run_once()
    assert first.outcome == 'completed' and first.job_id == job_id
    assert worker.run_once().outcome == 'idle'

    job = client.get(f'{PATH}/{job_id}').json()
    assert job['state'] == 'completed' and job['item_count'] == 2
    assert store.items(owner, job_id) == ('Shadow one.', 'Shadow two.')
    assert store.retry(owner, job_id) is None  # completed jobs are immutable
    assert _staged(staging_dir, owner.owner_id) == []  # terminal cleanup


def test_malformed_job_retry_is_bounded(harness) -> None:
    """A malformed upload aborts with a typed reason; retries cannot loop forever."""
    app, issuer, _, _ = harness
    client = _client(app)
    _login(client, issuer, 'a')
    worker = app.state.courses_ingestion_worker

    created = _upload(client, content=b'not a real pdf', filename='bad.pdf', request_id='req-bad')
    assert created.status_code == 201
    job_id = created.json()['job_id']
    assert worker.run_once().outcome == 'invalid_format'
    failed = client.get(f'{PATH}/{job_id}').json()
    assert failed['state'] == 'failed' and failed['failure_reason'] == 'invalid_format'

    retried = client.post(f'{PATH}/{job_id}/retry', headers={'Origin': ORIGIN})
    assert retried.status_code == 200 and retried.json()['state'] == 'queued'
    assert worker.run_once().outcome == 'invalid_format'
    assert client.get(f'{PATH}/{job_id}').json()['attempts'] == 2
    assert client.post(f'{PATH}/{job_id}/retry', headers={'Origin': ORIGIN}).status_code == 409
