# C1 #91 — isolated PostgreSQL proof (Layer 1)

**Status: proof only.** This slice proves that the existing SQLAlchemy/Alembic
schema and a synthetic, owner-scoped dataset survive an isolated PostgreSQL
round trip in Docker on WSL. It does **not** migrate the running store, does not
open any real user database for contents, does not deploy anything, and does not
start the Voice Executor. **C1 is not PASS** by this document.

Reference: `tasks/c1-plan.md` §1 (the GitHub issue #91 fetch returned 404 here,
so the plan is the working reference). Owner approved C0 and delegated this
slice; planner/architecture/acceptance gates remain separate.

Layer-2 review fixes (F1–F4) are described in §3; this file is the executable
source of truth for the commands.

---

## 1. Safe exact steps (repeatable, isolated)

Two shells, **both from the repository root**:

- **Windows PowerShell** at `E:\idea\english-learning\c1-postgres` for the
  `uv`-driven Python steps. `uv --directory apps/backend` runs Python with
  cwd = `apps/backend`, so every script path below is **`../../deploy/...`**.
  The older `deploy/...` (and even `../deploy/...`) forms fail — that was the
  F3 finding; the script docstring is corrected to match.
- **WSL bash** at the same root mounted as
  `/mnt/e/idea/english-learning/c1-postgres` (or the scratch copy used for an
  independent run) for Docker steps. From PowerShell prefix them with
  `wsl.exe -- <command>`.

This run deliberately uses **fresh isolated values** — project
`c1-91-l2fix-9f3c`, host port `55436`, volume `c1-91-l2fix-9f3c`, user
`c1_l2fix`, DB `c1_l2fix_db`, restore DB `c1_l2fix_restore`. It does **not**
reuse the earlier proof's project `c1-postgres-proof`, port `55432`, volume
`c1-proof-5060e5`, or its container/credentials. Nothing touches demo ports
`5252/8028/8118`, the root `docker-compose.yml`, the SQLite default, or the
pre-existing Docker volume `59154424…`.

### 1a. PowerShell — generate credentials and build the synthetic source

```powershell
# 0) Preconditions (already verified on this host)
uv --version                       # 0.11.9
uv lock --check                    # Resolved 134 packages
docker version --format '{{.Server.Version}}'   # 29.9.1
docker compose version             # v5.6.0

# 1) Generate gitignored runtime credentials (refuses to overwrite). The
#    password is random and is never printed. Then pick a FRESH run-scoped
#    port, volume, user and DB by editing the generated file (synthetic only).
uv --directory apps/backend run --frozen python `
  ../../deploy/c1-postgres/scripts/c1_pg_proof.py init-env
# -> deploy/c1-postgres/.env  (never commit; this run: port 55436,
#    volume c1-91-l2fix-9f3c, user c1_l2fix, db c1_l2fix_db, host 127.0.0.1)

# 2) Guard preflight: validate the target with NO connection. Run this before
#    any DDL, import or manual backup command. Unsafe inherited overrides
#    (e.g. $env:C1_POSTGRES_HOST) are refused; only C1_POSTGRES_DB may be set.
uv --directory apps/backend run --frozen python `
  ../../deploy/c1-postgres/scripts/c1_pg_proof.py check-target

# 3) Inventory SQLite stores by NAME/SIZE ONLY — no real DB contents are read.
uv --directory apps/backend run --frozen python `
  ../../deploy/c1-postgres/scripts/c1_pg_proof.py inventory

# 4) Build synthetic source at revision 0004, then upgrade a copy to head.
uv --directory apps/backend run --frozen python `
  ../../deploy/c1-postgres/scripts/c1_pg_proof.py build-source
uv --directory apps/backend run --frozen python `
  ../../deploy/c1-postgres/scripts/c1_pg_proof.py upgrade-source
```

### 1b. WSL bash — fresh isolated Postgres start

```sh
cd /mnt/e/idea/english-learning/c1-postgres   # or the scratch copy root
docker compose -f deploy/c1-postgres/compose.yaml \
  --env-file deploy/c1-postgres/.env \
  --project-name c1-91-l2fix-9f3c --profile c1-postgres up -d --wait
```

### 1c. PowerShell — fresh-install schema, import, parity

```powershell
uv --directory apps/backend run --frozen python `
  ../../deploy/c1-postgres/scripts/c1_pg_proof.py prepare-pg
uv --directory apps/backend run --frozen python `
  ../../deploy/c1-postgres/scripts/c1_pg_proof.py import-data
