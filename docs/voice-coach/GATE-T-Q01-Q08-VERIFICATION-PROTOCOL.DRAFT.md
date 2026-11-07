# Gate T v0.3 — Q-01..Q-08 Verification Protocol & Evidence Register (DRAFT)

**Date:** 2026-11-08
**Branch:** `feature/livekit-web-integration`
**Status:** `VERIFICATION_PROTOCOL_DRAFT__ALL_EXECUTION_NOT_RUN__INDEPENDENT_QA_PENDING`
**Input decisions:** owner explicitly selected **GT-01=B through GT-07=B**, recorded in `docs/documents/DECISIONS.md` and `ACCEPTANCE-V2.REVIEW.md`. Do not change selected values; do not imply they have been measured.
**Scope:** this artifact turns selected acceptance direction into executable QA research/measurement tasks. It is **not** evidence that network shaping, physical audio, scoring calibration or deletion was executed.
**Selected system:** Chrome Web Speech STT (single final authority; replaceable provider), LiveKit, Ollama Qwen2.5 0.5B, Edge TTS, local server approximately 4 GiB RAM. Do not add a local server STT model or reinterpret TTS as STT.

## 0. Gate boundary

**Gate T** freezes *methods, thresholds, evidence fields, and failure semantics*, after owner + independent QA approval. **Gate R** provides separate component integration/terms evidence. **Gate V**, after authorized code implementation, produces physical 200-attempt L3, barge-in and expert L4 evidence. The physical 200-turn test is not demanded in order to write a Gate T test protocol, but cannot be claimed complete from any mock/isolated spike. **Gate E is NOT AUTHORIZED.**

| QA package | GT owner-selected option | Main output | Review authority | Current evidence |
|---|---|---|---|---|
| Q-01 | GT-01 B | calibrated network profile / path coverage / 25+25×4 attempt plan | independent network QA | PROTOCOL DRAFT / NOT RUN |
| Q-02 | GT-02 B | attempted-turn schema, objective audio timestamps, censoring, p95/availability oracle | independent performance QA | PROTOCOL DRAFT / NOT RUN |
| Q-03 | GT-03 B | real intentional barge-in and echo negative-control scripts, observer method | physical-audio QA | PROTOCOL DRAFT / NOT RUN |
| Q-04 | GT-04 B | confirmed disconnect definition, five-second grace and race fault cases | backend/agent QA | PROTOCOL DRAFT / NOT RUN |
| Q-05 | GT-05 B | first-audible timer handshake and lifecycle truth-table | product + deterministic QA | PROTOCOL DRAFT / NOT RUN |
| Q-06 | GT-06 B | two-rater pilot/benchmark + skill evidence-validity rubric | independent language experts | PROTOCOL DRAFT / NOT RUN |
| Q-07 | GT-07 B | consent data flow, vendor notice, deletion and backup restore test contract | security/privacy reviewer | PROTOCOL DRAFT / NOT RUN |
| Q-08 | T-10 / traceability | Blueprint→AC→SC→oracle→ticket/evidence coverage | independent QA lead | PRELIMINARY MAPPING / NOT SIGNED |

## 1. Q-01 — Network reproducibility and path coverage (FIRST WIP=1 WORK ITEM)

### Fixed acceptance targets vs unverified mechanics

- **Selected:** G50-W1…W4 on Windows 11 25H2 x64, newest and previous Chrome Stable, exact model/patch IDs recorded; **50 attempted turns per row, 25 baseline + 25 constrained**.
- **Selected constrained target:** RTT **150 ms**, jitter **30 ms**, **1% random packet loss**, upstream **1 Mbps**, downstream **3 Mbps**; baseline is observed unshaped local network. These are test profile targets, **not measured data**.
- **Not yet specified/verified:** is 150 ms the total target RTT or added RTT; definition/distribution and target of jitter; packet-loss direction and random seed; shaping host/router/proxy, tolerance, traffic capture boundaries, browser-STT remote-service reachability. Explicit reviewer decision needed. **Never silently choose a default in a test run.**

### Topology inventory — map all network legs before shaping

