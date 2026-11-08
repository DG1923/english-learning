# START HERE — One-shot external agent execution runbook for ML-01 and ML-02

**Version:** 1.0 — 2026-11-08  
**Owner authorization:** isolated non-production minilab execution **ML-01…ML-06** approved, including temporary research-only harness code. **Gate E product implementation is NOT AUTHORIZED.**
**Owner expectation:** After the user issues `START ML-01` or `START ML-02`, the external agent must **execute the research plan autonomously**, without returning a questionnaire about choices already frozen. If hard security/privacy/permission/capability prerequisites cannot be satisfied, return a precise **BLOCKED** report, not fake results or a request to bypass controls.
**Who executes:** external coding/research agent in an environment with repo + runtime + approved lab access. **This ChatGPT planning/review workstream is documentation/reviewer only.**

## 0. Single-line launch

In the external implementation agent (with GitHub repo/worktree and authorized isolated lab access), submit:

```text
START ML-01. Follow docs/voice-coach/minilabs/START-HERE-EXTERNAL-AGENT.RUNBOOK.md and the approved ML-01 spec exactly. Execute autonomously in an isolated nonproduction branch, gather evidence, and return the review package. Do not ask for already-approved choices; report BLOCKED only for genuine prerequisites that cannot be met. No product code, production merge, deployment, Gate PASS or Gate E.
```

For the next minilab:

```text
START ML-02. Follow docs/voice-coach/minilabs/START-HERE-EXTERNAL-AGENT.RUNBOOK.md and the approved ML-02 spec exactly. Execute autonomously in an isolated nonproduction branch, gather evidence, and return the review package. Do not ask for already-approved choices; report BLOCKED only for genuine prerequisites that cannot be met. No product code, production merge, deployment, Gate PASS or Gate E.
```

For any remaining approved minilab, replace ML-01 with `ML-03` through `ML-06` and follow its specific spec. **Never interpret the phrase “START” in ChatGPT documentation/review chat as a tool call automatically running code**; it is the instruction the owner pastes into a separate executor.

## 1. Mandatory preflight — inspect, then act without questionnaire

**Priority order:** latest owner-approved Blueprint + Decision Log; six owner-approved minilab specs; this runbook and external isolated handoff; current repo source; historic benchmarks as evidence only. Resolve any older `DRAFT` banner vs latest owner approvals in favor of latest append-only decision. Record mismatches; do not overwrite historical entries.

1. Open `AGENTS.md`, `docs/voice-coach/README.md`, `docs/documents/DECISIONS.md`, `docs/voice-coach/minilabs/EXTERNAL-ISOLATED-MINILAB-HANDOFF-V1.md`, chosen `ML-XX…SPEC.md`, `docs/voice-coach/GATE-T-Q01-Q08-VERIFICATION-PROTOCOL.DRAFT.md`.
2. Check Git branch and exact HEAD, user-owned uncommitted work, available shell, OS, tools and device access. **Never stage, reset, overwrite or stash someone else’s work**. If checkout cannot be isolated safely, create worktree or nonproduction clone; if impossible, mark `BLOCKED_ISOLATION`.
3. Create isolated research branch/worktree named `research/voice-coach-ml01-<date-or-run-id>` or `research/voice-coach-ml02-<date-or-run-id>` from `feature/livekit-web-integration` at captured base SHA. If branch naming collides, append a fresh local suffix. No code changes to `feature/livekit-web-integration`, `main`, staging or production deployment branch.
4. Inspect preexisting source and search pinned SDK APIs **before writing temporary harness**. Repo commands from `AGENTS.md` are baseline instructions, not proof the runtime is working. Check current `Makefile`/scripts rather than assuming `pnpm dev`.
5. Verify runner has permitted test accounts, runtime/container, microphone/speaker for physical tests, provider access/terms, and authority to run isolated network/load probes. **Never request production secrets**, use synthetic or explicitly consenting lab speech only; secrets remain local, redacted.
6. Execute only test portions safely supported by environment. If no physical Windows Chrome audio hardware, still perform L1/L2 experiments but mark L3 `NOT_RUN`, never claim physical Gate 50 PASS. If online Edge TTS/provider usage is restricted or unapproved for the lab, use deterministic decoder test fixture only and mark live provider integration `BLOCKED_PROVIDER_TERMS`.
7. Pre-register intended evidence case IDs and stop conditions; generate reproducible run ID and immutable manifest **before** inspecting outcomes. Avoid retry-until-green.

### Fixed defaults — DO NOT ask owner to rechoose