uv --directory apps/backend run --frozen python `
  ../../deploy/c1-postgres/scripts/c1_pg_proof.py verify
```

### 1d. WSL bash — durable restart (NO `-v`), then re-verify

```sh
docker compose -f deploy/c1-postgres/compose.yaml \
  --env-file deploy/c1-postgres/.env \
  --project-name c1-91-l2fix-9f3c --profile c1-postgres down
docker compose -f deploy/c1-postgres/compose.yaml \
  --env-file deploy/c1-postgres/.env \
  --project-name c1-91-l2fix-9f3c --profile c1-postgres up -d --wait
```

```powershell
uv --directory apps/backend run --frozen python `
  ../../deploy/c1-postgres/scripts/c1_pg_proof.py verify
```

### 1e. WSL bash — dump, isolated restore into a second DB in the SAME container

```sh
set -a; . deploy/c1-postgres/.env; set +a   # synthetic .env, never committed
docker exec -e PGPASSWORD="$C1_POSTGRES_PASSWORD" c1-91-l2fix-9f3c-postgres-1 \
  pg_dump -U "$C1_POSTGRES_USER" -d "$C1_POSTGRES_DB" -Fc -f /tmp/c1-91-l2fix.dump
docker cp c1-91-l2fix-9f3c-postgres-1:/tmp/c1-91-l2fix.dump \
  deploy/c1-postgres/artifacts/proof.dump
docker exec -e PGPASSWORD="$C1_POSTGRES_PASSWORD" c1-91-l2fix-9f3c-postgres-1 \
  psql -U "$C1_POSTGRES_USER" -d "$C1_POSTGRES_DB" \
  -c "CREATE DATABASE c1_l2fix_restore;"
docker exec -e PGPASSWORD="$C1_POSTGRES_PASSWORD" c1-91-l2fix-9f3c-postgres-1 \
  pg_restore -U "$C1_POSTGRES_USER" -d c1_l2fix_restore /tmp/c1-91-l2fix.dump
```

### 1f. PowerShell — verify the restored DB, then drop only the throwaway DB

```powershell
$env:C1_POSTGRES_DB = "c1_l2fix_restore"   # the ONE supported override
uv --directory apps/backend run --frozen python `
  ../../deploy/c1-postgres/scripts/c1_pg_proof.py check-target
uv --directory apps/backend run --frozen python `
  ../../deploy/c1-postgres/scripts/c1_pg_proof.py verify
Remove-Item Env:C1_POSTGRES_DB
```

```sh
docker exec -e PGPASSWORD="$C1_POSTGRES_PASSWORD" c1-91-l2fix-9f3c-postgres-1 \
  psql -U "$C1_POSTGRES_USER" -d postgres \
  -c "DROP DATABASE IF EXISTS c1_l2fix_restore;"
```

### 1g. `python -O` negative check (F2)

With a tampered copy of the synthetic source (`sentences.id=1` changed), the
fixed script must fail and must not print PASS, even with `assert` stripped:

```powershell
python -c "import shutil,sqlite3; s='deploy/c1-postgres/artifacts/synthetic-source.sqlite3'; t='deploy/c1-postgres/artifacts/synthetic-source-mismatch.sqlite3'; shutil.copyfile(s,t); c=sqlite3.connect(t); c.execute('UPDATE sentences SET en=? WHERE id=1',('TAMPERED',)); c.commit(); c.close()"
uv --directory apps/backend run --frozen python -O `
  ../../deploy/c1-postgres/scripts/c1_pg_proof.py verify `
  --source ../../deploy/c1-postgres/artifacts/synthetic-source-mismatch.sqlite3
# exit 1: "data digest mismatch: sqlite=d33ca97a… postgres=3978afb5…"; no PASS
```

The unpatched `6967e82` script under the same `python -O` call prints
`PASS … digest d33ca97a…` (exit 0) — that is the defect that was closed.

### 1h. Cleanup

```sh
docker compose -f deploy/c1-postgres/compose.yaml \
  --env-file deploy/c1-postgres/.env \
  --project-name c1-91-l2fix-9f3c --profile c1-postgres down   # no -v