```text
Chrome Windows host:
  Browser SpeechRecognition -> browser-recognition service (may be external; opaque endpoint)
  Browser LiveKit WebRTC media + signaling -> LiveKit service / agent
  Browser FastAPI HTTPS/WS -> backend API
Backend ~4GiB:
  Agent -> Ollama Qwen local or configured service
  Agent -> Edge TTS online synthesis service
  Agent -> FastAPI session/state and LiveKit
```

A browser devtools/network emulator or throttle setting may **not** shape the speech-recognition provider's private network path. A traffic shaper on only a server container may not affect WebRTC/Chrome recognition. Route coverage is a *test oracle*, not an assumption. Never log decrypted voice payload or raw audio.

### Candidate execution procedure (research task, no results claimed)

1. Freeze `run_id`, OS build, Chrome full version, browser STT mode, headset/speaker models, audio volume and mic permission, server RAM/CPU, LiveKit and Edge TTS configurations, code SHA. Verify the previous Chrome Stable release is actually installable and reproducible.
2. Document network topology, NAT/VPN/proxy and *which egress path* each service uses. Select a shaping point only after traffic path inventory; avoid interception that violates provider service terms.
3. Capture unshaped native profile: calibrated RTT/jitter/loss/throughput with packet *metadata* only; keep timestamps in a declared timebase. Do not record learner audio.
4. Apply chosen constraint **on the relevant paths**, freeze tool/version/seed/config. Measure **actual** RTT/jitter/loss/up/down and compare against the selected targets under QA-agreed tolerances. A 'configured 150ms' input is NOT evidence of measured 150ms.
5. Prove whether Web Speech remote recognition is affected by shaping using controlled real microphone utterance and browser STT event timings; if service path cannot be observed reliably, label `STT_PATH_UNVERIFIED`, not 'network profile calibrated'. Keep permissions and provider data boundaries respected.
6. Draft the run allocation: for **each** W1–W4 execute 25 baseline and 25 constrained attempted learner turns (200 total); label every attempted row with `network_profile`, `shape_verified`, `stt_remote_route_verified`. Do not execute 200 production physical runs at Gate T.
7. Independent QA reviews path inventory, tool reproducibility, tolerance, stochastic jitter/loss seed, timebases and device patch details; only then propose GT-01 acceptance-method freeze.

**Blocking rule:** if browser cloud STT service bypasses network emulator or its path cannot be characterized sufficiently, Q-01 is **BLOCKED** pending an approved alternative measurement topology. Do not reclassify a backend-only impairment as comprehensive Chrome STT resilience coverage.

### Q-01 evidence deliverables

- `q01-network-topology.md`: traffic-source/destination, path, shaping eligibility, opaque external provider marked unknown.
- `q01-profile-manifest.yaml`: tool/version, OS/Chrome patches, intended vs measured profile, direction, jitter/loss distribution, seed, calibration tolerance.
- `q01-path-verification.csv`: request/session IDs, clock source, network path, shaped yes/no/unknown, non-content observation, failure.
- `q01-review.md`: reviewer, decision revision, pass/block of *method only*, outstanding STT provider visibility limitations.

## 2. Q-02 — Performance oracles, failure/censoring and audio clock

### Owner-selected values

- **200 attempted real turns** total; 50 per W1…W4; split 25+25 baseline/constrained.
- **≤5% unsuccessful overall** = at most **10 unsuccessful of 200**, if all 200 attempts are valid and included.
- **≤10% unsuccessful per G50 row** = at most **5 unsuccessful of 50**; **≥45 successful measurable audible responses per row**. Both are enforced; pooled-only success is insufficient.
- From successful, calibrated real-device turn latencies, pooled p95 speech-end→**first actual audible** ≤**2 seconds**; p50/p95 also reported per G50 row and network profile. **10-second observation timeout** is a classification deadline, not the response-time target.
- Retain all failed, timed-out, missing or misrouted attempts in the **attempted ledger**; never substitute zero or drop rows to manufacture low p95.

### Candidate schema (protocol design, NOT runtime schema)

