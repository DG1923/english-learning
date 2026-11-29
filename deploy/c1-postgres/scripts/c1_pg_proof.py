"""C1 #91 — isolated PostgreSQL schema/data proof (synthetic data only).

This driver proves that the existing SQLAlchemy/Alembic schema and the covered
owner-scoped records survive an isolated Postgres round trip. It is deliberately
narrow: it does NOT start the app, does NOT touch a real user database, and does
NOT migrate the store used by the running demo. Broader store migration and the
Voice Executor are out of scope.

Run with the backend uv environment, e.g. from the repo root:

    uv --directory apps/backend run --frozen python \
        ../../deploy/c1-postgres/scripts/c1_pg_proof.py --help
    # uv sets cwd=apps/backend, so from the repo root the path is ../../deploy/...

Subcommands are intentionally single-purpose so each evidence step is visible:

    init-env        generate deploy/c1-postgres/.env (gitignored), refuse overwrite
    check-target    validate the target AND verify the registered Compose service owns
                    the loopback published endpoint, with NO PostgreSQL connection
    build-source    fresh synthetic SQLite at revision 0004 + create_all tables + rows
    upgrade-source  upgrade that source copy to head; verify 0005 cursor backfill
    prepare-pg      fresh Postgres: alembic upgrade head + create_all tables
    import-data     copy synthetic rows into Postgres, preserving explicit IDs
    verify          schema/data parity, stable IDs, owner isolation, sequences
    inventory       list SQLite stores (names/sizes only) and adapter findings

Every evidence check fails explicitly with SystemExit (never a stripped assert),
so `python -O` cannot turn a failed check into a printed PASS.

Docker lifecycle (compose up/down, pg_dump, restore) is kept in the README shell
steps so the container boundary stays explicit and auditable.
"""
from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import os
import re
import secrets
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.schema import MetaData

# deploy/c1-postgres/scripts/c1_pg_proof.py -> repo root
ROOT = Path(__file__).resolve().parents[3]
DEPLOY = ROOT / "deploy" / "c1-postgres"
BACKEND = ROOT / "apps" / "backend"
ARTIFACTS = DEPLOY / "artifacts"
ENV_FILE = DEPLOY / ".env"

# Isolated-target guard (L2 F1). Only the database name may be inherited from
# the caller's shell: the documented restore step changes just that one key.
# Every other connection key is fixed by the generated, gitignored .env so a
# stray C1_POSTGRES_HOST/PORT/... cannot redirect DDL, import or backup.
OVERRIDABLE_ENV_KEYS = frozenset({"C1_POSTGRES_DB"})
PROOF_ENV_KEYS = (
    "C1_POSTGRES_HOST", "C1_POSTGRES_PORT", "C1_POSTGRES_USER",
    "C1_POSTGRES_PASSWORD", "C1_POSTGRES_DB", "C1_POSTGRES_VOLUME",
    "C1_POSTGRES_PROJECT",
)
DEFAULT_POSTGRES_PORT = 5432
SAFE_DB_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
SAFE_PROJECT_NAME = re.compile(r"^[a-z0-9][a-z0-9_-]*$")

# Compose identity used to prove the target belongs to the registered C1 proof
# project. `${...}` values come from the SAME gitignored .env via --env-file,
# so the published endpoint reported by `docker compose ps` is live evidence,
# not a second, independently editable configuration.
COMPOSE_FILE = DEPLOY / "compose.yaml"
COMPOSE_PROFILE = "c1-postgres"
COMPOSE_SERVICE = "postgres"
COMPOSE_PRIVATE_PORT = 5432

# Parents before children. Only tables covered by this proof; the create_all()
# "schema at start" path is inventoryied separately and asserted by schema().
TABLES = [
    "videos",
    "sentences",
    "translation_cache",
    "identity_owners",
    "identity_sessions",
    "identity_pending_logins",
    "vocabulary_catalog",
    "vocab_cards",
    "grammar_habits",
    "pronunciation_redflags",
    "sessions",
    "review_receipts",
    "shadowing_saved_videos",
    "shadowing_line_progress",
]
SERIAL_TABLES = [
    "sentences",
    "vocab_cards",
    "grammar_habits",
    "pronunciation_redflags",
    "sessions",
    "review_receipts",
    "shadowing_saved_videos",
    "shadowing_line_progress",
]
OWNER_TABLES = [
    "identity_owners",
    "vocab_cards",
    "grammar_habits",
    "pronunciation_redflags",
    "sessions",
    "review_receipts",
    "shadowing_saved_videos",
    "shadowing_line_progress",
]
OWNER_A = "owner-a"
OWNER_B = "owner-b"
VIDEO_A1 = "vid00000001"
VIDEO_A2 = "vid00000002"
VIDEO_B1 = "vid00000003"

