"""Courses #100 — isolated WSL PostgreSQL HTTP integration (real synthetic docs).

Runs against the uniquely named loopback compose project registered in
``deploy/c1-postgres/.env`` (never a demo/shared/live database). Proves:
Alembic-migrated schema, two verified OIDC owners uploading real synthetic
PDF/PPTX through the default-off API while the enabled worker loop advances
them to ``completed`` (ready), per-owner lookup, one-worker restart recovery,
malformed abort with bounded retry, and terminal staging cleanup.

Run from the repository root with the backend environment:

    uv --directory apps/backend run --frozen python \
        ../../research/voice-100/courses-c1/run_pg_http_integration.py

No real learner document, OCR, model call, provider, deploy or PR. All bytes are
generated in a TemporaryDirectory by the #97 spike generators.
"""
from __future__ import annotations

import os
import sys
import tempfile
import time
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[3]
BACKEND = ROOT / 'apps' / 'backend'
ENV_FILE = ROOT / 'deploy' / 'c1-postgres' / '.env'
sys.path.insert(0, str(BACKEND / 'src'))
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(ROOT / 'research' / 'voice-97' / 'courses-c1' / 'spike'))

from fastapi.testclient import TestClient  # noqa: E402

from english_learning_api.domain.courses import CourseOwner  # noqa: E402
from tests.fixtures.local_issuer import (  # noqa: E402
    IssuerConfig,
    create_issuer_app,
    free_port,
    start_issuer,
    stop_issuer,
)
from run_extraction_spike import make_pdf, make_pptx  # noqa: E402

PATH = '/api/v1/courses/ingestions'
ORIGIN = 'http://127.0.0.1:8000'
PDF_LINES = ['COURSE-HEADER::SHADOWING-101', 'PDF-PAGE-001', 'PDF-LINE-A', 'PDF-LINE-B']
PPTX_LINES = ['COURSE-HEADER::SHADOWING-101', 'PPTX-SLIDE-001', 'PPTX-LINE-A', 'PPTX-LINE-B']
RESTART_LINES = ['RESTART-HEADER', 'RESTART-SLIDE-001', 'RESTART-LINE']


def emit(key: str, value: object) -> None:
    print(f'{key}={value}')


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(message)


def read_isolated_env() -> dict[str, str]:
    require(ENV_FILE.is_file(), f'missing {ENV_FILE}')
    values: dict[str, str] = {}
    for raw in ENV_FILE.read_text(encoding='utf-8').splitlines():
        if raw.startswith('C1_POSTGRES_') and '=' in raw:
            key, value = raw.split('=', 1)
            values[key] = value.strip()
    expected = {
        'C1_POSTGRES_HOST', 'C1_POSTGRES_PORT', 'C1_POSTGRES_USER',
        'C1_POSTGRES_PASSWORD', 'C1_POSTGRES_DB', 'C1_POSTGRES_VOLUME',
        'C1_POSTGRES_PROJECT',
    }
    require(expected <= set(values), 'isolated env is missing required keys')
    require(values['C1_POSTGRES_HOST'] == '127.0.0.1', 'host is not loopback')
    require(values['C1_POSTGRES_PORT'] != '5432', 'port is not isolated')
    return values


def pg_url(values: dict[str, str]) -> str:
    from urllib.parse import quote

    return (
        'postgresql+psycopg://'
        f"{values['C1_POSTGRES_USER']}:{quote(values['C1_POSTGRES_PASSWORD'])}"
        f"@{values['C1_POSTGRES_HOST']}:{values['C1_POSTGRES_PORT']}"
        f"/{values['C1_POSTGRES_DB']}"
    )


def login(client: TestClient, issuer: TestClient, account: str) -> None:
    start = client.get('/api/v1/auth/login')
    require(start.status_code == 302, 'auth/login did not redirect')
    location = urlparse(start.headers['location'])
    chosen = issuer.get(f'{location.path}?{location.query}&account={account}')
    require(chosen.status_code == 302, 'issuer did not choose an account')
    callback = urlparse(chosen.headers['location'])
    done = client.get(f'{callback.path}?{callback.query}')
    require(done.status_code == 302, 'auth callback failed')


def upload(
    client: TestClient,
    filename: str,
    raw: bytes,
    request_id: str,
) -> tuple[int, dict]:
    response = client.post(
        PATH,
        files={'file': (filename, raw, 'application/octet-stream')},
        data={'client_request_id': request_id},
        headers={'Origin': ORIGIN},
    )
    return response.status_code, response.json()