```yaml
run_id: string
attempt_id: string                # unique, immutable
code_sha: string
g50: G50-W1|G50-W2|G50-W3|G50-W4
network_profile: baseline|constrained
chrome_version: string
os_build: string
audio_input_output: string
browser_stt_provider: chrome-web-speech
speech_end_observer_ms: number|null
first_audible_observer_ms: number|null
observer_clock_id: string
provider_final_event_ms: number|null
turn_id: string|null
response_epoch: integer|null
status: success|stt_error|timeout|no_audio|wrong_turn|stale_audio|invalid_protocol
failure_reason: string|null
shape_verified: true|false|unknown
observer_attestation_id: string|null
```

**Rules:** `speech_end` is the learner's actual speech end, *not* browser STT final time; `first_audible` is at actual device/playback observer, *not* Ollama first token, Edge first chunk or LiveKit publish event. If observer clocks differ, estimate synchronization error and reject inaccurate subtraction. `success` requires correct correlated turn, a physically audible reply, and both valid timestamps. `invalid_protocol` is a documented attempt disposition, **not an automatic deletion**; reviewer decides inclusion before run and audits all exceptions.

### Candidate metric code semantics for independent unit fixtures

```text
attempts = count(all scheduled/initiated trial IDs, including failures)
successes = count(correct response + audible + trustworthy timestamps)
failures = attempts - successes
availability = successes / attempts
latencies_success_only = [(audible - speech_end) for successful attempts]
p95_method = MUST BE DECLARED BEFORE MEASUREMENT (nearest-rank or interpolation)
timeout10s = failures when no correlated audible response within 10s;
             never convert timeout to latency=0.
gate_v_latency_pass = full valid matrix AND all thresholds AND independently
                      signed timestamp/censoring policy.
```

**Important statistical caveat:** for n≈45 per device row, a p95 quantile is a high-order observation with large uncertainty. The owner selected numerical acceptance criteria, not a statistical confidence guarantee. QA must determine a predeclared estimator, handling of exact threshold equality/rounding, run independence, sample uncertainty and whether a larger follow-up run is required before release. Do not alter the owner's 200-attempt minimum without separate approval.

### Q-02 adversarial fixture scenarios (L1, do not count as L3)

| Fixture | Expected outcome |
|---|---|
| 200 attempts, 190 valid success, 10 failures, every row ≥45; measured pooled p95≤2s | Could satisfy **numeric** bounds **only** if profile and timestamps independently valid |
| 200 attempts, 189 success, 11 failures, p95=1s | FAIL availability despite fast successful subset |
| 200 attempts, pooled 191 successes but one G50 row only 44 successes | FAIL per-row requirement |
| 200 attempts, success events contain mixed browser/server clocks uncalibrated | BLOCKED timestamp integrity, no p95 PASS |
| Failed STT transcript absent; empty audio after TTS still marked success | FAIL (incorrect status); no fabricated success |
| Only 160 attempts due to Chrome previous Stable unavailable | BLOCKED missing mandatory matrix, not PASS |
| No response at 10s, later audio arrives after different `response_epoch` | timeout failure + stale audio defect, not later success |

### Q-02 evidence deliverables

`q02-ledger-schema.json`, `q02-metric-oracle-spec.md`, deterministic unit-fixture rows and expected results, timestamp-observer design (with measured sync tolerance), QA approved p95 estimator and censoring/error classification.

## 3. Q-03 — Barge-in/echo physical cohort

- **Selected specialized trials:** per audio route (USB headset vs built-in mic/speakers), 40 **intentional** real-human interruptions while AI audio truly audible + 40 **AI-only/noise** negative controls. Total **160 specialized trials**, not automatically part of 200 latency turns.
- Quiet/moderate-noise split evenly within each 40-trial cohort. Browser version allocation is still OPEN.
- `barge_in_success`: observed learner onset during AI audible speech, old playback actually stops, fresh valid turn accepted and handled. Rate ≥95% for owner-selected cohort.
- `stop_latency`: independent learner onset to actual old-audio silence at physical observer; p95 ≤500ms; do not substitute `session.interrupt()` callback timestamp.
- `echo_negative_success`: no fabricated learner turns on AI-only/noise control; ≥95%.
- **Physical constraints:** do not assume Chrome echo cancellation fully suppresses AI speech, and current browser code intentionally drops finals while AI speaking; neither 'drop all finals' nor 'accept all echoes' can satisfy both positive and negative oracles.
- **Q-03 remaining methods:** exact scripted utterance lengths, ambient dBA ranges/measurement method, device volume and distance, positive/negative classification of short 'uh-huh' backchannels, observer labeling/adjudication and timestamp setup. No L3 trial performed.

