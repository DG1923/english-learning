# C1 #91 — isolated PostgreSQL proof (Layer 1)

**Status: proof only.** This slice proves that the existing SQLAlchemy/Alembic
schema and a synthetic, owner-scoped dataset survive an isolated PostgreSQL
round trip in Docker on WSL. It does **not** migrate the running store, does not
open any real user database for contents, does not deploy anything, and does not
start the Voice Executor. **C1 is not PASS** by this document.

Reference: `tasks/c1-plan.md` §1 (the GitHub issue #91 fetch returned 404 here,
so the plan is the working reference). Owner approved C0 and delegated this
slice; planner/architecture/acceptance gates remain separate.

---

## 1. Safe exact steps (repeatable, isolated)

Run all Docker commands **in WSL**, from the repo root. Windows PowerShell
invokes them as `wsl.exe -- <command>`. All paths below are WSL paths
(`E:\...` → `/mnt/e/...`). Nothing here touches demo ports `5252/8028/8118`,
the root `docker-compose.yml`, the SQLite default, or the pre-existing Docker
volume `59154424…`.

```sh
# 0) Preconditions (already verified on this host)
uv --version                       # 0.11.9
uv lock --check                    # Resolved 134 packages
docker version --format '{{.Server.Version}}'   # 29.9.1
docker compose version             # v5.6.0

# 1) Generate gitignored runtime credentials (refuses to overwrite)
uv --directory apps/backend run --frozen python \
  deploy/c1-postgres/scripts/c1_pg_proof.py init-env
# -> deploy/c1-postgres/.env (never commit; random password, run-scoped volume)

# 2) Inventory SQLite stores by NAME/SIZE ONLY — no real DB contents are read
uv --directory apps/backend run --frozen python \
  deploy/c1-postgres/scripts/c1_pg_proof.py inventory

# 3) Build synthetic source at revision 0004, then upgrade a copy to head
uv --directory apps/backend run --frozen python \
  deploy/c1-postgres/scripts/c1_pg_proof.py build-source
uv --directory apps/backend run --frozen python \
  deploy/c1-postgres/scripts/c1_pg_proof.py upgrade-source

# 4) Fresh Postgres start (opt-in profile only, loopback, named volume)
docker compose -f deploy/c1-postgres/compose.yaml \
  --env-file deploy/c1-postgres/.env \
  --profile c1-postgres up -d --wait

# 5) Fresh-install schema proof + import + parity verification
uv --directory apps/backend run --frozen python \
  deploy/c1-postgres/scripts/c1_pg_proof.py prepare-pg
uv --directory apps/backend run --frozen python \
  deploy/c1-postgres/scripts/c1_pg_proof.py import-data
uv --directory apps/backend run --frozen python \
  deploy/c1-postgres/scripts/c1_pg_proof.py verify

# 6) Durable restart (NO -v: the named volume is kept), then re-verify
docker compose -f deploy/c1-postgres/compose.yaml \
  --env-file deploy/c1-postgres/.env \
  --profile c1-postgres down
docker compose -f deploy/c1-postgres/compose.yaml \
  --env-file deploy/c1-postgres/.env \
  --profile c1-postgres up -d --wait
uv --directory apps/backend run --frozen python \
  deploy/c1-postgres/scripts/c1_pg_proof.py verify

# 7) Dump, isolated restore into a second database in the SAME container, verify
docker exec -e PGPASSWORD="$C1_POSTGRES_PASSWORD" c1-postgres-proof-postgres-1 \
  pg_dump -U "$C1_POSTGRES_USER" -d "$C1_POSTGRES_DB" -Fc -f /tmp/c1-proof.dump
docker cp c1-postgres-proof-postgres-1:/tmp/c1-proof.dump \
  deploy/c1-postgres/artifacts/proof.dump
docker exec -e PGPASSWORD="$C1_POSTGRES_PASSWORD" c1-postgres-proof-postgres-1 \
  psql -U "$C1_POSTGRES_USER" -d "$C1_POSTGRES_DB" -c "CREATE DATABASE c1_proof_restore;"
docker exec -e PGPASSWORD="$C1_POSTGRES_PASSWORD" c1-postgres-proof-postgres-1 \
  pg_restore -U "$C1_POSTGRES_USER" -d c1_proof_restore /tmp/c1-proof.dump
C1_POSTGRES_DB=c1_proof_restore \
  uv --directory apps/backend run --frozen python \
  deploy/c1-postgres/scripts/c1_pg_proof.py verify
# Drop only the throwaway RESTORE database (not the volume, not the proof DB):
docker exec -e PGPASSWORD="$C1_POSTGRES_PASSWORD" c1-postgres-proof-postgres-1 \
  psql -U "$C1_POSTGRES_USER" -d postgres -c "DROP DATABASE IF EXISTS c1_proof_restore;"
```