```

---

## 2. Exact configuration

| Item | Value |
|------|-------|
| Compose file | `deploy/c1-postgres/compose.yaml` (opt-in `profiles: ["c1-postgres"]`) |
| Project name | `c1-91-l2fix-9f3c` (passed with `--project-name`; fresh per run) |
| Image | `postgres:17.12-bookworm@sha256:1eff563f6c868b9b433566e9f3cf6e5c79fbd3b95bf70ec7277d376cdbfc50d7` |
| Digest source | Registry manifest index from `docker buildx imagetools inspect postgres:17.12-bookworm` (`Digest: sha256:1eff563f…`). This is **not** a locally assigned image ID; it was verified against the repository. |
| Platform manifest (amd64) | `sha256:c7a16500f728a9c09731e772f228ee7a29615585e8019772f05b620522f62d03` (from the same inspection) |
| Host binding | `127.0.0.1:55436:5432` (loopback only, non-default port) |
| Named volume | `c1-91-l2fix-9f3c` (fresh per run; default fallback `c1-postgres-proof-data`) |
| Restart policy | `restart: "no"` (proof instance, not a daemon) |
| Healthcheck | `pg_isready -U $$POSTGRES_USER -d $$POSTGRES_DB -h 127.0.0.1`, 3s/5s/30 retries, 10s start period |
| Credentials | generated into gitignored `deploy/c1-postgres/.env`; absent from Git and from this document |
| Driver | `psycopg[binary]>=3.2` added to `apps/backend/pyproject.toml`; lockfile updated |
| Root stack | unchanged — `docker-compose.yml` still `sqlite:////app/data/english_learning.db` |

Digest verification run in WSL (read-only registry queries + one throwaway
container, removed immediately):

```sh
docker buildx imagetools inspect postgres:17.12-bookworm        # Digest: sha256:1eff563f…
docker manifest inspect postgres:17.12-bookworm@sha256:1eff563f… | head
docker run --rm --name c1-91-l2fix-image-check \
  postgres:17.12-bookworm@sha256:1eff563f… postgres --version
# postgres (PostgreSQL) 17.12 (Debian 17.12-1.pgdg12+1)
```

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
  checked explicitly for all 3 saved videos (newest line per owner+video wins;
  a video with no lines stays `NULL`).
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
  `c1_l2fix_restore` database in the same container produced the identical
  digest; the throwaway DB was then dropped.
- **F1 — isolated targeting enforced (L2):** `read_env()` refuses every inherited
  override except `C1_POSTGRES_DB`; `enforce_isolated_target()` additionally
  requires a loopback host, a non-default port (not `5432`), a safe DB name and a
  named volume. It runs before any DDL/import/verify (`pg_url()`), and
  `check-target` exposes the same no-connect preflight for manual backup steps.
  Demonstrated: inherited `C1_POSTGRES_HOST` rejected (exit 1); `.env` host
  `192.168.1.50` and port `5432` rejected with **no connection attempt**; the
  documented `C1_POSTGRES_DB=c1_l2fix_restore` override still verified PASS.
- **F2 — explicit failures (L2):** all 10 evidence `assert`s were replaced with
  `raise SystemExit(...)`. Under `python -O`, tampered evidence exits 1 with a
  digest-mismatch message and **no PASS**; matching evidence still prints PASS.
- **F3 — executable commands (L2):** all script paths are `../../deploy/...`
  from the repo root, matching uv's `apps/backend` cwd; commands above were
  executed from the documented working directory.
- **F4 — deterministic image (L2):** Compose pins the registry manifest digest,
  not a mutable tag or a local image ID; the pinned reference was resolved and
  run in WSL.
- **Adapter inventory:** the only SQLite-specific branch found is
  `shadowing_library_store.py:_session` (`PRAGMA foreign_keys=ON` guarded by
  `dialect.name == "sqlite"`); Postgres enforces FKs natively. `SqliteMemory`,
  `SqliteReviewStore` and `SqliteShadowingLibraryStore` are SQLAlchemy-generic
  but are **reported, not promoted** — full adapter behaviour on Postgres is
  not claimed by this slice. No unsupported adapter was found for the covered
  tables. SQLite stores are listed by name/size only; contents were not read.

---

## 4. Limits — explicitly not proven here

- App-level store integration, API behaviour, auth, and Voice on Postgres.
- Any real user database, real learner data, or raw audio.
- Cutover, backup policy, retention decisions, production deployment, release.
- Concurrent-write/race behaviour beyond the synthetic single-run import.
- The GitHub issue #91 text (fetch 404); the plan section was used instead.
- The target guard validates connection *identity*, not live container state; a
  manual `pg_dump`/`pg_restore` is shell-driven and relies on the `check-target`
  preflight plus sourcing the same gitignored `.env`.
