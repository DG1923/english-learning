# VOICE-001 SDLC Handoff

**Updated:** 2026-11-07  
**Status:** Owner approved Spec/Gate A complete and transition to Gate T; T in progress; R/P conditional; pre-Executor.  
**Current branch:** `feature/livekit-web-integration` (verify before resuming).  
**Requirements source:** `docs/documents/voice-speaking-coach-production-spec-v2.md` v2.0.4-draft; owner choices are recorded in `docs/documents/DECISIONS.md`.

## Confirmed owner decisions

- Product vision is Coaching First. `docs/documents/DECISIONS.md` supersedes earlier chat choices; its `BLOCKED` and `Not yet approved` entries remain active gate states.
- Fixed tutor model: Qwen 2.5 0.5B served through Ollama. This supersedes the earlier same-day llama.cpp choice.
- Use LangChain + LangGraph for tutor API calls, turn orchestration and traceability; do not use direct provider SDKs for this path.
- Gate 30: Overall is the mean of valid, validated skill scores with an explicit `n/6`; `n=0` → `N/A` remains a draft acceptance interpretation for Gate T review.
- Gate 36: learner fully controls difficulty; AI only suggests and never automatically changes it, even mid-session. This supersedes Gate 6 automatic adaptation.
- TTS direction: Edge TTS via the existing Python `edge-tts` adapter is the candidate; online-service data boundary, terms, streaming/cancellation and latency are not validated.
- Gate 50: Chrome Desktop Stable browser-provided STT; browser cloud processing is allowed. Current test host: Windows 11 Home x64 build 26200. Record exact Chrome build, language and observed provider/mode per run; other browsers are outside initial scope.
- First Gate V target is G4 private pilot. G5 verification may start only after G4 PASS and requires separate owner approval.
- Keep issue tracking local only; WIP=1. Do not create or update GitHub issues.
- Before execution, pass Spec → Acceptance → Research/reuse → Planner. During execution, use OpenCode/Muse 1.3 via Orca and verify the actual model in the run.
- Do not treat mocks, injected transcripts, UI state, or HTTP 200 as real voice E2E evidence.

## Artifacts updated

- `AGENTS.md`: local SDLC gates and current Ollama/LangChain/LangGraph decisions.
- `ROADMAP.md`: phase state and capability audit.
- `docs/acceptance/VOICE-001.md`: AC-to-scenario mapping and real/mock boundary.
- `docs/research/VOICE-001.md`: repository/API research, runtime minilab, reuse decision, and unresolved compatibility spike.
- `docs/tasks/VOICE-001.md`: conditional ticket DAG and skill routing.
- `docs/scenarios-testing/voice-agent/voice-agent-qa-pack/`: model tests changed from Qwen/LFM switching to fixed Ollama enforcement; stable MODEL-01…04 IDs preserved; PERF-01 is one-model.
- `docs/tickets/voice-v2/adr-005-qwen-ollama-draft.md`, `adr-010-edge-tts-draft.md`, `e2e-scenarios.md`, `real-audio-slices.md`, WS-B/WS-D drafts.
- Root `progress.md` is the status summary.

## Remaining gates before Executor

1. Finish Gate T review and resolve remaining acceptance details; Gate A is owner-approved complete for transition. Preserve pending decisions and do not freeze T until owner approval.
2. Reconcile and approve the production spec and acceptance contract, including unresolved mock/real boundaries, thresholds, rubric and privacy/retention details. Close Gate A only after its blocking decisions are resolved.
3. After Gate T passes, complete Gate R spikes: LangChain + LangGraph → Ollama and LiveKit Agents 1.8.10 streaming/cancel/errors/metrics/trace; Edge TTS service terms/privacy/streaming/cancel/errors/latency; browser STT feasibility. Do not silently fall back to provider SDKs or another tutor model.
4. Review package licenses/security/maintenance and freeze exact dependency versions; update research decisions from `BLOCKED` only with evidence.
5. Revalidate the DAG and exact ticket scopes after Gate R/T. Dispatch one ticket only after the ticket has expected RED, commands, evidence fields, and owner approvals.
6. Check OpenCode/Muse 1.3 model selection via Orca before dispatch. `poteto-mode` and `setup-pstack` skills are present, but pstack `/ps-*` lifecycle commands are not callable here; do not claim those commands ran.

## Environment caveat