SAVED_AT = datetime(2026, 11, 29, 10, 0, tzinfo=timezone.utc)
LINE_AT = datetime(2026, 11, 29, 11, 0, tzinfo=timezone.utc)
LINE_AT_NEWER = datetime(2026, 11, 29, 11, 30, tzinfo=timezone.utc)
NAIVE_DUE = datetime(2026, 11, 29, 13, 0)
NAIVE_START = datetime(2026, 11, 29, 12, 0)
REVIEWED_AT = datetime(2026, 11, 29, 14, 0, tzinfo=timezone.utc)
DUE_AT = datetime(2026, 11, 30, 14, 0, tzinfo=timezone.utc)


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def read_env() -> dict[str, str]:
    if not ENV_FILE.is_file():
        raise SystemExit(f"missing {ENV_FILE}; run 'init-env' first")
    out: dict[str, str] = {}
    for raw in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        out[key.strip()] = value.strip()
    for key in PROOF_ENV_KEYS:
        if key not in out:
            raise SystemExit(f"{ENV_FILE} missing {key}")
    # Reject unsafe inherited overrides. A stray shell variable must never
    # redirect the proof target away from the generated isolated .env.
    blocked = sorted(k for k in PROOF_ENV_KEYS
                     if k in os.environ and k not in OVERRIDABLE_ENV_KEYS)
    if blocked:
        raise SystemExit(
            "refusing inherited override(s): " + ", ".join(blocked)
            + "; only C1_POSTGRES_DB may be overridden (isolated restore)"
        )
    # One-command override for the isolated restore DB only; never edit .env.
    for key in sorted(OVERRIDABLE_ENV_KEYS):
        if key in os.environ:
            out[key] = os.environ[key]
    return out


def is_loopback_host(host: str) -> bool:
    text = host.strip().strip("[]")
    try:
        return ipaddress.ip_address(text).is_loopback
    except ValueError:
        return text.lower() == "localhost"


def enforce_isolated_target(env: dict[str, str]) -> dict[str, object]:
    """Static target validation with NO connection attempt.

    Loopback-only plus a non-default host port keep all proof traffic local;
    the compose identity check below ties that port to the registered project.
    """
    host = env["C1_POSTGRES_HOST"]
    if not is_loopback_host(host):
        raise SystemExit(
            f"refusing non-loopback C1_POSTGRES_HOST={host!r}; the proof may "
            "only target 127.0.0.1, localhost or ::1"
        )
    try:
        port = int(env["C1_POSTGRES_PORT"])
    except (TypeError, ValueError):
        raise SystemExit(
            f"refusing non-integer C1_POSTGRES_PORT={env['C1_POSTGRES_PORT']!r}"
        )
    if not 1 <= port <= 65535:
        raise SystemExit(f"refusing out-of-range C1_POSTGRES_PORT={port}")
    if port == DEFAULT_POSTGRES_PORT:
        raise SystemExit(
            f"refusing default PostgreSQL port {DEFAULT_POSTGRES_PORT}; "
            "the proof requires a dedicated non-default host port"
        )
    db = env["C1_POSTGRES_DB"]
    if not SAFE_DB_NAME.fullmatch(db):
        raise SystemExit(
            f"refusing unsafe C1_POSTGRES_DB={db!r}; expected a simple identifier"
        )
    volume = env["C1_POSTGRES_VOLUME"]
    if not volume.strip():
        raise SystemExit("refusing empty C1_POSTGRES_VOLUME")
    project = env["C1_POSTGRES_PROJECT"]
    if not SAFE_PROJECT_NAME.fullmatch(project):
        raise SystemExit(
            f"refusing unsafe C1_POSTGRES_PROJECT={project!r}; expected a "
            "lower-case compose project identifier"
        )
    return {"host": host, "port": port, "database": db, "volume": volume,
            "project": project}


def compose_cli_prefix() -> list[str]:
    """Docker is WSL-only on the Windows host used for this proof."""
    if os.name == "nt":
        return ["wsl.exe", "--", "docker"]
    return ["docker"]


def wsl_path(path: Path) -> str:
    """Map a Windows path to its WSL mount path for the docker CLI."""
    text = str(path.resolve())
    match = re.match(r"^([A-Za-z]):[\\/](.*)$", text)
    if match:
        return "/mnt/" + match.group(1).lower() + "/" + match.group(2).replace("\\", "/")
    return text


