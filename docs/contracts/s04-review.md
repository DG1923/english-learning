# S04 Review API Contract (`#61`) — Sub-task of `#35`

**Status:** CONTRACT DRAFT — Executor gate NOT authorized.
**Owner issue:** `#35` (`S04/review`).
**Contract issue:** `#61` (this document).
**Catalog dependency:** `#33` (`S04/catalog`) — `word_id` keying and fixture provenance.
**Shared with:** S01 `#23`.
**Auth prerequisite:** shared app-auth ticket `#72` (planning only); see §6.
**Machine-readable fixture:** [s04-review.fixture.json](fixtures/s04-review.fixture.json).

> [!IMPORTANT]
> No migrations, no schema changes, no runtime changes, no production deployment,
> no unapproved auth/identity service. This document is docs/contract only.
> Endpoint and Executor authorization remain blocked; see §6.

---

## 1. Server-Owned Subject and Identity Design

### 1.1 Server-owned subject (owner identity)

The review owner is **always assigned by the server**, never supplied by the
caller. The requirement is a **verified application credential/principal**:
the future authenticated endpoint resolves the owner from a server-verified
application principal (e.g., via `Depends(get_current_user_id)`) that raises
`UnauthorizedException → 401` when absent or invalid. The credential transport
is **not chosen by this contract** — see `#72` in §6.2. The
`Authorization: Bearer <token>` examples in §3.1 and §4 are illustrative only;
a same-origin secure session cookie or another verified transport is equally
possible and is not excluded.

**Caller-supplied identity fields are rejected with 422.** Any request body
containing `user_id`, `owner`, `subject`, or `account_id` must be rejected
deterministically with a `422 Unprocessable Entity` response (see §3.6).
The server must not silently ignore these fields; it must refuse the request
so that callers cannot mistake a discarded field for an accepted one.

**Why:** The existing `voice_router.py` and `livekit_router.py` endpoints both
trust caller-supplied `user_id` and explicitly record this as a known risk
(LK-1 / LK-3). The review endpoint must not repeat this pattern.

### 1.2 Ratings — `again` / `got_it`

| Rating    | Meaning                                   | Proposed next-due interval (proposal only — see §5.1) |
|-----------|-------------------------------------------|------------------------------------------------------|
| `again`   | Learner wants to see this card again soon | +10 minutes from `reviewed_at`                       |
| `got_it`  | Learner feels confident with this word    | +3 days from `reviewed_at`                           |

These two values are the only accepted ratings. Unknown values return `422`.
The intervals above are a **proposal based on Stitch design evidence**; they
are not finalized. See §5.1 for the flag and open decision.

### 1.3 Idempotency key (client-generated UUID v4)

The caller generates a **UUID v4** (`crypto.randomUUID()` on the browser side)
and passes it as `idempotency_key`. The server uses the composite pair
`(verified_owner, idempotency_key)` as the idempotency scope.

---

## 2. Idempotency Scope and Boundaries

### 2.1 Composite key pair

Idempotency is scoped to `(verified_owner, idempotency_key)`. Owner is
extracted from the verified application credential/principal, **never from
the request body**.

**Critically:** the same UUID value used by two different authenticated owners
constitutes two independent idempotency keys. Each owner's first request with
that UUID produces an independent `201 Created`. The server must not query keys
globally; it must scope every lookup to the current authenticated owner.

This means the server must **never** return a `403` or any other response that
signals whether another owner has used the same UUID. If a future resource
lookup uses an ID and that resource belongs to another owner, the server returns
an owner-scoped `404` (not `403`), disclosing nothing about the other owner's
state.

### 2.2 Idempotency scenarios (same owner)

| Scenario | Server response |
|----------|----------------|
| First request with this key (new review) | `201 Created` with `saved`, `reviewed_at`, `due_at` |
| Exact retry — same key, same `word_id`, same `rating` | `200 OK` — original `reviewed_at` and `due_at` returned; no write |
| Same key, different `word_id` or `rating` | `409 Conflict` — key already committed with different intent |
| Concurrent requests with same key, same payload | Exactly one wins the commit; the other receives `200 OK` idempotent replay; no duplicate rows |
| Concurrent requests with same key, different payload | One wins and commits; the other receives `409 Conflict` |

### 2.3 Idempotency retention