An exploratory `uv run --project apps/backend python -c ...` was used to locate installed interfaces. `uv` reported repairing `.venv` (`uninstalled 2 packages`, `installed 1 package`) and warned about a missing `RECORD` file. No source changes were made by that command; inspect the ignored environment if subsequent imports fail.

## Workflow capability check

- Global skill files exist at `C:/Users/odpai/.agents/skills/poteto-mode/SKILL.md` and `C:/Users/odpai/.agents/skills/setup-pstack/SKILL.md`; the current skill catalog also exposes Superpowers, `find-skills`, and `research`.
- `Get-Command pstack,ps-start,ps-resume,ps-doctor -ErrorAction SilentlyContinue` returned no commands. A directory check found no `ps-*` skill folder in the global or project `.agents/skills` roots. Treat `poteto-mode` as its own installed skill; it does not establish that the documented pstack `/ps-*` lifecycle is available.
- This is a local capability check for the current host; repeat it after installing or enabling pstack.

## Latest phase review checkpoint (2026-11-07)

- Re-read the pipeline, quality-gate, autonomous-execution, skill-routing, and operating-contract instructions against `DECISIONS.md`, the v2.0.4-draft production spec, acceptance contract, roadmap, research, and local ticket DAG.
- Owner amendments resolve Gates 30/36/50 product choices. Edge TTS is selected but not technically validated. Raw audio/video persistence is prohibited. E2E-06 was revised; acceptance remains a Gate T draft.
- `python docs/agent-sdlc-instructions/scripts/validate_docs.py` — exit 0 (`PASS` for instruction-pack structure/examples only).
- `git diff --check` — exit 0. Git printed line-ending conversion warnings for dirty files; no whitespace errors were reported.
- These checks validate documentation/whitespace only. They do not pass Gate A, freeze Gate T, verify code, or count as product tests.
- Owner action still required: review and approve the Gate T acceptance contract after remaining oracles/thresholds and mock/real boundaries are explicit. Keep Executor closed until A/T/R/P pass.

## Current Gate T checkpoint — 2026-11-07

- QA catalog v1.2.1 / 108 cases. JSON/CSV/Markdown parity and manifest SHA-256 verified.
- Coverage now explicitly includes onboarding, pause preserving remaining time, early-end/disconnect without report, score suppression, eligible-reference comparisons and zero-reference percent handling.
- Raw audio/video capture and persistence are prohibited in QA evidence. Gate checker and manifest evidence types use live observer attestation plus non-content traces.
- Remaining OPEN items include `n=0` display, scoring eligibility minimum, comparability/availability UI, timer start/pause/disconnect boundaries, expiry handoff and numeric thresholds.
- Independent Gate T review found no remaining findings. SDLC doc validation and `git diff --check` passed; catalog/manifest parity and Python syntax passed. No product tests, real-device E2E, Executor work, or Orca dispatch was performed in this Gate T pass.

## Orca run note

`orca orchestration check --run run_757eef016ec8` returned `consumer_fenced`: this caller is not bound to that run's Orca session. Orca reported that nothing changed. Check that run from its bound session; do not start a replacement from this workspace based on the failed check.

No implementation, E2E, QA catalog test, or release verification was run in this pre-Executor pass.

### 2026-11-07 owner amendment follow-up

- Gate 30 mean/count and Gate 36 learner-controlled difficulty are incorporated; `n=0 → N/A` remains explicitly draft pending Gate T.
- Gate 50 selects Chrome Desktop Stable with browser-provided STT, including cloud processing; the primary test OS is the current Windows 11 x64 host. Exact runtime versions/provider are recorded per physical run. No Executor dispatch is allowed before T/R/P pass.
- Review follow-up corrected STT placement assumptions and AC-21…23 coverage. Server receives continuous WebRTC audio, browser provides STT, and server performs VAD/turn detection.

### 2026-11-07 Gate 50 amendment

- Gate 50 owner choice: Chrome Desktop Stable; free browser-provided STT may use browser-hosted cloud processing. Current observed run host is Windows 11 Home x64 build 26200; record exact browser/provider/version per run. Other browsers remain outside initial scope.
- Updated the spec, acceptance contract, research, roadmap, planner and QA pack. Browser STT and server VAD are separate; the server still receives real WebRTC audio. AUD-03 rejects manual/injected transcripts but accepts provenance-checked Chrome recognition events alongside real audio/VAD evidence.
- Gate A phase is owner-approved complete for transition. Gate T remains in progress with scoring, privacy/retention, timer/handoff, latency and oracle details pending. Executor remains closed pending T/R/P.