## 4. Q-04 — Disconnect/recovery five-second grace

**Selected:** transient transport disconnect -> grace of **5 s** pending server-confirmed disconnect; during grace suspend acceptance of new learner turns and stale playback; only the **same authenticated session** may recover before confirmation. After confirmation, old session is terminal, **no report** and cannot be resurrected. No duplicate responses in **100%** deterministic scripted tests; a *candidate* ≥30 fault-injection cases from selected option B require case-by-case review and evidence.

| Fault sequence (L1/L2 protocol fixture) | Expected invariant |
|---|---|
| brief link drop and reconnect before 5 s | same authenticated session may resume **if not terminal**, no duplicate |
| still offline after 5 s and server confirmed | terminal end, no auto report |
| reconnect at exactly grace boundary | deterministic server tie-breaker **OPEN**, never two active sessions |
| client leaves explicitly while disconnected | manual end highest priority once authenticated/accepted |
| disconnect and expiry race | confirmed disconnect wins over expiry, no report |
| duplicate disconnect/end notifications | idempotent final transition |
| browser STT `onend` but LiveKit room healthy | STT unavailable is **not** automatically a confirmed room disconnect |
| agent worker crashes and recovers | old ended session must not be silently revived |

**Q-04 OPEN:** what authoritative event begins grace, how delayed LiveKit events interact with server clock, debounce and retry of API transaction, cleanup deadline, reconnect-at-boundary policy, session continuation if browser STT failed separately. Observe synthetic fault injection only in L2, never call it physical pass.

## 5. Q-05 — Server authoritative timer and event races

- Owner-selected backend session record/deadline/reducer. **First genuinely audible tutor speech** begins time countdown only after observation/handshake; browser timestamp cannot be blindly treated as authoritative. Clock source and trusted ACK **OPEN**.
- Session duration: 5, 10 or 15 minutes; pause freezes timer **and** interaction; normal expiry shows **visual-only** report, while manual end/confirmed disconnect show **no auto report**.
- Priority: **manual end > confirmed disconnect > expiry > new turn**. No new retry/question after expiry; currently safe active turn may complete within **yet-unapproved** bound.

| Race fixture | Candidate oracle / review needed |
|---|---|
| Pause during AI audible playback | timer freeze and no new turns; whether resume previously audible chunk or cancel/restart is **OPEN** |
| Pause during learner STT interim | no committed final after paused boundary; pending active utterance handling **OPEN** |
| Normal expiry during learner turn | safe bounded current turn ends, no new coaching cycle; **exact bound OPEN** |
| Normal expiry during AI response | current active response may finish bounded; never new prompt |
| Expiry with queued but unaccepted retry | cancel queued retry, visual-only report |
| Manual end at exact expiry | manual end wins, no auto report |
| Confirmed disconnect at exact expiry | confirmed disconnect wins, no auto report |
| duplicate 'first-audible' or pause callbacks | no duplicate timer starts and no negative countdown |

**Q-05 OPEN:** authoritative first-audible observation, proof and clock synchronization, tie-breaker order for same-ms server events, active-vs-queued turn definition, maximum current-turn grace, pause playout semantics, background Chrome timer and expiry while reconnecting.

## 6. Q-06 — Scoring expert calibration and evidence honesty

**Selected:** 40-case pilot followed by 160-case target set for dual-blind expert adjudication, stratified across A1–B2 and topics; eligible per-skill target **MAE ≤10/100** vs adjudicated label and **≥90% of valid eligible scores within ±15 points**; inter-rater reliability and by-level reports. This is a **study-design target** with data collection **NOT RUN**.