def wait_terminal(client: TestClient, job_id: str, timeout: float = 25.0) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        response = client.get(f'{PATH}/{job_id}')
        require(response.status_code == 200, f'job read failed: {response.status_code}')
        body = response.json()
        if body['state'] in ('completed', 'failed'):
            return body
        time.sleep(0.1)
    raise SystemExit(f'job {job_id} did not reach a terminal state in {timeout}s')


def _dump_jobs(app) -> None:
    import sys as _sys
    import threading as _threading
    import traceback as _traceback

    from sqlalchemy import text

    store = app.state.courses_ingestion_store
    with store._session() as session:
        rows = session.execute(
            text(
                'SELECT job_id, state, attempts, failure_reason, lease_token '
                'FROM courses_ingestion_jobs ORDER BY created_at'
            )
        ).all()
    emit('db_jobs', [tuple(row) for row in rows])
    for thread in _threading.enumerate():
        if thread.name == 'courses-worker-loop':
            frame = _sys._current_frames().get(thread.ident)
            emit('loop_stack', ''.join(_traceback.format_stack(frame)) if frame else 'no-frame')


def configure(staging: Path, url: str, issuer_url: str, poll: str = '0.2') -> None:
    os.environ.update(
        {
            'DATABASE_URL': url,
            'IDENTITY_ENABLED': 'true',
            'IDENTITY_ISSUER': issuer_url,
            'IDENTITY_CLIENT_ID': 's01-app',
            'IDENTITY_CLIENT_SECRET': 'synthetic-fixture-secret',
            'IDENTITY_REDIRECT_URI': f'{ORIGIN}/api/v1/auth/callback',
            'IDENTITY_COOKIE_SECURE': 'false',
            'COURSES_ENABLED': 'true',
            'COURSES_PARSER_MODE': 'real',
            'COURSES_MAX_DOC_BYTES': '200000',
            'COURSES_STAGING_DIR': str(staging),
            'COURSES_POLL_SECONDS': poll,
            'COURSES_LEASE_SECONDS': '2',
        }
    )