Idempotency receipts must be retained at minimum long enough that callers can
safely retry on network failure. A 24-hour retention window is an
**implementation proposal** and is not finalized. An alternative is to retain
idempotency receipts alongside review history indefinitely so that an old key
can never silently mutate committed state regardless of wall-clock age.

> [!NOTE]
> Owner decision D1 (retention policy) must be resolved before Executor gate.
> Until then, treat 24 h as the floor, not the ceiling.

---

## 3. Request and Response Shapes

### 3.1 Request

```
POST /api/v1/vocabulary/review
Content-Type: application/json
Authorization: Bearer <token>          ← illustrative only; transport pending #72 (§6)
```

> [!NOTE]
> The `Authorization: Bearer <token>` header shown here and in §4 is
> **illustrative pending `#72`**, not a contract decision. Credential transport
> is an open product choice; a same-origin secure session cookie or another
> verified transport is equally acceptable. Only the requirement — a verified
> application credential/principal resolved server-side — is fixed here.

```jsonc
{
  "word_id": "s04-b1-agenda",
  "rating": "got_it",
  "idempotency_key": "00000000-0000-4000-8000-000000000001"
}
```

**Field rules:**

| Field             | Type   | Required | Constraints |
|-------------------|--------|----------|-------------|
| `word_id`         | string | yes      | Must match a live catalog card; server treats as an opaque stable ID |
| `rating`          | string | yes      | `"again"` or `"got_it"` (exact, lowercase) |
| `idempotency_key` | string | yes      | UUID v4 format |

**Fields that must be rejected (422):**

Any occurrence of `user_id`, `owner`, `subject`, or `account_id` in the
request body — see §3.6.

### 3.2 Accepted — `201 Created` (new review recorded)

```jsonc
{
  "saved": true,
  "idempotency_key": "00000000-0000-4000-8000-000000000001",
  "word_id": "s04-b1-agenda",
  "rating": "got_it",
  "reviewed_at": "2026-11-29T01:06:00Z",
  "due_at": "2026-12-02T01:06:00Z"
}
```

`reviewed_at` and `due_at` are UTC timestamps (ISO 8601, `Z` suffix) assigned
by the server at commit time. `due_at` is computed from `reviewed_at` using the
proposed intervals in §1.2. The client clock is not used.

### 3.3 Idempotent replay — `200 OK` (exact retry)

Same body as the original `201` response, using the **original** `reviewed_at`
and `due_at`. The server must not update the record or recompute `due_at`.

```jsonc
{
  "saved": true,
  "idempotency_key": "00000000-0000-4000-8000-000000000001",
  "word_id": "s04-b1-agenda",
  "rating": "got_it",
  "reviewed_at": "2026-11-29T01:06:00Z",
  "due_at": "2026-12-02T01:06:00Z"
}
```

### 3.4 Conflict — `409 Conflict` (same key, different payload)

If the same `(owner, idempotency_key)` has been committed with a different
`word_id` or `rating`, the server returns:

```jsonc
{
  "detail": "idempotency_key already used with different payload"
}
```

### 3.5 Unknown word — `404 Not Found`

```jsonc
{
  "detail": "word_id not found in catalog"
}
```

The `word_id` value is **not** echoed in the detail string to avoid leaking
internal ID structure through error messages. Server logs may record it.

### 3.6 Caller-supplied owner field — `422 Unprocessable Entity`

Any request body containing `user_id`, `owner`, `subject`, or `account_id`
must be rejected with:

```jsonc
{
  "detail": "request body must not contain owner identity fields"
}
```

This is a single deterministic rule applied before any other validation.

### 3.7 Other validation errors — `422 Unprocessable Entity`

Standard FastAPI / Pydantic error envelope for missing fields, bad rating
value, or malformed `idempotency_key`:

```jsonc
{
  "detail": [
    {
      "type": "enum",
      "loc": ["body", "rating"],
      "msg": "Input should be 'again' or 'got_it'",
      "input": "perfect"
    }
  ]
}
```

### 3.8 Unauthenticated — `401 Unauthorized`

```jsonc
{
  "detail": "Not authenticated"
}
```

Raised by the server-side `Depends(get_current_user_id)` via the existing
`UnauthorizedException` class
(`apps/backend/src/english_learning_api/shared/exception/exceptions.py`)
mapped to HTTP 401 by
`apps/backend/src/english_learning_api/api/helpers/exception_handler.py`.

---

## 4. Progress Read — Owner-Scoped

### 4.1 Motivation