`init-env` generates the password and a run-scoped volume name. This run used
volume `c1-proof-5060e5`; a re-run generates a fresh name, so every run starts
from an empty volume. Env values used here: port `55432`, user/db `c1_proof`,
host `127.0.0.1`.

---

## 2. Exact configuration

| Item | Value |
|------|-------|
| Compose file | `deploy/c1-postgres/compose.yaml` (opt-in `profiles: ["c1-postgres"]`) |
| Project name | `c1-postgres-proof` |
| Image | `postgres:17.12-bookworm` (pinned patch tag, never `latest`) |
| Image digest (observed) | `sha256:1eff563f6c868b9b433566e9f3cf6e5c79fbd3b95bf70ec7277d376cdbfc50d7` |
| Host binding | `127.0.0.1:55432:5432` (loopback only, non-default port) |
| Named volume | `c1-proof-5060e5` (generated; default fallback `c1-postgres-proof-data`) |
| Restart policy | `restart: "no"` (proof instance, not a daemon) |
| Healthcheck | `pg_isready -U $$POSTGRES_USER -d $$POSTGRES_DB -h 127.0.0.1`, 3s/5s/30 retries, 10s start period |
| Credentials | generated into gitignored `deploy/c1-postgres/.env`; absent from Git and from this document |
| Driver | `psycopg[binary]>=3.2` added to `apps/backend/pyproject.toml`; lockfile updated |
| Root stack | unchanged — `docker-compose.yml` still `sqlite:////app/data/english_learning.db` |

The Compose profile is the only new service. With no `--profile`, Compose sees
no services, so the existing stack, defaults, and demo ports are untouched.

---

## 3. Technical findings (what was actually proven)

- **Fresh install:** Alembic `0001…0005` applied to an empty Postgres, then the
  app's `init_db_schema()` / `Base.metadata.create_all()` "schema at start" path
  created the remaining tables. Both paths are required: Alembic alone covers
  only `videos`, `sentences`, `translation_cache`, `shadowing_saved_videos`,
  `shadowing_line_progress`.
- **Upgrade from a copy:** synthetic SQLite was built at `0004_shadowing_library`,
  then upgraded to `0005_shadowing_cursor`. The additive cursor backfill was
  asserted for all 3 saved videos (newest line per owner+video wins; a video
  with no lines stays `NULL`).
- **Parity:** table/column/nullable/PK/FK/unique/non-unique-index sets match
  across SQLite and Postgres; canonical row digest matches at
  `3978afb51785d0740ce97a5aba86782a9be844400862cb4a256e5c88686379fd`
  (32 synthetic rows across 14 covered tables). Dialect-only differences
  normalized for the digest: datetime string separator, `BOOLEAN` vs `0/1`, and
  Postgres' physical indexes backing UNIQUE constraints.
- **Stable IDs:** every explicit primary key was preserved on import; all 8
  serial sequences were advanced with `setval` so new inserts will not collide.
- **Owner isolation:** per-owner row counts are identical on both sides, no row
  carries a foreign owner, and owner B cannot see owner A's saved video. The
  composite FK declared in `0004` is present on Postgres.
- **Durable restart:** `compose down` (no `-v`) + `up --wait` on the same named
  volume reproduced the identical digest.
- **Dump / isolated restore:** custom-format `pg_dump` restored into a separate
  `c1_proof_restore` database in the same container produced the identical
  digest; the throwaway DB was then dropped.