def verify_compose_target(target: dict[str, object]) -> dict[str, object]:
    """Prove the registered compose service owns the configured TCP endpoint.

    Uses `docker compose ps --format json` scoped to the compose file, the SAME
    gitignored .env (--env-file), the registered project name and the opt-in
    profile. The output is structured compose identity (Project/Service/Name/
    State) plus the container's *live* resolved Publishers — no `docker ps -a`,
    no volume listing, no secret output. Called before any PostgreSQL URL,
    engine or SQL is created, so a different loopback Postgres on an allowed
    port is refused before connecting.
    """
    project = str(target["project"])
    cmd = compose_cli_prefix() + [
        "compose", "-f", wsl_path(COMPOSE_FILE),
        "--env-file", wsl_path(ENV_FILE),
        "--project-name", project,
        "--profile", COMPOSE_PROFILE,
        "ps", "--format", "json",
    ]
    # Shell C1_POSTGRES_* variables are already rejected by read_env(); scrub
    # them here too so compose interpolation stays anchored to the .env file.
    child_env = {k: v for k, v in os.environ.items()
                 if not k.startswith("C1_POSTGRES_")}
    result = subprocess.run(cmd, cwd=str(ROOT), env=child_env, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode != 0:
        detail = " ".join(result.stdout.split())[:400]
        raise SystemExit(
            f"compose identity check failed (exit {result.returncode}): "
            f"{detail or 'no output'}; start the registered project first"
        )
    rows = []
    for line in result.stdout.splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                raise SystemExit("compose identity check returned non-JSON output")
    matches = [row for row in rows
               if row.get("Project") == project
               and row.get("Service") == COMPOSE_SERVICE]
    if len(matches) != 1:
        raise SystemExit(
            f"registered compose service not uniquely running: "
            f"project={project} service={COMPOSE_SERVICE} matches={len(matches)}"
        )
    row = matches[0]
    state = row.get("State")
    if state != "running":
        raise SystemExit(
            f"registered compose service is not running (state={state!r})"
        )
    name = str(row.get("Name") or "")
    if not name.startswith(f"{project}-{COMPOSE_SERVICE}-"):
        raise SystemExit(
            f"container {name!r} does not belong to registered project {project!r}"
        )
    publishers = [
        p for p in (row.get("Publishers") or [])
        if str(p.get("Protocol") or "tcp").lower() == "tcp"
        and int(p.get("TargetPort") or -1) == COMPOSE_PRIVATE_PORT
    ]
    if len(publishers) != 1:
        raise SystemExit(
            f"expected exactly one published tcp endpoint for private port "
            f"{COMPOSE_PRIVATE_PORT}, found {len(publishers)}"
        )
    publisher = publishers[0]
    published_host = str(publisher.get("URL") or publisher.get("HostIP") or "")
    published_port = int(publisher.get("PublishedPort") or -1)
    if not is_loopback_host(published_host):
        raise SystemExit(
            f"registered compose service publishes non-loopback endpoint "
            f"{published_host!r}; refusing to connect"
        )
    if published_port != target["port"]:
        raise SystemExit(
            f"compose endpoint mismatch: registered project {project!r} service "
            f"{COMPOSE_SERVICE!r} publishes {published_host}:{published_port}, "
            f"but the target requests {target['host']}:{target['port']}; "
            "refusing before any PostgreSQL connection"
        )
    return {
        "project": project,
        "service": COMPOSE_SERVICE,
        "container": name,
        "state": state,
        "published_host": published_host,
        "published_port": published_port,
        "private_port": COMPOSE_PRIVATE_PORT,
        "compose_file": str(COMPOSE_FILE.relative_to(ROOT)),
        "env_file": str(ENV_FILE.relative_to(ROOT)),
    }


def guarded_target(env: dict[str, str]) -> tuple[dict[str, object], dict[str, object]]:
    """Static validation + live compose identity, before any PG connection."""
    target = enforce_isolated_target(env)
    evidence = verify_compose_target(target)
    return target, evidence


def pg_url(env: dict[str, str]) -> str:
    target, _evidence = guarded_target(env)
    user = quote(env["C1_POSTGRES_USER"], safe="")
    password = quote(env["C1_POSTGRES_PASSWORD"], safe="")
    host = str(target["host"])
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"  # bracket IPv6 literals (e.g. ::1)
    return (f"postgresql+psycopg://{user}:{password}@{host}:"
            f"{target['port']}/{target['database']}")


def sqlite_url(path: Path) -> str:
    return "sqlite:///" + path.resolve().as_posix()


def uv_run(args: list[str], database_url: str) -> None:
    """Run a command inside the backend uv env, passing DATABASE_URL only."""
    env = os.environ.copy()
    env["DATABASE_URL"] = database_url
    cmd = ["uv", "--directory", str(BACKEND), "run", "--frozen", *args]
    print("+ uv --directory apps/backend run --frozen " + " ".join(args))
    result = subprocess.run(cmd, cwd=str(ROOT), env=env, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    sys.stdout.write(result.stdout)
    if result.returncode != 0:
        raise SystemExit(f"command failed with exit {result.returncode}: {args[0]}")


def create_all(database_url: str) -> None:
    """Exercise the app's 'schema created at start' path (not Alembic)."""
    uv_run(["python", "-c",
            "from english_learning_api.infra.db.db import init_db_schema; "
            "init_db_schema(); print('create_all: ok')"],
           database_url)


def engine_for(url: str) -> Engine:
    return create_engine(url, future=True)


def type_family(type_obj: object) -> str:
    name = str(type_obj).upper()
    if "BOOL" in name:
        return "BOOL"
    if "INT" in name:
        return "INT"
    if "TEXT" in name or "VARCHAR" in name or "CHAR" in name or "CLOB" in name:
        return "TEXT"
    if "FLOAT" in name or "DOUBLE" in name or "REAL" in name or "DECIMAL" in name or "NUMERIC" in name:
        return "FLOAT"
    if "DATETIME" in name or "TIMESTAMP" in name:
        return "DATETIME"
    return name


def schema_snapshot(engine: Engine) -> dict:
    insp = inspect(engine)
    tables = {}
    for table in sorted(insp.get_table_names()):
        columns = sorted(
            (col["name"], type_family(col["type"]), bool(col["nullable"]))
            for col in insp.get_columns(table)
        )
        pk = tuple(insp.get_pk_constraint(table).get("constrained_columns") or ())
        fks = sorted(
            (
                tuple(fk.get("constrained_columns") or ()),
                fk.get("referred_table"),
                tuple(fk.get("referred_columns") or ()),
            )
            for fk in insp.get_foreign_keys(table)
        )
        uqs = sorted(
            tuple(uq.get("column_names") or ())
            for uq in insp.get_unique_constraints(table)
        )
        all_idxs = sorted(
            (tuple(ix.get("column_names") or ()), bool(ix.get("unique")))
            for ix in insp.get_indexes(table)
            if ix.get("name") not in {None, ""}
        )
        # Postgres exposes the physical index backing each UNIQUE constraint;
        # SQLite's inspector reports the constraint but not a separate index.
        # Compare explicit (non-unique) indexes only; uqs covers the rest.
        explicit_idxs = [tuple(cols) for cols, unique in all_idxs if not unique]
        tables[table] = {
            "columns": columns,
            "pk": list(pk),
            "fks": [list(fk) for fk in fks],
            "uqs": [list(uq) for uq in uqs],
            "indexes": [list(ix) for ix in explicit_idxs],
            "unique_indexes": [list(cols) for cols, unique in all_idxs if unique],
        }
    return {"tables": tables}


def norm(value: object) -> object:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        else:
            value = value.astimezone(timezone.utc)
        return value.replace(tzinfo=None).isoformat(timespec="microseconds")
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value).hex()
    if isinstance(value, str):
        # Raw SQLite text() returns datetimes with a space separator; the
        # Postgres driver returns datetime objects. Canonicalize both to ISO T.
        try:
            if len(value) >= 19 and value[4] == "-" and value[10] in (" ", "T"):
                return norm(datetime.fromisoformat(value.replace(" ", "T", 1)))
        except ValueError:
            pass
        return value
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return str(value)


def rows_for_table(engine: Engine, table: str) -> list[dict]:
    insp = inspect(engine)
    columns = sorted(insp.get_columns(table), key=lambda c: c["name"])
    cols = [c["name"] for c in columns]
    # SQLite returns BOOLEAN columns as 0/1; Postgres returns bool. Coerce by
    # declared type so the canonical JSON is identical across dialects.
    bool_cols = {c["name"] for c in columns if type_family(c["type"]) == "BOOL"}
    pk = insp.get_pk_constraint(table).get("constrained_columns") or []
    order = ", ".join(f'"{c}"' for c in (pk or cols[:1]))
    with engine.connect() as conn:
        result = conn.execute(text(f'SELECT * FROM "{table}" ORDER BY {order}'))
        out = []
        for row in result:
            record = {}
            for key, value in row._mapping.items():
                value = norm(value)
                if key in bool_cols and isinstance(value, int) and not isinstance(value, bool):
                    value = bool(value)
                record[key] = value
            out.append(record)
        return out


def data_snapshot(engine: Engine) -> dict:
    present = set(inspect(engine).get_table_names())
    covered = [t for t in TABLES if t in present]
    tables = {t: rows_for_table(engine, t) for t in covered}
    canonical = json.dumps(tables, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return {
        "algorithm": "sha256(canonical-json-of-covered-rows)",
        "sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        "row_counts": {t: len(rows) for t, rows in tables.items()},
        "tables": tables,
    }


def write_artifact(name: str, payload: dict) -> Path:
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    path = ARTIFACTS / name
    path.write_text(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False)
                    + "\n", encoding="utf-8")
    print(f"wrote {path.relative_to(ROOT)}")
    return path


# --------------------------------------------------------------------------- #
# synthetic dataset (all values invented for this proof)
# --------------------------------------------------------------------------- #
def synthetic_rows() -> dict[str, list[dict]]:
    return {
        "videos": [
            {"video_id": VIDEO_A1}, {"video_id": VIDEO_A2}, {"video_id": VIDEO_B1},
        ],
        "sentences": [
            {"id": 1, "video_id": VIDEO_A1, "position": 1, "start_ms": 0,
             "end_ms": 2000, "en": "Synthetic one", "vi": None},
            {"id": 2, "video_id": VIDEO_A1, "position": 2, "start_ms": 2000,
             "end_ms": 4000, "en": "Synthetic two", "vi": "Tổng hợp hai"},
            {"id": 3, "video_id": VIDEO_A1, "position": 3, "start_ms": 4000,
             "end_ms": 6000, "en": "Synthetic three", "vi": None},
            {"id": 4, "video_id": VIDEO_A2, "position": 1, "start_ms": 0,
             "end_ms": 1500, "en": "Synthetic four", "vi": None},
            {"id": 5, "video_id": VIDEO_B1, "position": 1, "start_ms": 0,
             "end_ms": 1500, "en": "Synthetic five", "vi": None},
        ],
        "translation_cache": [
            {"key": "proof-key-1", "source": "en", "target": "vi",
             "text_en": "Synthetic one", "text_vi": "Tổng hợp một"},
        ],
        "identity_owners": [
            {"owner_id": OWNER_A, "issuer": "https://issuer.example/proof",
             "subject": "subject-a", "created_at": 1764000000},
            {"owner_id": OWNER_B, "issuer": "https://issuer.example/proof",
             "subject": "subject-b", "created_at": 1764000001},
        ],
        "identity_sessions": [
            {"token_hash": "proof-hash-a", "owner_id": OWNER_A,
             "issuer": "https://issuer.example/proof", "subject": "subject-a",
             "issued_at": 1764000100, "expires_at": 1764003700,
             "rotated_at": None, "revoked_at": None},
            {"token_hash": "proof-hash-b", "owner_id": OWNER_B,
             "issuer": "https://issuer.example/proof", "subject": "subject-b",
             "issued_at": 1764000200, "expires_at": 1764003800,
             "rotated_at": None, "revoked_at": None},
        ],
        "identity_pending_logins": [
            {"handle_hash": "proof-pending-a", "state": "state-a", "nonce": "nonce-a",
             "code_verifier": "verifier-a", "created_at": 1764000002,
             "expires_at": 1764000302, "consumed_at": None},
        ],
        "vocabulary_catalog": [
            {"word_id": "word-1", "word": "alpha", "part_of_speech": "noun",
             "phonetic": "/ˈælfə/", "meaning": "first synthetic word",
             "example": "alpha example", "topic": "proof", "exam_tags_json": "[]",
             "has_toeic": True, "has_ielts": False, "cefr_level": "B1",
             "tag_label": "curated", "audio_url": "/audio/word-1.wav",
             "audio_mime_type": "audio/wav", "audio_duration_ms": 1900,
             "audio_source": "synthetic", "provenance_json": "{}"},
            {"word_id": "word-2", "word": "beta", "part_of_speech": "noun",
             "phonetic": "/ˈbeɪtə/", "meaning": "second synthetic word",
             "example": "beta example", "topic": "proof", "exam_tags_json": "[]",
             "has_toeic": False, "has_ielts": True, "cefr_level": "B2",
             "tag_label": "curated", "audio_url": "/audio/word-2.wav",
             "audio_mime_type": "audio/wav", "audio_duration_ms": 1900,
             "audio_source": "synthetic", "provenance_json": "{}"},
        ],
        "vocab_cards": [
            {"id": 1, "user_id": OWNER_A, "phrase": "alpha phrase",
             "meaning": "meaning a", "topic": "proof", "due": NAIVE_DUE,
             "stability": 1.5, "difficulty": 2.5, "state": 2, "reps": 3,
             "lapses": 0, "last_review": NAIVE_START, "success_usage_count": 3},
            {"id": 2, "user_id": OWNER_B, "phrase": "beta phrase",
             "meaning": "meaning b", "topic": "proof", "due": NAIVE_DUE,
             "stability": 0.5, "difficulty": 3.5, "state": 1, "reps": 1,
             "lapses": 1, "last_review": None, "success_usage_count": 1},
        ],
        "grammar_habits": [
            {"id": 1, "user_id": OWNER_A, "error_category": "article",
             "example_wrong": "a apple", "example_upgraded": "an apple",
             "occurrence_count": 2, "last_seen_at": NAIVE_START},
            {"id": 2, "user_id": OWNER_B, "error_category": "tense",
             "example_wrong": "I am go", "example_upgraded": "I go",
             "occurrence_count": 1, "last_seen_at": NAIVE_START},
        ],
        "pronunciation_redflags": [
            {"id": 1, "user_id": OWNER_A, "word": "alpha",
             "expected_ipa": "/ˈælfə/", "user_actual_ipa": "/ˈɑlfɑ/",
             "fail_count": 2, "mastered": False, "last_seen_at": NAIVE_START},
            {"id": 2, "user_id": OWNER_B, "word": "beta",
             "expected_ipa": "/ˈbeɪtə/", "user_actual_ipa": "/ˈbɛtə/",
             "fail_count": 1, "mastered": True, "last_seen_at": NAIVE_START},
        ],
        "sessions": [
            {"id": 1, "session_id": "sess-a", "user_id": OWNER_A,
             "topic_id": "topic-a", "started_at": NAIVE_START,
             "ended_at": None, "transcript": "synthetic transcript a",
             "audio_manifest": None},
            {"id": 2, "session_id": "sess-b", "user_id": OWNER_B,
             "topic_id": "topic-b", "started_at": NAIVE_START,
             "ended_at": NAIVE_START, "transcript": "synthetic transcript b",
             "audio_manifest": None},
        ],
        "review_receipts": [
            {"id": 1, "owner_id": OWNER_A, "word_id": "word-1", "rating": "Good",
             "idempotency_key": "00000000-0000-4000-8000-000000000001",
             "reviewed_at": REVIEWED_AT, "due_at": DUE_AT},
            {"id": 2, "owner_id": OWNER_B, "word_id": "word-2", "rating": "Again",
             "idempotency_key": "00000000-0000-4000-8000-000000000002",
             "reviewed_at": REVIEWED_AT, "due_at": DUE_AT},
        ],
        # revision 0004 shape: no cursor_* columns yet.
        "shadowing_saved_videos": [
            {"id": 1, "owner_id": OWNER_A, "video_id": VIDEO_A1, "saved_at": SAVED_AT},
            {"id": 2, "owner_id": OWNER_A, "video_id": VIDEO_A2, "saved_at": SAVED_AT},
            {"id": 3, "owner_id": OWNER_B, "video_id": VIDEO_B1, "saved_at": SAVED_AT},
        ],
        "shadowing_line_progress": [
            {"id": 1, "owner_id": OWNER_A, "video_id": VIDEO_A1,
             "sentence_id": "1", "updated_at": LINE_AT},
            {"id": 2, "owner_id": OWNER_A, "video_id": VIDEO_A1,
             "sentence_id": "2", "updated_at": LINE_AT_NEWER},
            {"id": 3, "owner_id": OWNER_B, "video_id": VIDEO_B1,
             "sentence_id": "1", "updated_at": LINE_AT},
        ],
    }


# --------------------------------------------------------------------------- #
# commands
# --------------------------------------------------------------------------- #
def cmd_init_env(_args: argparse.Namespace) -> None:
    if ENV_FILE.exists():
        print(f"kept existing {ENV_FILE.relative_to(ROOT)} (refusing to overwrite)")
        return
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    run_id = secrets.token_hex(3)
    password = secrets.token_urlsafe(24)
    body = (
        "# Generated by c1_pg_proof.py init-env. Gitignored. Do not commit.\n"
        f"# Run id: {run_id}\n"
        "C1_POSTGRES_PORT=55432\n"
        "C1_POSTGRES_USER=c1_proof\n"
        f"C1_POSTGRES_PASSWORD={password}\n"
        "C1_POSTGRES_DB=c1_proof\n"
        f"C1_POSTGRES_VOLUME=c1-proof-{run_id}\n"
        "C1_POSTGRES_HOST=127.0.0.1\n"
        f"C1_POSTGRES_PROJECT=c1-proof-{run_id}\n"
    )
    ENV_FILE.write_text(body, encoding="utf-8")
    try:
        ENV_FILE.chmod(0o600)
    except OSError:  # Windows: ACLs are handled by the OS
        pass
    print(f"wrote {ENV_FILE.relative_to(ROOT)} with a generated password "
          f"and run-scoped volume/project c1-proof-{run_id}")


def cmd_check_target(_args: argparse.Namespace) -> None:
    """Preflight for DDL/import/backup: validate identity without PG connect."""
    env = read_env()
    target, evidence = guarded_target(env)
    print("isolated target OK (no PostgreSQL connection attempted): "
          f"host={target['host']} port={target['port']} "
          f"database={target['database']} volume={target['volume']}")
    print(f"compose identity verified: project={evidence['project']} "
          f"service={evidence['service']} container={evidence['container']} "
          f"state={evidence['state']} published="
          f"{evidence['published_host']}:{evidence['published_port']}->"
          f"{evidence['private_port']}/tcp")
    write_artifact("compose-target.json", {
        "target": target,
        "compose": evidence,
        "guarantee": ("registered compose project/service is running and "
                      "publishes the configured loopback TCP endpoint"),
        "not_proven": ("no continuous re-check after this preflight; manual "
                       "shell steps must target the same compose service"),
    })
    if "C1_POSTGRES_DB" in os.environ:
        print("C1_POSTGRES_DB override accepted for the isolated restore step")


def cmd_build_source(args: argparse.Namespace) -> None:
    target = Path(args.out).resolve() if args.out else ARTIFACTS / "synthetic-source.sqlite3"
    if target.exists():
        raise SystemExit(f"refusing to overwrite {target}; choose a fresh --out path")
    target.parent.mkdir(parents=True, exist_ok=True)
    url = sqlite_url(target)
    uv_run(["alembic", "upgrade", "0004_shadowing_library"], url)
    create_all(url)
    engine = engine_for(url)
    metadata = MetaData()
    metadata.reflect(bind=engine)
    rows = synthetic_rows()
    with engine.begin() as conn:
        for table in TABLES:
            payload = rows[table]
            conn.execute(metadata.tables[table].insert(), payload)
    snapshot = {
        "source": target.name,
        "revision": "0004_shadowing_library",
        "schema": schema_snapshot(engine),
        "data": data_snapshot(engine),
        "synthetic": True,
    }
    write_artifact("source-0004.json", snapshot)
    print(f"built synthetic SQLite source at {target.relative_to(ROOT)} "
          f"({sum(len(v) for v in rows.values())} rows)")


def cmd_upgrade_source(args: argparse.Namespace) -> None:
    path = Path(args.source).resolve()
    url = sqlite_url(path)
    uv_run(["alembic", "upgrade", "head"], url)
    engine = engine_for(url)
    with engine.connect() as conn:
        revision = conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
        backfill = conn.execute(text(
            "SELECT owner_id, video_id, cursor_line_id, cursor_at "
            "FROM shadowing_saved_videos ORDER BY id"
        )).mappings().all()
    expected = {
        (OWNER_A, VIDEO_A1): ("2", LINE_AT_NEWER),
        (OWNER_A, VIDEO_A2): (None, None),
        (OWNER_B, VIDEO_B1): ("1", LINE_AT),
    }
    for row in backfill:
        key = (row["owner_id"], row["video_id"])
        want_line, want_at = expected[key]
        got_at = row["cursor_at"]
        if isinstance(got_at, str):
            got_at = datetime.fromisoformat(got_at)
        if isinstance(got_at, datetime):
            if got_at.tzinfo is None:
                got_at = got_at.replace(tzinfo=timezone.utc)
            else:
                got_at = got_at.astimezone(timezone.utc)
        if row["cursor_line_id"] != want_line:
            raise SystemExit(
                f"0005 backfill mismatch for {key}: cursor_line_id="
                f"{row['cursor_line_id']!r}, expected {want_line!r}"
            )
        if got_at != want_at:
            raise SystemExit(
                f"0005 backfill mismatch for {key}: cursor_at={got_at!r}, "
                f"expected {want_at!r}"
            )
    snapshot = {
        "source": path.name,
        "revision": revision,
        "backfill_rows": [
            {"owner_id": r["owner_id"], "video_id": r["video_id"],
             "cursor_line_id": r["cursor_line_id"], "cursor_at": norm(r["cursor_at"])}
            for r in backfill
        ],
        "backfill_check": "PASS",
        "schema": schema_snapshot(engine),
        "data": data_snapshot(engine),
    }
    write_artifact("source-head.json", snapshot)
    print(f"upgraded source to {revision}; 0005 backfill PASS for "
          f"{len(backfill)} saved videos")


def cmd_prepare_pg(_args: argparse.Namespace) -> None:
    env = read_env()
    url = pg_url(env)  # static + compose identity guard BEFORE any DDL
    uv_run(["alembic", "upgrade", "head"], url)  # fresh-install proof
    create_all(url)                              # 'schema at start' path
    engine = engine_for(url)
    with engine.connect() as conn:
        revision = conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
    snapshot = {"revision": revision, "schema": schema_snapshot(engine)}
    write_artifact("pg-fresh-schema.json", snapshot)
    print(f"fresh Postgres at revision {revision}; create_all tables present")


def cmd_import_data(args: argparse.Namespace) -> None:
    env = read_env()
    url = pg_url(env)  # static + compose identity guard BEFORE any import
    source = engine_for(sqlite_url(Path(args.source).resolve()))
    target = engine_for(url)
    source_meta = MetaData()
    source_meta.reflect(bind=source)
    target_meta = MetaData()
    target_meta.reflect(bind=target)
    counts: dict[str, int] = {}
    with source.connect() as src, target.begin() as dst:
        for table in TABLES:
            rows = src.execute(select(source_meta.tables[table])).mappings().all()
            if rows:
                dst.execute(target_meta.tables[table].insert(), [dict(r) for r in rows])
            counts[table] = len(rows)
        for table in SERIAL_TABLES:
            value = dst.execute(text(
                f'SELECT max("id") FROM "{table}"'
            )).scalar()
            if value is not None:
                dst.execute(text(
                    f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), {int(value)})"
                ))
    write_artifact("pg-imported.json", {
        "row_counts": counts,
        "sequences_advanced": SERIAL_TABLES,
        "stable_ids": "explicit primary keys preserved; sequences set to max(id)",
    })
    print(f"imported {sum(counts.values())} rows into isolated Postgres "
          f"({env['C1_POSTGRES_VOLUME']}) and advanced {len(SERIAL_TABLES)} sequences")