Issue `#35` expressly requires due dates to be **stable across page reload**.
This means the server must be able to return the current `reviewed_at` and
`due_at` for a given `(owner, word_id)`, not compute them on the fly from the
client's submission.

### 4.2 Single-word progress endpoint

```
GET /api/v1/vocabulary/review/{word_id}
Authorization: Bearer <token>          ← illustrative only; transport pending #72 (§6)
```

Returns the most recent review record for the authenticated owner and that
`word_id`, or `404` if the owner has not yet reviewed this word.

**Success — `200 OK`:**

```jsonc
{
  "word_id": "s04-b1-agenda",
  "rating": "got_it",
  "reviewed_at": "2026-11-29T01:06:00Z",
  "due_at": "2026-12-02T01:06:00Z"
}
```

**Not reviewed yet — `404 Not Found`:**

```jsonc
{
  "detail": "no review found"
}
```

The response is always scoped to the authenticated owner. No owner selector
is accepted in the URL or query string; another owner's data is never returned
and its existence is never disclosed (non-disclosing owner-scoped 404).

### 4.3 Bounded list (optional, in-scope for `#35`)

```
GET /api/v1/vocabulary/review?word_ids=s04-b1-agenda,s04-b1-confirm&limit=50
Authorization: Bearer <token>          ← illustrative only; transport pending #72 (§6)
```

Returns an array of progress records for the specified `word_id` values,
scoped to the authenticated owner. Words not yet reviewed are omitted.
Maximum `limit` is 50.

**Success — `200 OK`:**

```jsonc
{
  "items": [
    {
      "word_id": "s04-b1-agenda",
      "rating": "got_it",
      "reviewed_at": "2026-11-29T01:06:00Z",
      "due_at": "2026-12-02T01:06:00Z"
    }
  ],
  "total": 1
}
```

---

## 5. Scheduling — `due_at` Proposal

### 5.1 Proposed fixed intervals (Stitch-based proposal, not finalized)

> [!NOTE]
> The intervals below are a **proposal based on Stitch design evidence**.
> They are flagged as proposal until physical evidence (device testing) confirms
> them. Advanced adaptive scheduling (SM-2 or similar) is deferred to a future
> ticket, but basic fixed scheduling and the progress-read endpoints are
> in-scope for `#35` and must not be deferred.

| Rating  | Proposed `due_at` offset | Basis |
|---------|--------------------------|-------|
| `again` | `reviewed_at + 10 minutes` | Stitch — short requeue for failed recall |
| `got_it`| `reviewed_at + 3 days`    | Stitch — initial retention interval |

**Owner decision required (D2):** Confirm or replace these intervals before
Executor gate.

### 5.2 UTC clock rules

| Rule | Decision |
|------|----------|
| Clock authority | Server UTC only |
| Format | ISO 8601 with `Z` suffix |
| `reviewed_at` | Server-assigned at commit time |
| `due_at` | Computed from `reviewed_at` + rating interval at commit time |
| Client time | Never accepted |
| Reload behavior | `due_at` is read from stored record; it does not change on reload |

---

## 6. Authentication Prerequisite and Block Status

### 6.1 Existing auth infrastructure (audit result)

| Location | What it provides | Trusted for auth? |
|----------|-----------------|-------------------|
| `shared/exception/exceptions.py` → `UnauthorizedException` | Maps to HTTP 401 via `exception_handler.py` | Error class only; reusable |
| `api/routers/v1/livekit_router.py` `POST /livekit/token` | Accepts caller-supplied `user_id` from JSON body. Comment: "No auth by design in LK-1" | **No** — explicitly deferred |
| `api/routers/v1/voice_router.py` `POST /voice/sessions` | Reads `user_id` from request body, falls back to `"default"` | **No** — same antipattern |
| `libs/db/src/db/datatypes.py` `user_id: str` | Schema-level owner column on `VocabCard`, `GrammarHabit`, `PronunciationRedflag`, `Session` | Column only; no verification |
| `infra/memory/memory_sqlite.py` | Filters by `user_id` column | Filtering only; no auth |

**Conclusion:** No `Depends(get_current_user_id)` or equivalent verified
application principal/credential verifier exists in the codebase. All existing
endpoints that use `user_id` take it from the request body without verification.

### 6.2 Shared app-auth prerequisite

