# Voice Coach — ML-01..ML-06 spec review index and consistency audit

**Date:** 2026-11-08  
**Status:** `DOCUMENT_AUDIT_COMPLETE__OWNER_REVIEW_PENDING_FOR_ML03_ML06__EXECUTION_NOT_RUN`  
**Role:** planning/spec/evidence review only. Implementation and minilab runs belong to external owner-assigned process. This index does **not** confer Gate T/R/P/E/V PASS.

## 1. Owner review status and planned test coverage

| Minilab | Spec | Planned scenario rows | Owner decision | Execution |
|---|---|---:|---|---|
| ML-01 | [Chrome final→LiveKit, turn ACK, dedupe and barge-in](ML-01-BROWSER-STT-LIVEKIT-TURN-ACK-BARGEIN.SPEC.md) | 14 | **Owner-reviewed spec** (2026-11-08) | NOT RUN |
| ML-02 | [Edge TTS → streaming decoded PCM, cancel](ML-02-EDGE-TTS-STREAM-CANCEL-PCM.SPEC.md) | 12 | **Owner-reviewed spec** (2026-11-08) | NOT RUN |
| ML-03 | [Chrome STT retry/error/echo](ML-03-BROWSER-STT-RECOVERY-ECHO.SPEC.md) | 18 | **Draft awaiting owner review** | NOT RUN |
| ML-04 | [~4 GiB resource/capacity](ML-04-4GIB-RESOURCE-LOAD-CAPACITY.SPEC.md) | 18 | **Draft awaiting owner review** | NOT RUN |
| ML-05 | [Network and first-audible p95](ML-05-NETWORK-LATENCY-MEASUREMENT.SPEC.md) | 18 | **Draft awaiting owner review** | NOT RUN |
| ML-06 | [Token/auth/session 5s reconnect/timer races](ML-06-SESSION-SECURITY-RECONNECT-RACES.SPEC.md) | 22 | **Draft awaiting owner review** | NOT RUN |
| **TOTAL** | Six minilab specs | **102 planned test-case rows** | no collective owner approval | **0 executed in this workstream** |

Counts are **design scenario rows**, not 102 test executions, not unique real attempted turns, and not automatically part of the GT-01 G50 denominator. Some scenarios overlap; no case is silently double-counted for acceptance.

## 2. Cross-spec consistency audit

| Invariant | Status of document coverage | Blocker / owner impact |
|---|---|---|
| Chrome Web Speech is only final transcript authority; future pluggable STT interface | Covered ML-01,ML-03,ML-05,ML-06 | Provider event envelope and one-commit transaction still pending SDK/ADR review |
| LiveKit transports room/audio and text; `sendText` not equal to app-level ACK | Covered ML-01,ML-03,ML-06 | Agent text handler compatibility and ACK-before-response path not yet demonstrated |
| Ollama fixed Qwen2.5 0.5B and no local server STT within ~4 GiB host | Covered ML-01..ML-06 | Runtime integration and actual memory capacity not verified; do not repeat model selection benchmark |
| Edge TTS online audio requires decoding to PCM and epoch cancellation | Covered ML-02,ML-04,ML-05,ML-06 | Installed Edge/LiveKit versions, decoder, terms and physical stop remain unknown |
| 200 real attempted G50 turns, 25 baseline +25 constrained per row | Covered ML-03,ML-05 and Acceptance v2 | Network route, Chrome previous Stable availability, observer protocol and estimator remain OPEN |
| p95 speech-end→first physically audible ≤2s; fail ≤5% pooled / ≤10% row | Covered ML-02,ML-05 | Timebase calibration and complete physical trials NOT RUN |
| 40 positive +40 echo negatives per audio route and ≥95%/≤500ms targets | Covered ML-01,ML-03,ML-05 | Acoustic observer / trial mapping, noise and Chrome allocations OPEN |
| 5-second authenticated reconnect grace and session terminal idempotency | Covered ML-01,ML-03,ML-06 | Exactly-5s boundary and confirmation source OPEN |
| Server authoritative timer; first audible start; manual end > confirmed disconnect > expiry > new turn | Covered ML-06, acceptance and state v2 | Browser handshake credibility, pause audio and active-turn bounds OPEN |
| No persisted raw learner audio; opt-ins OFF by default; text/report 30d and deletion 7d | Covered ML-01..ML-06 as constraints; Q-07 covers detailed privacy | Vendor terms/backup propagation and audit log retention OPEN |
| Security: dev-only token endpoint is unauthenticated and accepts arbitrary room/user | Source-observed in ML-06; crossref ML-01 | **Production blocking defect; no remediation or deployment claim** |
| L1/L2 simulation cannot replace real L3 audio or independent expert L4 review | Explicit across specs | All L3/L4 Gate V metrics NOT RUN |
| Independent QA/owner pass needed before Gate T freeze, Gate E separately authorized | Explicit across specs | Gate T/R/P/Architecture/E remains PENDING/NOT AUTHORIZED |

**Review conclusion:** six specs are **planning-complete at the document-coverage level**, not verified or approved collectively. Their joint behavior is not yet proven; review source and runtime evidence against installed SDK versions and physical acoustic constraints before claiming readiness. There is no substitute for external independent QA and signed Blueprint traceability.

## 3. High-priority unresolved contracts to reconcile before dispatch

