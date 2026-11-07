# Voice Speaking Coach — progress

Updated 2026-11-07. Requirements source: `docs/documents/voice-speaking-coach-production-spec-v2.md` v2.0.4-draft; owner choices: `docs/documents/DECISIONS.md`. Local-only ticket tracking; WIP=1.

## Confirmed choices

- Fixed Qwen 2.5 0.5B through Ollama. This supersedes the earlier llama.cpp decision; LFM and runtime model switching remain out of scope.
- TTS direction is Edge TTS through the existing Python client candidate; online service use and streaming/cancellation are not yet validated.
- Coaching First supersedes the earlier Conversation First wording in spec D-003.
- Gate 30: Overall averages valid, validated skill scores and shows contributor count `n/6`; `n=0` → `N/A` is a draft interpretation for Gate T review.
- Gate 36: learner fully controls difficulty; AI may suggest but never changes it automatically, including mid-session. This supersedes Gate 6 automatic adaptation.
- Use LangChain + LangGraph for tutor API calls, turn orchestration and tracing; avoid direct provider SDKs for this path.
- First Gate V release target: G4 private pilot. G5 verification may start only after G4 PASS and requires separate owner approval.
- Work through SDLC gates in order: Spec → Acceptance → Search Before Build → Planner → Executor → verification/review.
- During Executor, assign one OpenCode worker ticket at a time through Orca and verify the worker uses Muse 1.3 before dispatch.

## Phase status

| Phase | Status | Evidence / next action |
|---|---|---|
| Spec / Gate A | Owner-approved complete for transition to T | Owner declared Spec phase complete on 2026-11-07. Individual pending details remain unresolved and carry into Gate T; no implementation approval implied. |
| Acceptance / Gate T | In progress; draft, not frozen | Complete AC-to-E2E-to-test mapping, rewrite stale coaching cases, and expose pending thresholds/owner decisions. Freeze only after acceptance review and approval. |
| Research / Gate R | Conditional; blocked by Gate T and required spikes | `docs/research/VOICE-001.md`; needs LangChain/LangGraph to LiveKit 1.8.10 compatibility and Edge TTS streaming/cancel/privacy plus browser STT feasibility evidence. |
| Planner / Gate P | Conditional draft | `docs/tasks/VOICE-001.md`; validate and mark tickets READY only after A/T/R pass. |
| Executor / Gate E | Not started | Do not dispatch implementation before A/T/R/P pass. `poteto-mode`/`setup-pstack` skills are available, but pstack `/ps-*` lifecycle commands are not callable; local artifacts track the phases. |
| Verification / Gate V | Not started; target G4 private pilot | No E2E, implementation tests, code review or release gate run. G5 starts only after G4 PASS and separate owner approval. |

## Current baseline and limits

- Existing code and tests are already dirty in the workspace and are not verified baseline evidence.
- User-authored QA pack is at `docs/scenarios-testing/voice-agent/voice-agent-qa-pack/`; MODEL-01…04 were reconciled to fixed Qwen/Ollama and PERF-01 now uses one runtime. Real-device cases remain unrun.
- Runtime minilab used exact same Q4_K_M model bytes. Ollama warm median total/TTFT: 0.392s/0.048s; llama.cpp: 0.505s/0.285s; warm p95 total 1.153s/1.121s. CPU-only short text benchmark; not voice E2E or model-quality proof.
- Superpowers, `find-skills`, and `research` are available. The global skill catalog has `poteto-mode` and `setup-pstack`, but `/ps-start`, `/ps-resume`, and `/ps-doctor` are not callable here; no such command is claimed as run. `code-review-design` was not found; use `code-review-expert` plus `code-review` if review begins before it becomes available.
- Exploratory `uv run` used to inspect package interfaces warned about repairing `.venv` (uninstalled 2 packages, installed 1) and a missing `RECORD`; see `docs/tickets/voice-v2/agent-sdlc-handoff.md`.

## Handoff

Read `docs/tickets/voice-v2/agent-sdlc-handoff.md` before resuming. Next: complete Gate T owner review for AC mapping, pending thresholds, timer details and mock/real boundaries. Keep R/P conditional and Executor closed.

## Previous review checkpoint — superseded by owner phase sign-off

- Re-read the SDLC pipeline, quality gates, autonomous execution rules, skill routing and operating contract against the current decision/spec/acceptance/research/planner artifacts.
- Owner amended Gates 30/36/50 and selected Edge TTS. The selected Windows 11 + Chrome Stable/browser-STT matrix is recorded; the spec prohibits raw-audio retention and E2E-06 remains stale pending rewrite.
- `python docs/agent-sdlc-instructions/scripts/validate_docs.py` — exit 0; documentation-pack structure/examples only.
- `git diff --check` — exit 0; line-ending conversion warnings remain in the pre-existing dirty tree.
- Product tests and physical voice E2E were not run because the acceptance contract is unapproved and Executor is still gated.

