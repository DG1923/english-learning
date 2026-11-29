# S95 `#95` — Local account identity: migration and API contract (docs only)

**Status:** `CONTRACT_DRAFT__IMPLEMENTATION_READY__EXECUTOR_NOT_AUTHORIZED` · branch `voice-95` · 2026-11-29.
**Base:** `f298bfd7c6fc0fb0df8e203385e28ce83dd19351` (merged PostgreSQL proof, `#94`).
**Owner issue:** [`#95` — Dev Task C1, local account identity and PostgreSQL migration contract](https://github.com/DG1923/english-learning/issues/95).
**Scope:** one Alembic revision (`0006_local_account_identity`) plus the HTTP contract and the synthetic PostgreSQL assertions that a later Executor must satisfy.

> [!IMPORTANT]
> This is a **planning/contract artifact only**. It adds no migration file, no production code,
> no real provider secret, no learner data, no public registration switch, no store cutover and
> no deployment. It grants no Gate A/T/R/P/Architecture/E/V PASS. **Codex owns the UI** port from
> Stitch; this document defines only the server boundary that UI must call. No PR or merge.

**Gate labels:** `GATE_A_SPEC_DRAFT` · `GATE_T_PENDING` · `GATE_R_PENDING` · `GATE_P_PENDING` · `ARCHITECTURE_ADR_DRAFT__OWNER_APPROVAL_REQUIRED` · `GATE_E_NOT_AUTHORIZED` · `GATE_V_NOT_RUN`.

---

## 1. Grounding — facts this contract consumes, not re-decides

| Merged fact | Evidence | What it fixes for `#95` |
|---|---|---|
| Verified OIDC owner model | `4da3dffa2183bfec9a307c3722ed96aea43d51ae` (`#77`); [`s72-shared-identity-implementation.md`](s72-shared-identity-implementation.md) | Server owner is `Principal(owner_id, issuer, subject)`; `owner_id = "own_" + secrets.token_hex(16)`; `(issuer, subject) → own_<hex>` is created once and never reassigned via `UNIQUE(issuer, subject)`; downstream uses only `get_current_owner_id`; opaque server-side sessions with SHA-256 token digests; single-use login/rotate/revoke are atomic conditional writes. |
| Owner-scoped review linkage | `2897872` (`#78`), `8345ef45…` (`#79`), [`s04-review.md`](s04-review.md) | `review_receipts(owner_id VARCHAR(128), idempotency_key VARCHAR(36))` with `UNIQUE(owner_id, idempotency_key)`; idempotency scope is `(verified_owner, idempotency_key)`; cross-owner read is a non-disclosing `404`. |
| Owner-scoped shadowing linkage | `0004_shadowing_library`, `0005_shadowing_cursor` | `shadowing_saved_videos(owner_id VARCHAR(128), video_id VARCHAR(11))` `UNIQUE(owner_id, video_id)`; `shadowing_line_progress(owner_id, video_id, sentence_id)` `UNIQUE(owner_id, video_id, sentence_id)` with **non-deferrable** composite FK `fk_shadowing_line_saved_video → shadowing_saved_videos(owner_id, video_id)` `ON DELETE CASCADE`. |
| Voice linkage | `47f1fde` (`#75`), [`s01-voice-session-turn-contract.V1.md`](s01-voice-session-turn-contract.V1.md) | Voice has **no persisted owner table yet**; its event envelope carries the same server-owned `owner_id`; `session_id`/`turn_id` are server-minted and caller-supplied `user_id`/`owner`/`subject`/`account_id`/`room` are rejected `422`. A future Voice table MUST use the same `owner_id` key, not a new one. |
| PostgreSQL proof | `f298bfd7c6fc0fb0df8e203385e28ce83dd19351` (`#94`); [`deploy/c1-postgres/README.md`](../../deploy/c1-postgres/README.md) | Isolated `postgres:17.12-bookworm@sha256:1eff563f…`, loopback-only non-default port, registered Compose identity check **before any SQL**, `0001…0005` fresh install + `0004→0005` upgrade, stable explicit IDs + sequence `setval`, parity/owner-isolation/durable-restart/dump-restore digests, `raise SystemExit` (not `assert`) so `python -O` cannot print a false PASS. **App-level store integration and concurrent writes were explicitly not proven** — that is what §10 adds. |

**Invariants inherited, never re-opened:** no caller-supplied owner identity; no anonymous `"default"` owner for authenticated routes; no ID/access/refresh token, password or caller-selected owner in cookies, bodies used as identity, or logs; fail-closed on misconfiguration; read-only curated catalog stays public.

---

## 2. Stable owner key (the single join key)

`owner_id` is the one stable account key for Vocabulary, Shadowing and Voice.

| Property | Decision |
|---|---|
| Format / mint | `own_` + 32 lowercase hex from `secrets.token_hex(16)`, minted server-side. New accounts use the same generator as `#77`; no browser value is accepted. |
| Width | `VARCHAR(64)` in the new identity tables (matches `identity_owners` and `identity_sessions`); existing progress tables keep `VARCHAR(128)` and need **no** alteration. |
| Lifetime | Created once, never reassigned, never rewritten by this migration. Re-registration, provider linking or guest transfer changes **which rows point to it**, never the value of an existing row's owner. |
| OIDC owners | Existing `(issuer, subject) → owner_id` rows in `identity_owners` are untouched. A local account and a future verified provider may resolve to the same `owner_id` only through an explicit one-time link (§7); otherwise they are distinct owners. |
| Voice | Consumes the same `owner_id` from `get_current_owner_id`; no separate voice account key is introduced. |

---

## 3. Minimal schema — Alembic `0006_local_account_identity`

`revision = "0006_local_account_identity"`, `down_revision = "0005_shadowing_cursor"`.
**Strictly additive:** three new tables; no column, constraint, index or row of `0001…0005` tables is
altered. Existing owner IDs and progress rows are never read for the purpose of rewriting them.
Both `upgrade()` (create) and `downgrade()` (drop, reverse order) must run on SQLite (tests) and
PostgreSQL (proof).

```sql
-- profile: one row per stable account (the "user profile")
CREATE TABLE user_profiles (
    owner_id   VARCHAR(64) PRIMARY KEY,
    created_at INTEGER NOT NULL
);

-- local provider identity: normalized username + server-side password hash
CREATE TABLE local_auth_identities (
    owner_id      VARCHAR(64) PRIMARY KEY
                  REFERENCES user_profiles(owner_id) ON DELETE CASCADE,
    username_norm VARCHAR(128) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at    INTEGER NOT NULL
);
-- username_norm is NFKC + casefold + strip, applied on BOTH write and lookup.
-- password_hash is a PHC string (§6); plaintext is never stored or logged.

-- one-time, atomic guest -> account transfer slot (§7)
CREATE TABLE guest_transfers (
    guest_owner_id VARCHAR(64) PRIMARY KEY,
    dest_owner_id  VARCHAR(64) NULL,
    created_at     INTEGER NOT NULL,
    consumed_at    INTEGER NULL
);
CREATE INDEX ix_guest_transfers_dest ON guest_transfers(dest_owner_id);
```

**Why this is minimal:** no `is_guest` column is needed — a guest is exactly an owner with a
`guest_transfers` row; existence of that row is the transfer right. Future verified providers do
**not** get a new table now: the existing `identity_owners` already *is* the separate provider-identity
table and keeps mapping `(issuer, subject) → owner_id`. `local_auth_identities` is the separate
auth-identity table for the local credential, deliberately not the profile.

**Deliberate non-changes:** no column on `review_receipts`, `shadowing_saved_videos`,
`shadowing_line_progress`, `identity_owners`, `identity_sessions` or `identity_pending_logins`;
no new FK from progress tables to `user_profiles` (progress may legitimately predate an account
until the one-time transfer); no auth data in the legacy `Session` dataclass in `libs/db`.

---

## 4. API contract

All state-changing routes require the existing same-origin guard (§5) and the verified principal.
Transport is the existing opaque session cookie; no Bearer token is introduced and no token is
accepted from a request body. Curated catalog reads stay public and guest-readable.

### 4.1 Config gate — not a public registration switch

`IDENTITY_LOCAL_ENABLED` is **default `false`**. When false, `register`, `login` and `guest-link`
are not mounted (404) and the OIDC path plus public Shadowing/catalog routes are unchanged. This
artifact does **not** set it true anywhere, does not add a UI toggle and does not enable a hosted
tenant. Enabling it is a separate owner decision (§11, O-1).

### 4.2 Routes (contract shape; implementation is a later Executor step)

| Method + path | Auth | Body | Success | Failure |
|---|---|---|---|---|
| `POST /api/v1/auth/local/register` | none (creates account) + origin guard | `username`, `password` | `201` `{owner_id, username}` | `409` username taken; `422` invalid username/password or any caller-identity field; `403` bad origin |
| `POST /api/v1/auth/local/login` | none + origin guard | `username`, `password` | `200` `{owner_id}` + `Set-Cookie` opaque session | `401` bad credentials; `422`/`403` as above |
| `POST /api/v1/auth/local/logout` | verified session + origin guard | — | `200` `{revoked:true}` | `401` absent/invalid session; `403` bad origin |
| `POST /api/v1/auth/local/guest-link` | verified **destination** session + origin guard | — (guest owner comes from the **same signed session**, never the body) | `200` `{moved:{review_receipts,shadowing_saved_videos,shadowing_line_progress}, conflicts, already_consumed:false}` | `409` no guest slot / already consumed; `401` no verified session; `403` bad origin |
| `GET /api/v1/auth/me` | verified session | — | `200` `{owner_id}` (existing route) | `401` |

**Universal request rule (inherited from `#61`/`#72`):** any body containing `user_id`, `owner`,
`subject`, `account_id`, `username_norm`, `password_hash`, `guest_owner_id` or `dest_owner_id` is
rejected with `422 {"detail":"request body must not contain owner identity fields"}`
**before** any other validation. The username in `register`/`login` is the only accepted identity
input, and it is a credential lookup key, never an owner assertion.

**Field rules:** `username` is 3–64 chars after normalization; `password` is ≥12 chars and ≤128
bytes, no composition rule beyond length. Both are validated server-side; the client clock and
client-side hashing are not trusted. `owner_id` is never echoed except for the authenticated
owner's own `register`/`login`/`me` response.

**Status/response mapping** reuses `UnauthorizedException → 401` and the existing exception
handler; cross-owner resource access remains a non-disclosing `404`, never `403`.

---

## 5. Session storage and CSRF

Reuse `identity_sessions` unchanged — no parallel session table.

- Opaque random token is generated server-side; only its **SHA-256 digest** is stored in
  `token_hash`. No raw token, password, password hash, ID/access/refresh token or issuer secret in
  cookies, bodies, error strings or logs.
- Local sessions set `issuer = 'local'`, `subject = username_norm`. `get_current_principal` /
  `get_current_owner_id` therefore return the same stable `owner_id` for OIDC and local users with
  **no change to downstream `#23`/`#35` callers**.
- Cookie flags: `HttpOnly` always; `Secure` by default (loopback dev exception only, as in `#77`);
  `SameSite=lax` default; fixed callback/return origin.
- CSRF: every state-changing route (register, login, logout, guest-link, rotate) enforces the
  existing same-origin `Origin`/`Sec-Fetch-Site` guard. Missing/mismatched origin fails closed with
  `403`. Read-only curated GETs need no session and are unaffected.
- Rotate/revoke/logout use the existing atomic conditional `UPDATE … WHERE active/expiry`
  with affected-row check; the replaced token is invalid immediately. Sessions survive a process
  restart because only the DB row is authoritative (§10 A7).

---

## 6. Password hashing

- Algorithm: **Argon2id** via `argon2-cffi` (`PasswordHasher`), output a PHC string stored in
  `local_auth_identities.password_hash`. Parameters are fixed by config, not by the client:
  `time_cost=2`, `memory_cost=19456 KiB`, `parallelism=1`, `hash_len=32`, `salt_len=16`
  (library defaults, recorded so a later change forces rehash).
- Verification is the library constant-time `verify()`. A plaintext password is never stored,
  never logged, never returned, never sent to the browser; the UI sends the password once over the
  existing HTTPS/session boundary and Codex does no client-side hashing.
- On successful login, if `check_needs_rehash()` is true, rehash in the same request (atomic
  `UPDATE ... WHERE owner_id = :owner`), preserving `owner_id`. No "password reset" or recovery
  flow is added in this artifact.
- **Dependency note:** adding `argon2-cffi` to `apps/backend/pyproject.toml` + `uv.lock` is an
  Executor step with the normal license/security/reuse check; no dependency is added by this
  document. If owner approval withholds a new dependency, the fallback is stdlib
  `hashlib.pbkdf2_hmac('sha256', …, iterations=600_000, salt=os.urandom(16))` in the same PHC-like
  storage — recorded here as O-2, not silently substituted.

---

## 7. One-time trusted guest transfer boundary

Defined here **before** it is exposed; default-off and not part of the public registration switch.

**Trust rule:** the guest owner is server-minted into the **same opaque session** the learner holds.
The destination owner is established only by a verified local/OIDC login. A browser-supplied
`guest_owner_id`/`dest_owner_id` is rejected `422`. Consent is explicit: the authenticated learner
invokes `guest-link`; merely signing in never transfers anything.

**One-time slot:** a `guest_transfers` row is created when a guest first writes progress.
Transfer consumes it atomically:

```sql
UPDATE guest_transfers
   SET dest_owner_id = :dest, consumed_at = :now
 WHERE guest_owner_id = :guest AND consumed_at IS NULL AND dest_owner_id IS NULL;
-- rowcount MUST be 1; a second/concurrent attempt gets 0 -> 409.
```

All row moves happen in **one transaction** with that consume, so a failed move rolls the slot
back and the learner can retry. Conflict policy: **never overwrite existing destination progress**.

1. `review_receipts`: `UPDATE … SET owner_id=:dest WHERE owner_id=:guest AND NOT EXISTS
   (SELECT 1 FROM review_receipts d WHERE d.owner_id=:dest AND d.idempotency_key=review_receipts.idempotency_key)`.
   Conflicting guest receipts are counted and discarded — the destination receipt wins.
2. Shadowing: because `fk_shadowing_line_saved_video` is **non-deferrable**, do it per video in the
   same transaction: (a) snapshot the guest child rows; (b) `DELETE shadowing_line_progress WHERE
   owner_id=:guest AND video_id=:v`; (c) if the destination has no saved video for `:v`,
   `UPDATE shadowing_saved_videos SET owner_id=:dest …` and reinsert the snapshotted children with
   their **same explicit `id`, `sentence_id` and `updated_at`** under `:dest`; (d) if the destination
   already has `:v`, keep the destination's saved video and children and discard the guest copy
   (count it as a conflict). Never issue a parent-only `UPDATE` that would break the FK.
3. `COMMIT` only if every statement succeeded; then the guest owner is retired (no further writes).

**Boundary summary:** one slot, one consent, one transaction, no destination overwrite, explicit
IDs and timestamps preserved, no browser-supplied owner, no cross-account disclosure. Future
provider linking to an existing `owner_id` is a separate, explicitly consented flow and is not
implemented here.

---

## 8. Concurrency

| Race | Required outcome | Mechanism |
|---|---|---|
| Two registrations, same `username_norm` (incl. `Alice`/`ALICE`/` alice `) | exactly one `201`, rest `409`; exactly one profile + one identity row | `INSERT … ON CONFLICT (username_norm) DO NOTHING` + affected-row check; normalize before insert and lookup |
| Owner-id collision | retry mint; never reuse an existing `owner_id` | PK on `user_profiles.owner_id` |
| Concurrent login / rotate / logout | at most one rotate winner; revoked token invalid immediately | existing atomic conditional `UPDATE` + rowcount, SHA-256 `token_hash` PK |
| Two `guest-link` calls | exactly one moves rows; other `409`, no double move | consume slot via conditional `UPDATE` + rowcount (§7) |
| Duplicate idempotency key during transfer | no duplicate `(owner_id, idempotency_key)` | existing `UNIQUE` + `NOT EXISTS` guard; destination row wins |
| Concurrent first-owner resolution (future provider) | converge on existing row | existing `UNIQUE(issuer, subject)` (from `#77`) |

---

## 9. Rollback / safe state

- **Migration rollback:** `downgrade()` drops only `guest_transfers`, `local_auth_identities`,
  `user_profiles` (reverse order). Because `0006` is additive, rollback cannot delete progress or
  change an owner ID. Postgres rehearsal uses the `#94` isolated dump/restore into a second DB in
  the **same** registered container; no `-v`, no cutover, no root-stack change.
- **Feature rollback:** with `IDENTITY_LOCAL_ENABLED=false` (default) the new routes are absent and
  the OIDC/public path is byte-for-byte the previous behavior; the three tables may remain empty.
- **Evidence rule:** the proof driver must use `raise SystemExit`/explicit failure, never `assert`,
  so `python -O` cannot print a false PASS (the F2 fix from `#94`).
- **Not authorized here:** executing any downgrade on a real store, deleting a named volume,
  publishing, merging, deploying, or marking any gate PASS.

---

## 10. Synthetic PostgreSQL test — precise assertions

Run on the `#94` harness (`deploy/c1-postgres`, fresh registered Compose project, loopback
non-default port, generated gitignored `.env`, `check-target` before any SQL). **Synthetic data
only** — no real learner DB, no provider secret, no raw audio. Every failure uses `SystemExit`.

**Fixtures (synthetic):** owners `A = own_a…`, `B = own_b…`, guest `G = own_g…`; usernames
`alice`, `ALICE`, ` alice `, `bob`; catalog word `s04-b1-agenda`; video `vid-000000001`;
sentence `s1`. All IDs explicit; all clocks fixed in the test.

| # | Assertion (exact expected value) |
|---|---|
| A1 | Fresh PG at head `0005`: `alembic upgrade 0006_local_account_identity` succeeds. `user_profiles`, `local_auth_identities`, `guest_transfers` exist with the columns/types/nullability/PK/FK/UNIQUE/index set of §3; schema-set diff vs `0005` = exactly those three tables. |
| A2 | `downgrade 0005_shadowing_cursor` drops exactly those three tables; schema-set diff vs the pre-upgrade snapshot = empty; canonical row digest of all pre-existing tables is byte-identical before upgrade and after downgrade. |
| A3 | Register `alice`/`bob` → two distinct `own_<hex>` IDs matching `^own_[0-9a-f]{32}$` (36 chars: 4 for `own_` + 32 hex); `user_profiles` row count 2; `local_auth_identities` row count 2; both `password_hash` values are Argon2id PHC strings and contain no plaintext. |
| A4 | Register `Alice`, `ALICE`, ` alice ` concurrently (≥8 tasks) → exactly one `201`, all others `409`; `username_norm='alice'` appears exactly once; no orphan profile (every identity owner_id has a profile row). |
| A5 | Body with `owner_id`/`user_id`/`guest_owner_id` on any §4.2 route → `422` with the §4 detail; body with `guest_owner_id` on login → `422`; no row written. |
| A6 | Login `alice` correct → `200`, `owner_id = A`, `get_current_owner_id() = A`; wrong password → `401`; after logout, reusing the old cookie → `401`; `identity_sessions` stores only a 64-hex `token_hash`, no `password_hash` and no raw token. |
| A7 | State-changing POST with foreign/missing `Origin` → `403` and no write; durable `down`/`up` (no `-v`) → session still valid, canonical digest unchanged. |
| A8 | Two-account isolation: `A`'s `review_receipts` and shadowing rows are invisible to `B` (non-disclosing `404`); the same idempotency key committed by `A` and `B` yields two independent receipts. |
| A9 | Guest `G` has 1 review receipt, 1 saved video `vid-000000001` + 1 line row `s1` (explicit IDs/timestamps). `alice` registers, then `guest-link` once → `200` with `moved = {1,1,1}`, `conflicts=0`; rows now keyed by `A`, with original `id`, `sentence_id`, `updated_at` and `idempotency_key` unchanged; `G` has 0 progress rows; `fk_shadowing_line_saved_video` still present and valid. |
| A10 | Pre-seed `A` with a receipt for the same idempotency key and a saved video for `vid-000000001`; link `G` → destination rows byte-identical to their pre-link values (digest equal), guest duplicates counted as `conflicts=2`, not overwritten. |
| A11 | Second `guest-link` for `G` → `409`, `already_consumed` path returns no-op; two concurrent links → exactly one `200`, other `409`, no double move, no FK violation. |
| A12 | `pg_dump` → `downgrade` to `0005` → `pg_restore` into isolated restore DB → `verify` digest equals the pre-migration digest; restore DB dropped afterwards; `check-target` ran before each PG step. |
| A13 | With `IDENTITY_LOCAL_ENABLED=false`, register/login/guest-link are `404`, public catalog GET is `200`, OIDC `me` behavior unchanged. |
| A14 | `python -O verify` with a tampered synthetic row exits non-zero with a digest mismatch and prints no PASS. |

**Evidence gate (when implemented):** focused backend pytest for the new routes/concurrency/migration
plus the full `make check` (turbo check + `uv lock --check` + backend pytest) on the exact commit,
recorded in a later evidence artifact. **Nothing in §10 has been run by this contract document.**

---

## 11. Open decisions (do not resolve silently)

| ID | Decision | Current assumption in this contract |
|---|---|---|
| O-1 | Enable local registration (public registration switch) | `IDENTITY_LOCAL_ENABLED=false`; enabling needs an owner decision and a separate UI/release gate |
| O-2 | Argon2id dependency approval vs stdlib PBKDF2 fallback | Argon2id specified; fallback documented, not substituted |
| O-3 | Guest transfer consent wording / retention of `guest_transfers` rows | Explicit consent; rows retained as the one-time receipt; no deletion SLA set |
| O-4 | Future provider link to an existing `owner_id` | Out of scope; reuse `identity_owners` `(issuer, subject)`, explicitly consented, no auto-merge |

---

## 12. Verification performed for this artifact

Docs-only change; no code, migration, dependency, secret or runtime behavior added.
`git diff --check` clean; only this file staged; base `f298bfd`, branch `voice-95`.
`make check` is **not** re-run for a docs-only artifact and no gate status is changed by it.

## References

- Owner issue [`#95`](https://github.com/DG1923/english-learning/issues/95) · PostgreSQL proof [`#94`](https://github.com/DG1923/english-learning/issues/94) · OIDC [`#77`](https://github.com/DG1923/english-learning/issues/77) · review [`#61`/`#74`/`#78`/`#79`](https://github.com/DG1923/english-learning/issues/61) · voice [`#23`/`#37`/`#75`](https://github.com/DG1923/english-learning/issues/23)
- [`s72-shared-identity-implementation.md`](s72-shared-identity-implementation.md) · [`s04-review.md`](s04-review.md) · [`s01-voice-session-turn-contract.V1.md`](s01-voice-session-turn-contract.V1.md) · [`deploy/c1-postgres/README.md`](../../deploy/c1-postgres/README.md)
- Root [`AGENTS.md`](../../AGENTS.md) (WIP=1, evidence-before-done, docs-only authorized) · [`docs/voice-coach/README.md`](../voice-coach/README.md) (blueprint authority; Gate E not authorized)