1. **App turn ACK:** prove which supported LiveKit integration point guarantees dedup/identity checking *before* creating a reply; clarify turnId/epoch correlation vs `lk.chat` default auto behavior.
2. **Simultaneous browser STT + WebRTC microphone:** prove there is no phantom turn from VAD, missing browser final during AI audio, or echo mistaken as a valid learner.
3. **Edge TTS stream/cancel:** verify encoded audio format in exact installed version, stateful decoder, PCM type/sample rate, per-response epoch cancellation and service/data terms.
4. **Network + timing:** confirm selected 150ms RTT vs additional latency, shape actual Chrome recognition service path, calibrate physical first audible, choose percentile estimator and censoring.
5. **Security/session:** decide precise 5s reconnection event/boundary, server state atomicity, token TTL/renewal and owner-derived room identity; dev token endpoint is not production safe.
6. **4 GiB capacity:** choose resource headroom/concurrency and queue limits **from actual external measurements**, not assumed supported user count.
7. **Scoring/privacy:** expert validity/consent, evidence for fluency timing vs transcript, legal/vendor notices, backup deletion SLA and full Blueprint/QA traceability remain Q-06/Q-07/Q-08 research tasks outside ML-01..06.

## 4. Minimum external-runner handoff package

```yaml
required:
  minilab_spec_id: ML-XX
  spec_revision_sha: "<exact blob SHA>"
  owner_review: "<approval / pending>"
  baseline_sha: "<exact branch commit>"
  pinned_versions: ["Chrome", "Windows build", "LiveKit JS/Python", "Ollama model digest", "edge-tts"]
  topology: "<machine/service placement and 4GiB accounting>"
  test_case_rows: "<complete planned/executed/skipped with reason>"
  logs: "<commands, exit codes, timestamp source, failures retained>"
  evidence_layer: "L1 | L2 | L3 | L4 separately"
  safeguards: ["no persisted raw learner audio", "no real user secrets", "isolation and bounded load"]
  owner_decisions: ["GT-01=B", "GT-02=B", "GT-03=B", "GT-04=B", "GT-05=B", "GT-06=B", "GT-07=B"]
  reviewer_verdict: "REVIEW_ACCEPTED_FOR_RESEARCH_SCOPE | CHANGES_REQUESTED | BLOCKED_MISSING_EVIDENCE | REJECTED"
```

**Current disposition:** ML-01 and ML-02 already owner-reviewed **as research specs**. ML-03..ML-06 need owner approval of handoff scope; all minilabs still `NOT_RUN`; production implementation is owned elsewhere and **Gate E NOT AUTHORIZED**.

## Owner authorization amendment — all six specs approved, external isolated execution allowed

**Effective owner decision 2026-11-08 supersedes earlier table owner-status columns:** ML-01..ML-06 are **ALL owner-approved as isolated research execution specifications** (14+12+18+18+18+22 = 102 planned scenario rows). **External isolated minilab execution is now authorized**, conditional on nonproduction isolation, runner/equipment manifest, safe resource limits, privacy/vendor/terms review and full case evidence. This ChatGPT workstream remains **planner and independent reviewer only**.

- [External isolated execution handoff](EXTERNAL-ISOLATED-MINILAB-HANDOFF-V1.md) provides per-run owner/environment manifests and review contract.
- [Gate T/R/ADR/P readiness batch](../GATE-TRAP-READINESS-REVIEW-BATCH.V1.md) preserves independent review and explicit gate PASS prerequisites.

As of this docs amendment, **no external run evidence is in the repository conversation, so all 102 cases are NOT RUN / NOT VERIFIED here**. Do not infer that an executor was assigned or a lab started. **Gate E remains NOT AUTHORIZED.**

## Evidence intake — ML02-20261108-R1/R2 independent review

An external runner submitted two identical Markdown copies of `ML02-20261108-R1` containing a corrected ML02-08 addendum. [Independent review](reviews/ML02-20261108-R1-INDEPENDENT-REVIEW.md) records `BLOCKED_MISSING_EVIDENCE` for broad ML-02 readiness: latest self-reported 4 PASS + 2 PASS-SYNTHETIC +3 BLOCKED_PROVIDER_TERMS +3 NOT_RUN, but test source/logs remain uncommitted/unuploaded and no independent reproduction occurred. Real Edge TTS, MP3 decoder/LiveKit emitter, physical audio and ~4GiB load were **not** verified. **No Gate R/T/E status changed.**

## Separate ML-07 hardware diagnostic — reported run review

ML-07 was **added later** as an isolated terminal smoke experiment and is not counted in the six approved ML-01..ML-06 cases (102 rows). [ML-07 independent review](reviews/ML07-20261108-EXECUTION-REPORT-INDEPENDENT-REVIEW.md): external report claims browser-final→local Qwen response, cold/warm Ollama timings and eight deterministic tests; case ledger **7 narrow PASS, 3 PARTIAL, 5 NOT_RUN, 1 BLOCKED_PROVIDER_TERMS** (16). No test source, raw logs, redacted metrics JSON or immutable research HEAD supplied for independent reproduction; no Edge TTS call/audio, no 4GiB test, no LiveKit. **Report reviewed, not full ML-07/ML-02/ML-04 PASS; gates unchanged.**
