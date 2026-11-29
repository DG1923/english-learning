# Voice Coach — Feature-first specification and acceptance review plan

**Date:** 2026-11-08  
**Status:** `FEATURE_SPEC_WORKPLAN__NOT_IMPLEMENTATION_AUTHORIZATION`.  
**Owner clarification:** “Tôi đã run với full luồng rồi chỉ là tầng các tính năng chưa clear nên tôi mới cần lên các tính năng kỹ.” The owner **reports having run the complete STT → LLM → TTS pipeline**. Therefore the objective of this workstream is **not to repeatedly prove that a basic pipeline can connect**, but to clarify **product features, deterministic behaviors, negative scenarios and independent acceptance oracles** before production implementation.
**Provenance:** This is an **owner-reported smoke baseline**; precise code SHA, hardware, TTS provider and direct log artifact for that particular full-path run were not supplied in this turn. Do not rewrite the narrower ML-07 report (which explicitly excluded Edge output) as if it disproves the owner's broader testing, and do not mark any unverified physical acceptance as PASS. Technical compatibility research remains available only when it answers a **specific feature blocker**.
**Roles:** this ChatGPT thread = planning/spec + independent review; external team = isolated experiments and future product implementation only when separately authorized by Gate E.

## 1. Definition of done: basic transport vs complete feature

| Level | What counts | Current understanding | Follow-up priority |
|---|---|---|---|
| L0 — pipeline smoke | STT transcript reaches LLM and output text yields TTS audible response in some tested setup | **Owner reports previously exercised**; exact run provenance unknown | **Do not demand redundant baseline rerun.** Reference existing evidence; request direct artifacts only for gate claims |
| L1 — feature behavior | Correct handling of natural talk, corrections, retries, interruption, level/topic, timers, errors | Not demonstrated by basic smoke | **Highest priority: define one feature at a time with examples, state and test oracles** |
| L2 — reliability and integration | Correct behavior under echo, duplicates, provider errors, disconnects, pause, cancellations and partial audio | Open until targeted evidence | Feature-scoped external test plans |
| L3 — release validation | physical Chrome/Win11 G50, defined p95, expert scoring, privacy/security, load | Not established by owner smoke | Gate V after separate implementation authorization |

A simple mic→LLM→audio demo **satisfies none** of the learner coaching, session lifecycle, evidence validity or security acceptance criteria by itself. Conversely, failing to attach the prior smoke log **does not warrant requiring a new generic pipeline minilab** just to write detailed feature specs.

## 2. Approved behavior is fixed — do not ask the owner again

- **Coaching first**, short natural conversation grounded in chosen topic; post-turn adaptive correction for meaning-altering error, minor errors aggregated later, **not interrupt mid-sentence**.
- **Correction + retry:** corrected utterance and short explanation, ask learner to repeat; after failed initial retry learner chooses **try again or continue**. English first; Vietnamese only on request.
- Onboarding learner selects current ability, AI adapts coaching but learner controls difficulty changes; AI suggests topic and learner can change it.
- Session length **5/10/15 minutes**, wall-clock includes AI/coaching and speech, **pausing freezes both dialogue/timer**. Start timer at first audibly produced tutor speech; when time expires finish a bounded active turn and acknowledge, no new prompt.
- Manual End = immediate, **no report**; confirmed network disconnect after owner-chosen **5s grace** = terminal no session resurrection/no report; normal expiry = visual-only structured coaching report.
- Six score dimensions, 0–100, one decimal; average only **valid** skill scores and show n/6, no fabricated pronunciation score until validated; insufficient speech (<60s valid learner speech) = ineligible; compare same topic/rubric, baseline and previous if eligible.
- Chrome Web Speech STT as **single authoritative learner transcript source** via replaceable interface, LiveKit for real-time media/agent, Ollama Qwen2.5 0.5B selected runtime. Current production target **Edge TTS**; Pocket18/Alba is **research preset only**, not a silently approved production switch.
- Windows 11 25H2 x64/Chrome Stable newest+previous/G50-W1..W4. No automatic PASS of Gate T/R/P/ADR/E/V based on these specs.

## 3. Feature packages — review one by one, then hand off tickets