- Exact interpretation whether 160 are additional to pilot or total is still **OPEN** for protocol freeze; do not invent a disjoint dataset or claim 200 distinct individuals.
- Minimum **60 seconds of valid learner speech**, but measurement source/eligibility oracle still OPEN. Browser transcript alone cannot establish valid acoustic duration/rhythm: if evidence not sufficient, dimension N/A or whole skill N/A pending agreed scoring validity policy.
- Six skills, five owner-approved subcriterion weight vectors (Fluency 40/35/25; Clarity 50/30/20; Grammar 45/35/20; Vocabulary 45/30/25; Natural Expression 40/35/25) and **pronunciation N/A unless independently acoustic-validated**. Overall mean only of available validated skills, `n/6`; `n=0` N/A.
- Before any validation: expert recruiting/level-topic sampling, independent consent and no persistent raw audio, anonymized text evidence, skill validity predicates, blinded rating guide, dispute threshold and adjudication rule, per-rater disagreement and score drift review.
- QA L1 fixtures: n=0, partial skills, rounding, consent OFF, <60s and invalid activity, zero baseline comparator, different rubric/topic. None can be assigned a PASS merely because documentation exists.
- **BLOCKER:** fluency/rhythm evidence and duration collection on browser-first STT without saving raw audio; expert calibration cannot simply substitute transcript-only pause guesses.

## 7. Q-07 — Privacy/consent/vendor/data deletion

**Selected:** just-in-time plain-language notice: Chrome Web Speech may process learner audio through browser vendor; Edge TTS sends **tutor-generated text** online. Separate transcript/report storage and calibration opt-in defaults **OFF**. Persisted opted-in text/report ≤30 days. Delete app-controlled live text/report stores/caches within **7 calendar days** after authenticated request. Proposed backup controls: deletion tombstone, restore-time suppression, rotation proof.

| Test oracle | Expected | Research still OPEN |
|---|---|---|
| consent OFF on initial voice start | no app text/report persistence, raw audio never persisted | inventory all DB/cache/log/frontend stores |
| calibration OFF, transcript storage ON | only consented storage, **no** calibration use | separate purpose, revocation semantics |
| user revokes storage/requests deletion | authenticated deletion within app SLA and stable tombstone | backup recovery/restore test, eventual backup expiry |
| old backups restored after deletion | deleted records **must not** reappear in active app state | tombstone storage lifecycle and backup propagation bound |
| cross-user deletion attempt | denied and auditable without leaking content | auth/room/session scope hardening |
| provider disclosure | accurately identifies external processing; no unsupported promise that Chrome runs offline | **separate verification of Edge TTS service terms/privacy; vendor controls outside app** |
| telemetry | no persisted raw microphone audio or consent-disabled transcript in traces | log redaction, retention and error capture inventory |

**Q-07 OPEN:** final notice language/consent UX, browser processing facts in supported Chrome builds, Edge TTS client/service terms, log retention, third-party subprocessors, backups propagation deadline. **External service deletion cannot be guaranteed by our app.**

## 8. Q-08 — Traceability and independent QA sign-off

Source precedence: latest owner-approved external Voice Coach Blueprint > Decision Log > synchronized acceptance v2 amendment > historical sources. **The external Blueprint must be available to the reviewer**; current mapping from repo excerpts alone is not a full source reconciliation.

| Scenario family | Requirements/source | Verification package | Executor ticket after Gate E authorization |
|---|---|---|---|
| STT/audio/final | AC-01,03,04,05,06,17; SC-01,03,04,17 | Q-01,Q-03,Q-04 | E-02,E-03,E-04 |
| Barge-in/echo | AC-02,07; SC-02,03 | Q-03,Q-05 | E-03,E-04,E-05 |
| Timer/disconnect | AC-13,15,18,21; SC-08,13 | Q-04,Q-05 | E-01,E-04,E-07 |
| Latency/capacity | AC cross-cutting; SC-16 | Q-01,Q-02 | E-05,E-09 |
| Scoring/coaching | AC-08..12,22,23; SC-05..07,14,15 | Q-06 | E-06,E-07 |
| Privacy/auth/accessibility | AC-16,19,20; SC-10..12 | Q-07 | E-01,E-08 |
| Fixed LLM/Edge TTS | AC-14, SC-09,18 | Gate R isolated SDK/terms compatibility separate from QA | E-05 |