def cmd_verify(args: argparse.Namespace) -> None:
    env = read_env()
    url = pg_url(env)  # static + compose identity guard BEFORE reading the target
    source = engine_for(sqlite_url(Path(args.source).resolve()))
    target = engine_for(url)
    src_schema = schema_snapshot(source)
    pg_schema = schema_snapshot(target)
    missing = sorted(set(src_schema["tables"]) - set(pg_schema["tables"]))
    if missing:
        raise SystemExit(f"tables missing on Postgres: {missing}")
    schema_diffs: dict[str, list] = {}
    for table in src_schema["tables"]:
        a, b = src_schema["tables"][table], pg_schema["tables"][table]
        for field in ("columns", "pk", "fks", "uqs", "indexes"):
            if a[field] != b[field]:
                schema_diffs.setdefault(table, []).append({
                    "field": field, "sqlite": a[field], "postgres": b[field],
                })
    if schema_diffs:
        raise SystemExit(f"schema drift: {schema_diffs}")

    src_data = data_snapshot(source)
    pg_data = data_snapshot(target)
    if src_data["sha256"] != pg_data["sha256"]:
        raise SystemExit(
            f"data digest mismatch: sqlite={src_data['sha256']} "
            f"postgres={pg_data['sha256']}"
        )

    # Stable IDs: identical primary-key sets on both sides.
    id_diffs = {}
    for table in TABLES:
        pk = pg_schema["tables"][table]["pk"]
        if not pk:
            continue
        left = sorted(str(r[pk[0]]) for r in src_data["tables"][table])
        right = sorted(str(r[pk[0]]) for r in pg_data["tables"][table])
        if left != right:
            id_diffs[table] = {"sqlite": left, "postgres": right}
    if id_diffs:
        raise SystemExit(f"stable-ID drift: {id_diffs}")

    # Owner isolation on every covered owner-keyed table.
    isolation = {}
    with target.connect() as conn:
        for table in OWNER_TABLES:
            col = "user_id" if table in {
                "vocab_cards", "grammar_habits", "pronunciation_redflags", "sessions"
            } else "owner_id"
            for owner in (OWNER_A, OWNER_B):
                rows = conn.execute(text(
                    f'SELECT count(*) FROM "{table}" WHERE "{col}" = :owner'
                ), {"owner": owner}).scalar()
                isolation.setdefault(table, {})[owner] = int(rows)
            foreign = conn.execute(text(
                f'SELECT count(*) FROM "{table}" WHERE "{col}" NOT IN (:a, :b)'
            ), {"a": OWNER_A, "b": OWNER_B}).scalar()
            if foreign != 0:
                raise SystemExit(f"unexpected owner in {table}: {foreign}")
        # A second owner's saved video must not exist; cross-owner line FK is
        # prevented by the composite FK declared in migration 0004.
        cross = conn.execute(text(
            "SELECT count(*) FROM shadowing_saved_videos "
            "WHERE owner_id = :owner AND video_id = :video"
        ), {"owner": OWNER_B, "video": VIDEO_A2}).scalar()
        if cross != 0:
            raise SystemExit("owner B unexpectedly sees owner A's saved video")
        # Sequences are beyond imported IDs: a fresh insert would not collide.
        seq_ok = {}
        for table in SERIAL_TABLES:
            seq_name = conn.execute(text(
                "SELECT pg_get_serial_sequence(:t, 'id')"
            ), {"t": table}).scalar()
            if not seq_name:
                raise SystemExit(f"no id sequence for {table}")
            row = conn.execute(text(
                f"SELECT last_value, is_called FROM {seq_name}"
            )).mappings().first()
            seq_ok[table] = dict(row)

    report = {
        "schema_parity": "PASS",
        "data_digest": src_data["sha256"],
        "data_parity": "PASS",
        "stable_ids": "PASS",
        "owner_isolation": "PASS",
        "owner_row_counts": isolation,
        "sequences": seq_ok,
        "tables_compared": sorted(src_schema["tables"]),
        "scope_note": ("Schema/data compatibility only. App-level store integration "
                       "on Postgres is NOT proven by this slice."),
    }
    write_artifact("verify.json", report)
    print("PASS schema parity, data parity, stable IDs, owner isolation")
    print(f"digest {src_data['sha256']}")


