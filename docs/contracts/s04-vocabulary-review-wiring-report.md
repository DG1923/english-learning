# S04 #64 — Vocabulary wired to the real authenticated review API

**Status:** READY_FOR_INDEPENDENT_ACCEPTANCE. Frontend wiring only; no backend,
auth, Voice or Shadowing production change. Branch `voice-36` (base integration
`2897872`). No PR, merge or ticket closure by the implementation worker.

## What landed

| File | Role |
|------|------|
| `apps/web/src/features/vocabulary/review.ts` | Real same-origin authenticated `POST /api/v1/vocabulary/review` and `GET /api/v1/vocabulary/review?word_ids=…` adapter; typed server receipt, explicit 401/409/network/abort mapping; fixture stays DEV+flag-only; no browser storage. |
| `apps/web/src/features/vocabulary/reviewSession.ts` | In-memory, owner-scoped progress and pending commands; idempotency key reused only for a retry of the same `(word, rating)` command; generation guard invalidates stale responses. |
| `apps/web/src/features/vocabulary/VocabularyPage.tsx` | Consumes verified identity; honest signed-out / identity-off / progress-loading / saving / saved / retry-error / conflict states; shows server word ID and due date; clears state on sign-out/switch; catalog, filters and pronunciation untouched. |
| `apps/web/src/App.tsx` | Passes identity config/session to VocabularyPage only. |
| `apps/web/e2e/vocabulary-review.e2e.ts` | Real-browser two-account integration suite. |
| `apps/web/playwright.vocabulary.live.config.ts`, `vite.vocabulary.live.config.ts`, `apps/backend/scripts/run_s04_vocabulary_test_issuer.py` | Dev/test-only harness: distinct ports, isolated SQLite, signed synthetic issuer. |
| `apps/web/playwright.vocabulary.config.ts` | Fixture runner narrowed to `vocabulary-study.e2e.ts` so the live suite is not picked up by the fixture config. |
| `apps/web/package.json` | Adds `test:e2e:vocabulary:live` script. |

All default-off flags are preserved: `VITE_ENABLE_VOCABULARY`, `REVIEW_ENABLED`,
`IDENTITY_ENABLED` and `VITE_VOCABULARY_REVIEW_FIXTURE` are unchanged. With
identity off the UI makes no review request and says review is not connected.
No progress, token or credential is written to `localStorage`/`sessionStorage`.

## Commands and observed results

| Command | Result |
|---------|--------|
| `corepack pnpm --filter web run test` | 16 files / **80 passed** (includes new gateway and session suites). |
| `corepack pnpm --filter web run build` | PASS (`tsc -b` + Vite build; only pre-existing chunk-size warning). |
| `corepack pnpm --filter web run lint` | No errors; only warnings (pre-existing ones plus two `set-state-in-effect` notices in VocabularyPage). |
| `node ./node_modules/@playwright/test/cli.js test --config playwright.vocabulary.live.config.ts --reporter=list` | **6 passed**, exit 0. Real backend + isolated SQLite + signed issuer, ports 8117 / 8027 / 5251. |
| `node ./node_modules/@playwright/test/cli.js test --config playwright.vocabulary.config.ts --reporter=list` | **9 passed**, exit 0. Existing fixture suite, real catalog backend on 18033, 390 px. |
| `make check` | **PASS**, exit 0: turbo 4/4 tasks, `uv lock --check`, backend pytest **364 passed** (1 pre-existing Starlette deprecation warning). Re-run on the final commit SHA in the handoff. |

## Live browser coverage (measured scope)

- **Easy / normal:** signed-out Vocabulary at 390 px shows the honest notice and
  sign-in link, disabled rating buttons, real catalog card, working IELTS+B1
  filters, real pronunciation audio (`audio/wav`, `paused=false`, `currentTime>0`),
  and zero horizontal overflow (`scrollWidth - innerWidth <= 0`).
- **Medium:** signed in as synthetic account `a`; `Got it` produces a real `201`,
  the UI says Saved with the server due date, and after reload the server word ID
  (`data-word-id`) and due timestamp (`data-due-at`) are identical. Sign-out clears
  in-memory progress; account `b` starts clean and gets a different due interval;
  returning to `a` restores `a`'s exact due timestamp.
- **Hard:** a forced `503` shows "not saved", keeps the card, exposes `Retry save`,
  and the retry sends the **same** idempotency key; a forced `409` is reported as
  not saved (never as saved) and the next command uses a **fresh** key. Unit tests
  cover caller-supplied owner rejection, malformed receipts, abort, missing dates,
  and stale-generation suppression.
- **Edge:** catalog `503` shows the retryable error state and recovers without
  losing the signed-in account; signed-out and identity-off notices are distinct;
  401/404/500 progress reads return no invented state.
- **Practical responsiveness:** both Playwright suites run at **390 × 844** with an
  overflow assertion; screenshots are written under `apps/web/test-results/`
  (generated, intentionally untracked). Desktop GUI was checked via Orca computer
  use (see below), not used as the mobile proof.

## Orca computer use

Available and used (`orca computer capabilities`: win32, accessibility +
screenshots). In a real Chrome window I observed the signed-out Vocabulary page
("Sign in", "Sign in to rate and save your progress."), clicked **Sign in** →
synthetic issuer authorize URL with S256 `code_challenge`, `state` and `nonce`,
clicked **Sign in as a**, landed on `/vocabulary` with owner chip `own_613247f7`,
clicked **Got it**, and observed "Saved to your account. Next review due
Dec 2, 2026, 10:39 AM." plus the "Saved · due" chip after **Previous card**.

**Gaps:** no Chrome DevTools MCP is configured, so DOM/network evidence came from
Playwright rather than CDP; the GUI window was desktop-sized, so 390px proof is
Playwright-only; Orca reported the accessibility clicks as "unverified
(action unasserted)" (subsequent accessibility snapshots confirmed each effect).
Screenshots captured by the computer-use tool were session-local, not committed.

## Boundaries

No production deploy, real credentials, external issuer, billing, raw learner
audio, Voice Executor work, backend route/flag change, merge or ticket closure.
The synthetic client secret used in the harness is a fixture value, not a secret.