- Pinned digest is verified against the registry now; no continuous re-verification
  or vulnerability scanning is part of this proof.

---

## 5. Rollback / safe state

- **Back to baseline:** `docker compose -f deploy/c1-postgres/compose.yaml
  --env-file deploy/c1-postgres/.env --project-name c1-91-l2fix-9f3c
  --profile c1-postgres down` — stops and removes only this proof container/
  network; the named volume is kept. The root stack and SQLite default never
  changed, so no application rollback is needed.
- **Full teardown is deliberately NOT performed.** Deleting the named volume,
  recursive cleanup, and the pre-existing anonymous volume are out of scope and
  require an explicit owner decision. `deploy/c1-postgres/.env` and
  `artifacts/` stay local and gitignored.
- Working tree after this slice: container `c1-91-l2fix-9f3c-postgres-1`
  removed via `down` (no `-v`); fresh volume `c1-91-l2fix-9f3c` retained;
  restore DB dropped; proof DB `c1_l2fix_db` left populated with synthetic data.
  The earlier proof container `c1-postgres-proof-postgres-1` remained healthy on
  `127.0.0.1:55432` throughout and was never queried or mutated.

---

## 6. Evidence SHA-256

Verification gate: `make check` **PASS** — turbo `check` 4/4 tasks (128 web
tests, build, lint warnings only), `uv lock --check` OK (134 packages), backend
`pytest` 376 passed.

Committed source (explicit paths only; hashes after the Layer-2 fixes):

```
212fc6bb15a1c68f42293055bc3c6b157ad901a05334b9ae532590591ebf70e5  .gitignore
043e83922a51bfc83fb99a56958c580937b529287e695e84b6d8bd1d0606ca00  apps/backend/pyproject.toml
123b4a7c41844471745b6760dba98e71d7c613ba824687097252e6c41324d122  uv.lock
e6da3dc7819e1683f66d85dff7ed9e3fa3bd9add4f1ba67ad4c68f68d95b88df  deploy/c1-postgres/compose.yaml
39dfb80aad21971b70f662ef32cfdb038e8435dc4277363f5c3261bf51a68cb1  deploy/c1-postgres/.env.example
9aedaf19435f3fd9d594abfe60c764be4dd3e15ec23689445302ea4d894fd65e  deploy/c1-postgres/scripts/c1_pg_proof.py
```

Local artifacts from the fresh isolated run (gitignored; reproducible with §1):

```
d2299a2291b50fb3d465bd7901d4f8b6a66787d16eef574ab2f3f5f8dc6798b4  artifacts/proof.dump
cd00e9efa2df11699ba65691c92fa3a39d794425875455e9c062f64c0ba290af  artifacts/verify-initial.json
cd00e9efa2df11699ba65691c92fa3a39d794425875455e9c062f64c0ba290af  artifacts/verify-restart.json
cd00e9efa2df11699ba65691c92fa3a39d794425875455e9c062f64c0ba290af  artifacts/verify-restore.json
cd00e9efa2df11699ba65691c92fa3a39d794425875455e9c062f64c0ba290af  artifacts/verify.json
9400a8f11680d1a0827780710b1efc901b21766953b4b678600c61fa7b09cb33  artifacts/source-head.json
d151a2a3dbb50eac59d0cbc69b51881fad4bf9e00909621240619d97fc734f86  artifacts/source-0004.json
8494766b9b174487e7460b7e898799109e0339839ea4352d80b6543a06d73f81  artifacts/inventory.json
```

The `verify-*.json` files are byte-identical to each other (and to the earlier
worker's `cd00e9ef…` artifact) because the digest, schema, owner counts and
sequence state were unchanged after restart and after restore.

---

## 7. Handoff

**Safe exact steps:** §1 is the complete, copy-pasteable sequence. Run the
`uv` commands in PowerShell and the Docker commands in WSL, both from the repo
root. Never point `C1_POSTGRES_HOST/PORT` at a shared or production instance;
the script now refuses to do so. Never replace the generated `.env` with real
credentials, and always run `check-target` before a manual backup command.

**Technical findings:** §3 and §4. The schema/data proof passes; broader store
migration and Voice Executor remain gated and unauthorized. C1 is not marked
PASS, nothing was published, merged or closed.