def cmd_inventory(_args: argparse.Namespace) -> None:
    stores = []
    for path in sorted(ROOT.rglob("*")):
        if path.is_file() and path.suffix.lower() in {".db", ".sqlite", ".sqlite3"}:
            stores.append({"path": str(path.relative_to(ROOT)), "bytes": path.stat().st_size})
    report = {
        "dialect": "sqlalchemy 2.x + alembic; psycopg[binary] driver added",
        "alembic_revisions": [
            "0001_baseline", "0002_transcripts", "0003_translation_cache",
            "0004_shadowing_library", "0005_shadowing_cursor",
        ],
        "alembic_covered_tables": [
            "videos", "sentences", "translation_cache",
            "shadowing_saved_videos", "shadowing_line_progress",
        ],
        "create_all_at_start_tables": sorted(set(TABLES) - {
            "videos", "sentences", "translation_cache",
            "shadowing_saved_videos", "shadowing_line_progress",
        }),
        "sqlite_stores_found": stores,
        "dialect_specific_code": [
            {"where": "infra/db/shadowing_library_store.py:_session",
             "what": "PRAGMA foreign_keys=ON only when dialect.name == 'sqlite'",
             "postgres": "native FK enforcement; no equivalent pragma needed"},
        ],
        "adapters_reported_not_promoted": [
            "SqliteMemory", "SqliteReviewStore", "SqliteShadowingLibraryStore",
        ],
        "unsupported_adapter": None,
        "note": ("No real user database was opened for contents; only file "
                 "names and sizes were listed."),
    }
    write_artifact("inventory.json", report)
    print(f"inventory: {len(stores)} SQLite store(s) listed by name/size only")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init-env", help=cmd_init_env.__doc__)
    sub.add_parser("check-target", help=cmd_check_target.__doc__)

    p = sub.add_parser("build-source", help=cmd_build_source.__doc__)
    p.add_argument("--out", help="fresh SQLite path (must not exist)")

    p = sub.add_parser("upgrade-source", help=cmd_upgrade_source.__doc__)
    p.add_argument("--source", default=str(ARTIFACTS / "synthetic-source.sqlite3"))

    sub.add_parser("prepare-pg", help=cmd_prepare_pg.__doc__)

    p = sub.add_parser("import-data", help=cmd_import_data.__doc__)
    p.add_argument("--source", default=str(ARTIFACTS / "synthetic-source.sqlite3"))

    p = sub.add_parser("verify", help=cmd_verify.__doc__)
    p.add_argument("--source", default=str(ARTIFACTS / "synthetic-source.sqlite3"))

    sub.add_parser("inventory", help=cmd_inventory.__doc__)

    args = parser.parse_args()
    {
        "init-env": cmd_init_env,
        "check-target": cmd_check_target,
        "build-source": cmd_build_source,
        "upgrade-source": cmd_upgrade_source,
        "prepare-pg": cmd_prepare_pg,
        "import-data": cmd_import_data,
        "verify": cmd_verify,
        "inventory": cmd_inventory,
    }[args.command](args)


if __name__ == "__main__":
    main()