| Priority | ID | Feature-level deliverable | Positive oracle | Negative/boundary oracle | Depends on |
|---|---|---|---|---|---|
| P0 | **FC-01** | Session & onboarding contract: level, topic, duration, first audible start | learner can select level/topic/duration; room ready; timer starts only on audible tutor reply | no timer on room join/LLM text/chunk alone; no auto level change | auth, ML-06 |
| P0 | **FC-02** | Authoritative turn and acknowledgment: final, turnId, STT epoch, duplicate guard | every valid Chrome final accepted exactly once with app-level ACK before tutor reaction | interim/replayed/stale finals, echo and wrong owner never create extra tutor turn | ML-01,ML-03 |
| P0 | **FC-03** | Natural full-duplex & interruption: speaking state, barge-in, playback cancel | learner interrupts while tutor audible; old response stops, new turn accepted | tutor echo/noise/backchannel never causes unwanted destructive interruption | ML-01,ML-02,ML-03 |
| P0 | **FC-04** | Coaching action policy per turn: severity × ability | only communication-impact errors corrected promptly after learner turn; AI remains topic-relevant | no false transcript-only pronunciation diagnosis or constant overcorrection | FC-02 |
| P0 | **FC-05** | Correction explanation, retry and learner control | corrected example + concise reason + learner repeat; after retry still wrong offer try again/continue | no infinite retry loop, unsolicited Vietnamese or forced difficulty change | FC-04 |
| P0 | **FC-06** | Timer, pause/resume, expiry, early end, reconnect | server state transitions atomic; 5s grace; bounded finish, report only on normal expiry | manual End/confirmed disconnect no report, late audio/turn cannot resurrect session | FC-01/02,ML-06 |
| P1 | **FC-07** | Visual coaching report and scored progress | evidence-linked 4 groups, six dimensions valid/N/A, weighted rubric, averages n/6, comparisons only comparable | no made-up pronunciation, score on <60s learner speech, incomparable delta or hidden rubric version | FC-04/05/06, QA L4 |
| P1 | **FC-08** | Failure recovery and degraded state | mic permission/restart/network/LLM/TTS unavailable surfaced clearly with bounded retry | no invented final, silent empty TTS, hidden fallback or infinite reconnect | ML-02/03/06 |
| P1 | **FC-09** | Auth, consent, retention/deletion & access | authenticated room/session identity, opt-in scopes OFF by default, expected disclosure and deletion | dev token endpoint cannot mint arbitrary room in production; no persisted raw learner audio | ML-06, security |
| P1 | **FC-10** | Accessibility, user controls, observability | Start/Pause/Retry/End controls usable, visible state, correlated privacy-safe timing metrics | no inert button, secret/raw audio logs, or synthetic evidence mislabeled physical | all |
| P2 | **FC-11** | CPU/server envelope and predictable latency under load | measured with co-located real components/4GiB constrained host; bounded queue/backpressure | no extrapolation from native 16GiB or isolated TTS RTF; no erased failed attempts | ML-04/05 |

These are **feature spec drafting priorities**, not implementation ticket approval. The owner may review complete packs as one batch; no new product choices should be requested for already decided behavior.

## 4. Minimum spec and tests required for each feature

Create one file `docs/voice-coach/features/FC-XX-<slug>.SPEC.md` (or one reviewed equivalent) containing:
1. **Goal and actor story**, user-facing success and excluded responsibilities.
2. **Owner-selected rules**, referencing the Decision Log; mark previously decided vs design proposal vs actual OPEN.
3. **Preconditions and input/output contracts** (IDs, turn epoch, state, permitted provider). For audio: distinguish text, encoded bytes, PCM queued, media published and physically audible.
4. **State machine and event ownership** (browser / FastAPI / LiveKit worker / model / audio output). Account for duplicate/stale/out-of-order events.
5. **Scenario set**: happy path, error, negative security/echo, timeout, reconnect/expiry and bad data. `Given / When / Then` expected outputs for each, plus required test layer `L1|L2|L3|L4`.
6. **Observable result**: logs, latency/failure denominator and user-visible fallback; never assert an unavailable metric.
7. **Definition of done**: approved acceptance oracles and QA reviewer; required future RED→GREEN artifacts; feature-specific external implementation ticket(s), exact branch/PR evidence later, rollback; any missing gates.