**Review process:** independent QA matches each current Blueprint requirement ID to AC/SC mapping, executable positive + negative cases, evidence layer and version; sign unresolved entries; fail traceability if any mandatory requirement lacks independent oracle or is falsely satisfied by L2 while L3 required.

## 9. Evidence manifest and exact review exit

```yaml
artifact: gate-t-q01-q08-verification
status: DRAFT_NOT_RUN
decision_source: "GT-01..GT-07 Option B owner-selected on 2026-11-08"
code_sha: "<record exact branch SHA at test time>"
owner_selected_thresholds: "ACCEPTANCE-V2.REVIEW.md section 7"
qa_reviewer: null
methods_frozen: false
q01: {method_review: PENDING, real_network_calibration: NOT_RUN}
q02: {method_review: PENDING, timestamp_fixture_tests: NOT_RUN}
q03: {method_review: PENDING, physical_trials: NOT_RUN}
q04: {method_review: PENDING, fault_injection: NOT_RUN}
q05: {method_review: PENDING, state_races: NOT_RUN}
q06: {method_review: PENDING, expert_calibration: NOT_RUN}
q07: {method_review: PENDING, legal_privacy_audit: NOT_RUN}
q08: {method_review: PENDING, blueprint_traceability: PENDING}
gate_t: PENDING
gate_e: NOT_AUTHORIZED
```

To close Gate T: finalize all OPEN method details through reviewed decisions (no inferred values), obtain independent QA + privacy/security review as applicable, full external Blueprint traceability, then request **separate owner sign-off** on the exact complete acceptance contract revision. **Do not use this plan as a PASS artifact.**

## 10. Verified references and source observations

**Official documentation reviewed (public, not a pinned-runtime compatibility test):**

- [MDN SpeechRecognition](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition): limited browser availability; Chrome recognition can use a server-based recognizer, with audio sent to a remote service. `continuous` and `interimResults` are capabilities, not SLA/real-device evidence.
- [MDN Recognition error](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognitionErrorEvent/error): error classes include network, not-allowed, service-not-allowed, audio-capture, no-speech; error classification must not silently switch providers.
- [MDN SpeechRecognition results](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognitionEvent/results): interim hypotheses are mutable; final results are stable.
- [LiveKit Text input](https://docs.livekit.io/agents/multimodality/text/): incoming `lk.chat` text can interrupt speech and request a reply; **sending text is not a proven app-level ACK/idempotent logical commit**.
- [Existing previous acceptance](ACCEPTANCE-V2.REVIEW.md), [Gate T v0.3 owner-selected decisions](../documents/DECISIONS.md), [Implementation DAG](IMPLEMENTATION-DAG-V2.REVIEW.md).

**Current branch source-inspected facts, not L3 evidence:**

- `apps/web/src/features/voice/VoicePage.tsx`: `shouldDropFinalTranscript` blocks browser final while agent speaking and a grace period; browser final forwarded via `sendText(...,{topic:'lk.chat'})`; mic is also published to LiveKit.
- `apps/web/src/lib/speech/webSpeech.ts`: `interimResults=true`, `continuous=true` requested, onresult/error/onend handler set; catch around start can hide unsupported start failure.
- `apps/backend/scripts/livekit_agent.py`: optional server STT disabled if URL absent, uses Silero VAD and LiveKit agent; historical Pocket TTS and llama.cpp-oriented URL remain in worker.
- `apps/backend/src/english_learning_api/api/routers/v1/livekit_router.py`: explicitly **dev-only no-auth** token mint endpoint; mandatory production security fix remains in implementation plan, not accomplished here.

**All code and test results in this protocol remain `NOT RUN` for this work session.**