| Question | Decision/default for experiment |
|---|---|
| Model | Ollama **Qwen2.5 0.5B**, pinned digest from lab; do not compare/reroute to llama.cpp |
| Voice transport | LiveKit native room/agent/text APIs at exact installed version |
| Learner transcript source | Chrome `SpeechRecognition` only; `SttProvider` abstraction; **no server ASR fallback** |
| Tutor voice | Edge TTS online, subject to provider terms and consent; **not Pocket** |
| Host resources | historical ~3917 MiB/3 vCPU WSL is **reference**, measure actual topology |
| Scope | temporary isolated experiment/test harness only; no changes to canonical production paths/feature defaults |
| Test discipline | WIP=1, fail-first negative cases, complete successes/failures/skips; `make check` after relevant test changes if runnable |
| Data | no persisted raw learner audio, no user credentials in logs; independent opt-ins OFF |
| Verification | L1 unit != L2 integration != L3 physical != L4 expert; missing layer remains `NOT_RUN` |
| Gate status | T/R/Architecture/P pending until reviews; **Gate E NOT AUTHORIZED** |

**Open parameters are research variables, not reasons to ask again:** attempt compatible API candidates in a strictly bounded order, measure, document trade-offs; leave product-level selection `OPEN_FOR_ADR` where evidence cannot decide. Examples: ACK route, TTS buffering, retry policy, network emulator and concurrency cap. Do not make up final values.

## 2. ML-01 executable plan — STT and turn ACK/barge-in

**Spec:** `ML-01-BROWSER-STT-LIVEKIT-TURN-ACK-BARGEIN.SPEC.md` (14 cases, already owner-approved as isolated research spec).

**Phase 01A — baseline:** record exact SDK versions, Chrome build if available, `webSpeech.ts`, `VoicePage.tsx`, `livekit_agent.py`, `livekit_router.py` current behavior, room topology and source SHA. Show `sendText(...{topic:"lk.chat"})` completion is a transport event, not an application TurnAck. Identify recognizer suspension/drop-grace and unauthenticated dev token baseline as risks. Use only local isolated rooms and nonprivileged dev identities.

**Phase 01B — fail-first deterministic cases:** create temporary harness under a lab-only directory (e.g. `experiments/voice-coach/ml01/`) **inside research branch only**. Exercise `ML01-01..08` and `ML01-12..14`: final vs interim, duplicate turnId/replayed ACK, stale STT epoch, unknown/late ACK, recognition error, forged identity against isolated **dev-only** endpoint, terminal event races and isolated resource observation. Tests must be tied to observed SDK calls, not invented ACK behavior. Store red/green command results and negative controls.

**Phase 01C — compatible supported API options:** inspect documented current LiveKit text input / reliable channel APIs. Compare spec options A, B, C; perform the smallest feasible **nonproduction** integration that can prove (or refute) pre-response auth/idempotency and app-level TurnAck. If SDK lacks needed hook, record `BLOCKED_API_CONTRACT`, describe alternatives and evidence. No custom SFU/media pipeline or dual authoritative STT.

**Phase 01D — physical tests only if real rig available:** for `ML01-09..11`, use real consenting learner, Chrome actual mic, audible output, independent observer, USB headset and built-in speakers as available. If not available label `NOT_RUN_L3`. No pre-recorded browser fake mic as proof, and no raw learner audio files. Full Gate V 160 specialized barge-ins and G50 200 turns remain separate later requirements, not mandatory in a research-only L1/L2 lab.

**Phase 01E — report:** case disposition `PASS_FOR_TEST_SCOPE|FAIL|BLOCKED|NOT_RUN`, exact code/SDK SHA, sample counts, observed logs, recommended compatible ACK strategy and unresolved risks. **STOP for independent review** before turning to another WIP item.

**ML-01 hard stops:** real user/production token scope, unauthorized arbitrary room probes, test needs another server STT engine, unintended source branch changes, or inability to isolate agent from real rooms.

## 3. ML-02 executable plan — Edge TTS streaming/cancel/PCM

**Spec:** `ML-02-EDGE-TTS-STREAM-CANCEL-PCM.SPEC.md` (12 cases, already owner-approved as isolated research spec).

**Phase 02A — baseline:** inspect installed `edge-tts` and LiveKit Agents Python versions, `infra/tts/edge_tts.py` and `scripts/livekit_agent.py`, actual codec, format, output sample rate/channels, synthetic fixtures available. Source-observed currently buffers bytes and catches exceptions; LiveKit agent uses PocketTTS. These observations do **not** prove production Edge integration.

**Phase 02B — fail-first decoder/cancel tests:** isolated lab-only harness under `experiments/voice-coach/ml02/` on **research branch only**. First implement deterministic `ML02-03..06`, `ML02-08`, `ML02-11` tests: split codec frame across chunks; truncated/malformed encoded stream; cancel before bytes, cancel with decoded queue, network error, stale epoch after pause/end. Ensure encoded MP3 is **statefully decoded** and no raw MP3 is mislabeled PCM; error cannot silently turn into success `b""`.

**Phase 02C — supported integration proof:** when online service terms permit lab experiment, attempt Edge encoded streaming→stateful decoder→actual supported LiveKit PCM emitter; test `ML02-01,02,07,09,10,12` according to available real audio/network/resources. Record TTS first encoded byte, first decoded PCM, LiveKit published audio and **separately physically first audible** if a real receiver/observer is present. A client `stream()` returning chunks is not enough. Compare sentence/phrase vs whole-answer buffering only as isolated research; no production chunk policy selected.