- **Adapter inventory:** the only SQLite-specific branch found is
  `shadowing_library_store.py:_session` (`PRAGMA foreign_keys=ON` guarded by
  `dialect.name == "sqlite"`); Postgres enforces FKs natively. `SqliteMemory`,
  `SqliteReviewStore` and `SqliteShadowingLibraryStore` are SQLAlchemy-generic
  but are **reported, not promoted** — full adapter behaviour on Postgres is
  not claimed by this slice. No unsupported adapter was found for the covered
  tables. One SQLite store was listed by name/size only; its contents were not
  read.

---

## 4. Limits — explicitly not proven here

- App-level store integration, API behaviour, auth, and Voice on Postgres.
- Any real user database, real learner data, or raw audio.
- Cutover, backup policy, retention decisions, production deployment, release.
- Concurrent-write/race behaviour beyond the synthetic single-run import.
- The GitHub issue #91 text (fetch 404); the plan section was used instead.

---

## 5. Rollback / safe state

- **Back to baseline:** `docker compose -f deploy/c1-postgres/compose.yaml
  --env-file deploy/c1-postgres/.env --profile c1-postgres down` — stops and
  removes only this proof container/network; the named volume is kept.
  The root stack and SQLite default never changed, so no application rollback
  is needed.
- **Full teardown is deliberately NOT performed.** Deleting the named volume,
  recursive cleanup, and the pre-existing anonymous volume are out of scope and
  require an explicit owner decision. `deploy/c1-postgres/.env` and
  `artifacts/` stay local and gitignored.
- Working tree after this slice: container `c1-postgres-proof-postgres-1`
  running (healthy) on `127.0.0.1:55432`; proof DB `c1_proof` populated with
  synthetic data; restore DB dropped; run-scoped volume retained.

---

## 6. Evidence SHA-256

Verification gate: `make check` **PASS** — turbo `check` 4/4 tasks (128 web
tests, build, lint warnings only), `uv lock --check` OK, backend `pytest`
376 passed. This required `make setup` first because `turbo` was not installed
in this worktree.

Committed source (committed paths only):

```
212fc6bb15a1c68f42293055bc3c6b157ad901a05334b9ae532590591ebf70e5  .gitignore
043e83922a51bfc83fb99a56958c580937b529287e695e84b6d8bd1d0606ca00  apps/backend/pyproject.toml
123b4a7c41844471745b6760dba98e71d7c613ba824687097252e6c41324d122  uv.lock
609199e2edb18afe752756fff820e88b288ee89c4dc6610b32ce95a55f069904  deploy/c1-postgres/compose.yaml
39dfb80aad21971b70f662ef32cfdb038e8435dc4277363f5c3261bf51a68cb1  deploy/c1-postgres/.env.example
3435ee9ef7cceab79cced68cdfdaf3b68618a6c0f8a91088d4e5491f8f234121  deploy/c1-postgres/scripts/c1_pg_proof.py
```

Local artifacts (gitignored; reproducible with the steps in §1):

```
5a4ff8e875fc033a44513c655e12f06961c1a7e362a878abe9a5c9caaff26bc8  artifacts/proof.dump
cd00e9efa2df11699ba65691c92fa3a39d794425875455e9c062f64c0ba290af  artifacts/verify-initial.json
cd00e9efa2df11699ba65691c92fa3a39d794425875455e9c062f64c0ba290af  artifacts/verify-restart.json
cd00e9efa2df11699ba65691c92fa3a39d794425875455e9c062f64c0ba290af  artifacts/verify-restore.json
9400a8f11680d1a0827780710b1efc901b21766953b4b678600c61fa7b09cb33  artifacts/source-head.json
f8fe3f30a8037eeaa1ebd9f0cd0e0f198d9267cd226b8712299985cb1fdbd5a8  artifacts/inventory.json
```

The three `verify-*.json` files are byte-identical because the digest, schema,
owner counts and sequence state were unchanged after restart and after restore.

---

## 7. Handoff

**Safe exact steps:** §1 is the complete, copy-pasteable sequence. Run it only
in the isolated `voice-91` worktree on this WSL host; never point
`C1_POSTGRES_HOST/PORT` at a shared or production instance and never replace
the generated `.env` with real credentials.

**Technical findings:** §3 and §4. The schema/data proof passes; broader store
migration and Voice Executor remain gated and unauthorized. C1 is not marked
PASS, nothing was published, merged or closed.