def main() -> int:
    values = read_isolated_env()
    url = pg_url(values)
    port = free_port()
    issuer_url = f'http://127.0.0.1:{port}'
    issuer_app = create_issuer_app(
        replace(
            IssuerConfig(),
            issuer=issuer_url,
            redirect_uri=f'{ORIGIN}/api/v1/auth/callback',
        )
    )
    server, thread = start_issuer(issuer_app, port)
    issuer = TestClient(issuer_app, follow_redirects=False)
    try:
        with tempfile.TemporaryDirectory(prefix='c1-100-pg-http-') as tmp:
            staging = Path(tmp) / 'staging'
            configure(staging, url, issuer_url)
            # Import only after DATABASE_URL points at the isolated instance:
            # api.app builds a module-level app; importing it earlier would
            # create/touch the default SQLite demo DB.
            from english_learning_api.api.app import create_app

            app = create_app()
            with TestClient(app, base_url=ORIGIN, follow_redirects=False) as client_a:
                client_b = TestClient(app, base_url=ORIGIN, follow_redirects=False)
                login(client_a, issuer, 'a')
                login(client_b, issuer, 'b')
                owner_a = client_a.get('/api/v1/auth/me').json()['owner_id']
                owner_b = client_b.get('/api/v1/auth/me').json()['owner_id']
                require(owner_a != owner_b, 'fake owners are not distinct')

                pdf_path = Path(tmp) / 'lesson.pdf'
                pptx_path = Path(tmp) / 'lesson.pptx'
                make_pdf(pdf_path, [PDF_LINES])
                make_pptx(pptx_path, [PPTX_LINES])
                status_a, body_a = upload(client_a, 'lesson.pdf', pdf_path.read_bytes(), 'pg-pdf')
                status_b, body_b = upload(client_b, 'lesson.pptx', pptx_path.read_bytes(), 'pg-pptx')
                require((status_a, status_b) == (201, 201), 'real-format upload was not admitted')
                job_a, job_b = body_a['job_id'], body_b['job_id']
                emit('phase', 'pdf_upload_ready')
                try:
                    ready_a = wait_terminal(client_a, job_a)
                    ready_b = wait_terminal(client_b, job_b)
                except SystemExit:
                    _dump_jobs(app)
                    raise
                require(ready_a['state'] == 'completed', f'PDF job not ready: {ready_a}')
                require(ready_b['state'] == 'completed', f'PPTX job not ready: {ready_b}')
                require(ready_a['item_count'] == 4, f'PDF item count wrong: {ready_a}')
                require(ready_b['item_count'] == 4, f'PPTX item count wrong: {ready_b}')

                store = app.state.courses_ingestion_store
                items_a = store.items(CourseOwner(owner_id=owner_a), job_a)
                items_b = store.items(CourseOwner(owner_id=owner_b), job_b)
                require(list(items_a) == PDF_LINES, 'PDF items do not match source order')
                require(list(items_b) == PPTX_LINES, 'PPTX items do not match source order')
                require(
                    client_a.get(f'{PATH}/{job_b}').status_code == 404,
                    'owner A could read owner B job',
                )
                require(
                    client_b.get(f'{PATH}/{job_a}').status_code == 404,
                    'owner B could read owner A job',
                )

                # Malformed doc aborts with a typed reason; retry is bounded.
                status_bad, body_bad = upload(client_a, 'bad.pdf', b'not a real pdf', 'pg-bad')
                require(status_bad == 201, 'malformed upload was not admitted')
                emit('phase', 'malformed_retry')
                try:
                    failed = wait_terminal(client_a, body_bad['job_id'])
                except SystemExit:
                    _dump_jobs(app)
                    raise
                require(
                    failed['state'] == 'failed' and failed['failure_reason'] == 'invalid_format',
                    f'malformed job was not aborted correctly: {failed}',
                )
                retry = client_a.post(
                    f"{PATH}/{body_bad['job_id']}/retry", headers={'Origin': ORIGIN}
                )
                require(retry.status_code == 200, f'retry was refused: {retry.status_code}')
                try:
                    failed_again = wait_terminal(client_a, body_bad['job_id'])
                except SystemExit:
                    _dump_jobs(app)
                    raise
                require(failed_again['attempts'] == 2, 'attempt cap was not enforced')
                final_retry = client_a.post(
                    f"{PATH}/{body_bad['job_id']}/retry", headers={'Origin': ORIGIN}
                )
                require(final_retry.status_code == 409, 'capped retry should be 409')
                require(store.items(CourseOwner(owner_id=owner_a), body_bad['job_id']) == (),
                        'failed job produced output')

            # Simulated crash: no loop, a claimed lease is left in the DB.
            crash_app = create_app()
            crash_client = TestClient(crash_app, base_url=ORIGIN, follow_redirects=False)
            login(crash_client, issuer, 'b')
            restart_path = Path(tmp) / 'restart.pptx'
            make_pptx(restart_path, [RESTART_LINES])
            _, restart_body = upload(
                crash_client, 'restart.pptx', restart_path.read_bytes(), 'pg-restart'
            )
            restart_id = restart_body['job_id']
            crashed = crash_app.state.courses_ingestion_store.claim(
                'crashed-worker', datetime.now(timezone.utc)
            )
            require(crashed is not None and crashed.job_id == restart_id, 'crash claim failed')

            # Restart: startup recovery requeues the expired lease; the loop finishes it.
            time.sleep(3)
            configure(staging, url, issuer_url)
            restart_app = create_app()
            with TestClient(restart_app, base_url=ORIGIN, follow_redirects=False) as resumed:
                login(resumed, issuer, 'b')
                emit('phase', 'restart_recovery')
                try:
                    recovered = wait_terminal(resumed, restart_id)
                except SystemExit:
                    _dump_jobs(restart_app)
                    raise
                require(recovered['state'] == 'completed', f'restart job stuck: {recovered}')
                recovered_items = restart_app.state.courses_ingestion_store.items(
                    CourseOwner(owner_id=owner_b), restart_id
                )
                require(list(recovered_items) == RESTART_LINES, 'restart output duplicated/missing')
                require(recovered['item_count'] == len(RESTART_LINES), 'restart item count wrong')

            for job_id, owner_id in ((job_a, owner_a), (job_b, owner_b), (restart_id, owner_b)):
                require(
                    not (staging / owner_id / f'{job_id}.bin').exists(),
                    f'terminal staging not cleaned for {job_id}',
                )

            emit('pg_project', values['C1_POSTGRES_PROJECT'])
            emit('pg_port', values['C1_POSTGRES_PORT'])
            emit('pdf_ready', ready_a['state'])
            emit('pdf_items', list(items_a))
            emit('pptx_ready', ready_b['state'])
            emit('pptx_items', list(items_b))
            emit('malformed_reason', failed['failure_reason'])
            emit('retry_attempts', failed_again['attempts'])
            emit('capped_retry_status', final_retry.status_code)
            emit('restart_ready', recovered['state'])
            emit('restart_items', list(recovered_items))
            emit('staged_after_terminal', 0)
        print('ALL PASS')
        return 0
    finally:
        stop_issuer(server, thread)


if __name__ == '__main__':
    sys.exit(main())