## Previous amendment checkpoint — superseded by Gate 50 and Gate A owner decisions

- Applied owner choices: Gate 30 averages valid skill scores and reports `n/6`; Gate 36 keeps difficulty fully learner-controlled; Gate 50 selects Chrome Desktop Stable with browser-provided STT, cloud allowed, plus Edge TTS and Qwen 2.5 0.5B via Ollama. The current Windows 11 x64 host is the primary test OS; At this historical checkpoint Gate A had not yet received owner phase sign-off; superseded by the current transition to T.
- Review fixes: `n=0 → N/A` is consistently a draft Gate T interpretation; server receives WebRTC audio, while STT/VAD placement follows Gate 50 / ADR-002; AC-21 remains unmapped; AC-22 has draft E2E-09 coverage; AC-23 appears in stale E2E-06 and needs rewrite.
- `docs/documents/DECISIONS.md`, production spec, acceptance contract, and `.audit/voice-001.tsv` record the changes. Executor remains closed.

## Previous owner decision checkpoint — superseded by Gate A transition

- Owner selected Chrome Desktop Stable and permits free browser-provided STT to use the browser provider cloud. Current physical test host observed in this workspace: Windows 11 Home x64, build 26200; record the exact Chrome version and actual STT provider/mode each run. Other browsers are outside the initial matrix.
- Reconciled Gate 50 into `DECISIONS.md`, the production spec, acceptance, research, planner, roadmap, QA test plan, owner review, and handoff. Browser STT is client-side; continuous WebRTC audio still reaches the voice pipeline; server VAD/turn detection remains in the target architecture.
- Gate 50 product choice is recorded. At that historical checkpoint Gate A remained blocked; superseded by the owner approval recorded below.
- No product tests or physical voice E2E were run. Documentation validator and whitespace check are run below.

### Previous Gate 50 implementation checkpoint — superseded by Phase T work

- Owner selected Chrome Desktop Stable and permits browser-provided STT that may use the browser cloud. Current observed test host: Windows 11 Home x64, build 26200; this is the run baseline, not an owner selection of broader OS support. Other browsers are outside initial acceptance scope.
- Reconciled the browser STT + server WebRTC audio/VAD architecture throughout Gate 50 artifacts. QA AUD-03 now accepts only provenance-checked Chrome recognition events with real mic/WebRTC/VAD evidence and rejects manual/injected text; FAIL-03 covers browser STT unavailability without a server-STT fallback.
- QA catalog bumped to 1.1.1; JSON/CSV IDs align (96 cases) and `manifest.example.json` SHA-256 matches the catalog. Independent follow-up review confirmed no remaining issue in the scoped artifacts.
- `python docs/agent-sdlc-instructions/scripts/validate_docs.py` passed; `git diff --check` passed (line-ending warnings from the existing dirty tree). No product tests or physical voice E2E were run.
- At that historical checkpoint Gate A remained open; superseded by the owner approval recorded below.

## Latest phase checkpoint — 2026-11-07

- Owner declared Spec/Gate A complete and directed transition to Gate T. Individual pending decisions remain pending; this does not approve implementation or freeze acceptance.
- Gate T is in progress. Acceptance now maps AC-01 through AC-23, splits coaching/pronunciation/language/timer/scoring scenarios, and marks unresolved timer/disconnect boundaries, n=0 display, transcript retention, and numeric latency rules as open; raw audio/video persistence is prohibited.
- Earlier checkpoint: QA catalog v1.2.0 contained 102 cases; superseded by the current Gate T draft v1.2.1 with 108 cases, JSON/CSV aligned, manifest SHA-256 refreshed. Owner review is still required before contract freeze.
- Gate R remains conditional on T; Planner remains conditional; Executor and Gate V remain not started. Selected Gate V target is G4; G5 may begin only after G4 passes.
- Documentation validator and git diff check pass. QA catalog consistency check passes. Product tests and physical E2E were not run.


## 2026-11-07 Gate T acceptance update

- Added explicit AC-01 onboarding selection coverage, AC-13 manual pause/early-end/disconnect coverage, and AC-22 missing-evidence/comparison/zero-reference cases. Catalog is v1.2.1 with 108 cases.
- Reconciled QA evidence with the spec's no-raw-audio/video persistence rule, including checker evidence types and manifest schema. Human/device verification is live-observer + non-content telemetry; no raw media files.
- Removed the unapproved correction-frequency heuristic. Score eligibility minimum, `n=0` display, timer/disconnect boundaries and numeric thresholds remain open; no rule was inferred.
- Independent Gate T review passed with no remaining findings. JSON/CSV/Markdown parity, manifest SHA, Python syntax, SDLC doc validator, and git diff whitespace checks passed. No product tests or physical E2E were run. Gate T remains draft and Executor remains closed.