**Phase 02D — constrained resource/error probe:** use bounded load, capture actual co-located RSS/CPU/queue, cancel cleanup and Edge failure; **avoid host OOM**, over-quota requests, production users or storing voice. If provider terms cannot be assessed, stop external provider activity and report `BLOCKED_PROVIDER_TERMS`, while keeping local unit fixtures labeled.

**Phase 02E — report:** exact sample format/decoder, SDK API evidence, pass/fail case ledger, cancellation timeline and queue bounds, capacity and terms limitations, recommended ADR and independent review request.

**ML-02 hard stops:** codec unverifiable/mismatched, unbounded memory, network provider terms unverified, uncancellable stale audio while claiming cancellation PASS, secret or raw learner speech retention.

## 4. Agent continuation / zero-question behavior

Agent MUST **not ask**: “Which model?”, “Which TTS?”, “Which STT?”, “Which branch?”, “Should I start?”, “Can I run ML-01/ML-02?”, “Do you approve isolated minilabs?”, “Should I use LiveKit?”, “Should I create tests?” — already resolved in explicit owner decisions and this runbook.

Agent SHOULD:
1. Detect tools/environment, use current repo and approved branch to create a safe isolated research worktree.
2. Derive safe reversible details without user involvement. For optional fixture data, synthesize original nonsensitive text and deterministic audio test bytes.
3. Finish all feasible L1/L2 tests, explain any L3 not run and provider/SDK uncertainty.
4. Ask the owner **only if absolutely necessary to proceed safely** because of an unavailable credential/permission, legal vendor terms, missing hardware, unprovided protected third-party access or an actual **new product decision** not delegated to research. Otherwise return a `BLOCKED` report with actionable setup requirements rather than spinning.
5. Never ask for owner authorization again for the **already approved isolated scope**, but require separate Gate E Go/No-Go before production implementation.
6. Do not create claims that tests passed unless actual executor commands exit successfully and evidence is saved.

## 5. Minimum final response required from executor

```text
MINILAB: ML-01 or ML-02
STATUS: COMPLETE_FOR_RESEARCH_SCOPE | COMPLETE_WITH_FAILURES | BLOCKED | PARTIAL
RUN ID / BASE SHA / HEAD SHA / LAB BRANCH:
ACTUALLY EXECUTED: [test IDs and commands]
RESULTS: passed / failed / blocked / skipped, with denominator
L1/L2 evidence: linked logs
L3 evidence: linked calibrated physical logs OR NOT_RUN
SECURITY/PRIVACY/PROVIDER: reviewed/blocked
FINDINGS: reproducible, scoped
FILES CHANGED: isolated branch only
UNRESOLVED: precise evidence gaps
REVIEW REQUEST: link to immutable run report/PR (if available)
GATE EFFECT: research evidence only, Gate T/R/P/Architecture pending, Gate E NOT AUTHORIZED
```

If toolchain unavailable, the agent returns an **honest no-run blocker** with exact failing command and environment/setup instructions; never answers with a generic “please provide details” questionnaire.

## 6. Full six-minilab path

Once ML-01 and ML-02 research reports are independently reviewed, follow the other owner-approved specs in order:

```text
ML-03 Browser STT Recovery & Echo
ML-04 4 GiB Resource & Load
ML-05 Network & Physical Audible Latency
ML-06 Session/Auth/5s Reconnect & Timer
```

Use the [consolidated external handoff](EXTERNAL-ISOLATED-MINILAB-HANDOFF-V1.md) and [Gate T/R/ADR/P readiness review](../GATE-TRAP-READINESS-REVIEW-BATCH.V1.md). Do not self-approve gates or continue into production E tickets.

## 7. START ML-07 — terminal hardware smoke (owner requested)

The owner requested a terminal-driven **STT→LLM→TTS hardware diagnostic** before production implementation. The [ML-07 spec](ML-07-TERMINAL-STT-LLM-TTS-HARDWARE-SMOKE.SPEC.md) defines an executable output to be built by the external research agent. Paste the `START ML-07` kickoff from that spec to the coding agent. Unlike ML-01..ML-06, ML-07 is an **incremental isolated diagnostic** added by the owner's new request; execution remains external-owned, and the resulting terminal CLI/source must be separately implemented, run and reviewed.

**Critical:** real Chrome Web Speech recognition is a browser API, so a tiny localhost Chrome mic page sends final transcripts to a Python terminal host; do not silently replace it with a different terminal STT provider. Use fixed local Ollama `qwen2.5:0.5b`, Edge TTS only after external-provider terms/privacy review, and non-content CPU/RAM/latency logs. Report `NO_LIVEKIT_DIAGNOSTIC` (the first hardware smoke deliberately excludes LiveKit) and `NOT_RUN` for any unavailable physical/4GiB tests. All previous gate constraints apply; Gate E remains NOT AUTHORIZED.