Both `#35` (S04/review) and S01 `#23` share the same missing piece: a
server-side dependency that resolves a **verified application
credential/principal** to a verified owner identity. Its transport (bearer
token, same-origin secure session cookie, or other) is a product decision for
`#72` and is not assumed here. This is a shared prerequisite, not a dependency
on `#62` or `#64`.

**To avoid cyclic dependencies:** The app-auth prerequisite is tracked as the
independent ticket `#72` (planning only), which neither `#62` nor `#64` owns.
No auth provider is implemented by this contract. `#62` and `#64` remain
parked with their own scope; neither is a unblocking authority for `#35`, and
`#35` does not block on either. The review contract and fixture depend only on
`#72` supplying `Depends(get_current_user_id)` — never on `#62`/`#64` runtime.

**Missing owner/product choice vs technical defaults:**

- *Missing product choice:* Which credential transport (bearer token,
  same-origin secure session cookie, opaque token, JWT)? Who issues it? What
  is its lifetime? These are `#72` owner decisions, not technical defaults.
  A same-origin secure session cookie is an allowed candidate; nothing here
  rules it out.
- *Technical default (acceptable as placeholder):* `Depends(get_current_user_id)`
  as a FastAPI dependency injecting a verified string owner ID; raising
  `UnauthorizedException` when absent. This shape is uncontroversial and can
  be implemented once `#72` selects the credential transport.

### 6.3 Block status

| Issue | Status | Reason |
|-------|--------|--------|
| `#72` (app-auth prerequisite) | BLOCKED — planning only | No `Depends(get_current_user_id)` or verified principal/credential verifier exists; transport undecided; no provider implemented here |
| `#62` | PARKED | Own scope; not a unblocking authority for `#35` |
| `#64` | PARKED | Own scope; not a unblocking authority for `#35` |
| `#35` | BLOCKED on app-auth | Contract shape defined here; production endpoint requires auth gate |
| `#61` | CONTRACT DEFINED | This document; no executor work, no schema change |

---

## 7. Fixture IDs — Catalog Match Proof

The fixture file [s04-review.fixture.json](fixtures/s04-review.fixture.json)
uses `word_id` values drawn exclusively from `CURATED_CATALOG_CARDS` in
`apps/backend/src/english_learning_api/infra/db/catalog_seed.py` (commit
`8cbc723`). They are treated as opaque stable IDs; the seed pattern
`^s04-b[12]-[a-z0-9-]+$` is a fixture-level implementation detail, not a
client contract.

| Fixture `word_id`   | Seed entry | CEFR | Exam tags     |
|---------------------|------------|------|---------------|
| `s04-b1-agenda`     | ✓ line 69  | B1   | TOEIC         |
| `s04-b1-confirm`    | ✓ line 80  | B1   | TOEIC         |
| `s04-b1-deadline`   | ✓ line 181 | B1   | TOEIC + IELTS |
| `s04-b2-allocate`   | ✓ line 316 | B2   | TOEIC + IELTS |
| `s04-b2-mitigate`   | ✓ line 293 | B2   | IELTS         |
| `s04-b2-consensus`  | ✓ line 327 | B2   | TOEIC + IELTS |

Total catalog size: **24 cards** (confirmed by backend test assertion
`body["total"] == 24` in `test_vocabulary_catalog_http.py`).

**Fixture expectations vs. runtime proof:** everything asserted here and in
`test_review_contract_fixture.py` is a **fixture-shape expectation**, not proof
of runtime behaviour. No production endpoint is enabled, no auth provider is
implemented, and no HTTP call is made. Runtime confirmation is a separate,
later gate and remains blocked alongside the Executor gate.

---

## 8. Open Decisions (must resolve before Executor gate)

| ID | Decision required from owner | Assumption in this contract |
|----|------------------------------|----------------------------|
| D1 | Idempotency retention policy (24 h floor vs. indefinite with review history) | 24 h minimum floor |
| D2 | Confirm `again = +10 min`, `got_it = +3 days` scheduling intervals | Stitch-based proposal; not finalized |
| D3 | Credential transport for app-auth prerequisite (bearer token, same-origin secure session cookie, opaque token, JWT) | Not assumed; same-origin secure session cookie not excluded; tracked in `#72` (planning only) |
| D4 | `GET /api/v1/vocabulary/review?word_ids=…` list endpoint in `#35` scope? | Assumed in-scope; see §4.3 |
| D5 | Advanced adaptive scheduling (SM-2 / Leitner) ticket number | Deferred to future ticket after D2 is confirmed |