For every feature, ensure that one **failing-first** test exists for the silent-bypass failure mode, e.g. "agent speaks, user really interrupts and old audio continues" or "wrong user requests existing room". No production implementation or implicit Gate PASS.

## 5. First-pass scenario map and feature dependency order

```mermaid
flowchart TD
  B[Owner-reported pipeline smoke exists] --> F1[FC-01 session/onboarding]
  F1 --> F2[FC-02 authoritative turn ACK]
  F2 --> F3[FC-03 barge-in / echo / audio cancel]
  F2 --> F4[FC-04 coaching decision]
  F4 --> F5[FC-05 retry control]
  F1 --> F6[FC-06 timer/pause/exit/reconnect]
  F2 --> F6
  F5 --> F7[FC-07 review/score]
  F6 --> F7
  F3 --> F8[FC-08 recovery]
  F6 --> F9[FC-09 security/privacy]
  F1 --> F10[FC-10 controls/telemetry]
  F3 --> F11[FC-11 physical performance]
  F7 --> G[Gate T/R/Architecture/P review with exact traceability]
  F8 --> G
  F9 --> G
  F10 --> G
  F11 --> G
  G --> E{Separate owner Gate E Go/No-Go}
```

**Recommended handoff:** draft FC-01..FC-06 thoroughly first (one uninterrupted conversation including corrections, retry, barge-in and session end), then FC-07..FC-11. This resolves actual learner-facing ambiguity instead of repeatedly recreating generic provider benchmarks. Where code already supports the behavior, reuse its **observed** evidence; where actual runtime is unknown, ask external executor for a *targeted contract* test, not a wholesale re-run of the basic pipeline.

## 6. Immediate review examples (test oracles, not yet run)

| Scenario | Given | When | Then |
|---|---|---|---|
| SC-FC-03-01 | tutor speech audibly playing and browser STT active | learner clearly interrupts: “Wait, what does that mean?” | old audio canceled, exactly one accepted learner turn, new contextually relevant response; physical stop p95 method separate |
| SC-FC-03-02 | laptop output feeds microphone without human learner | AI voice or background noise induces STT-like text | no committed user turn or destructive false barge-in |
| SC-FC-04-01 | beginner makes error that changes intended meaning | learner ends turn | coach provides short direct correction + reason, then retry without changing difficulty |
| SC-FC-05-02 | learner retries once and still fails | response is evaluated | learner chooses retry again or continue; continuing never restarts same forced drill |
| SC-FC-06-01 | remaining session clock hits zero during an active utterance | late new final arrives after bounded active turn | session closes after short acknowledgment, no new tutor question or retry |
| SC-FC-06-02 | network flaps within 5-second grace | authenticated reconnect accepted | exact same active session only, no duplicated tutor or resurrected terminal room |
| SC-FC-07-01 | pronunciation audio scorer not validated | report requested on normal expiry | pronunciation N/A with reason; overall average valid skills only and show count |
| SC-FC-09-01 | another authenticated user tries to mint room token for owner | forged room ID sent | access denied; no token or room data leaked |

## 7. Scope and gates

- **Now:** owner directs **feature-level specification and test completeness**; existing full flow should be treated as previously demonstrated at smoke level **by owner report**.
- **Not now:** repeated model/runtime selection; re-running Pocket voice audition (Alba already selected for research); substituting provider; building product features in this documentation-only workstream.
- **Still required before production Gate E:** full Gate T feature oracle/method sign-off, evidence-backed Gate R compatibility and security/terms where relevant, owner-approved ADR, executable Gate P ticket DAG and separate owner Go/No-Go.
- **Gate V later:** physical/G50, p95, expert evaluation/privacy/security—not inferred from basic working pipeline.

**Current state:** `OWNER_REPORTED_FULL_PIPELINE_SMOKE`; `FEATURE_SPEC_GAP_PRIORITY`; `GATE_T_R_ARCHITECTURE_P_PENDING`; `GATE_E_NOT_AUTHORIZED`.
