# ML-02 independent evidence review — submitted run ML02-20261108-R1 + corrected addendum

**Review date:** 2026-11-08  
**Reviewer role:** planning/spec + independent evidence review only; no product implementation.  
**Input:** two user-submitted Markdown reports (byte-identical SHA-256 `1d13c6917b6e0fac48ec9bdeb1af6dccf88287ed1fff105227ea96f981953d44`); report claims a local/uncommitted research branch `research/voice-coach-ml02-2026-11-08`, base/head `0f972fd024452669e0861d09137d842fb5f0cd5c`; `ML02-RUN-MANIFEST.yaml` plus local harness/log files. **No harness, logs, or executable test files were uploaded**; no independent reproduction/command execution was performed.
**Spec:** [ML-02](../ML-02-EDGE-TTS-STREAM-CANCEL-PCM.SPEC.md) blob `b4401c3cc52633e4fcaab18c8ae343d7929c9b0c`.
**Review verdict:** `BLOCKED_MISSING_EVIDENCE` for integration-level ML-02 readiness; submitted report is **provisional L1-synthetic evidence claim only**. Does not pass Gate R, T, Architecture, P, E or V.

## 1. Consolidated case ledger (addendum supersedes R1 summary)

| Case | Reported latest status | Reviewer assessment |
|---|---|---|
| ML02-01 | BLOCKED_PROVIDER_TERMS | no external Edge stream; only text chunk probe |
| ML02-02 | BLOCKED_PROVIDER_TERMS | no live phrase decode or service |
| ML02-03 | PASS-SYNTHETIC-FRAMING-ONLY | reported framing at 64 split positions; not real MP3 decoder |
| ML02-04 | PASS-SYNTHETIC-ERROR-CONTRACT | typed errors for synthetic input; not actual MP3/PCM fidelity |
| ML02-05 | PASS | reported fake-clock pre-cancel, no physical validation |
| ML02-06 | PASS | reported cancel epoch 7 with 5 queued frames; fake queue only |
| ML02-07 | NOT_RUN_L3 | no independent audible observer/human interrupted speech |
| ML02-08 | PASS (R2 correction claim) | R1 had vacuous oracle; R2 reports real cap helper and policy invoked with red/green, **unverified until artifacts supplied** |
| ML02-09 | NOT_RUN_LOAD | ~16GiB actual host, tiny synthetic queue test does not measure 4GiB co-located load |
| ML02-10 | NOT_RUN_L3 | no Edge→LiveKit→Chrome first-audible or overlap |
| ML02-11 | PASS | reported stale-epoch drop/resume in test double |
| ML02-12 | BLOCKED_PROVIDER_TERMS | no current primary provider terms/privacy sign-off |

Latest self-reported total: **4 PASS + 2 PASS-SYNTHETIC + 3 BLOCKED_PROVIDER_TERMS + 3 NOT_RUN = 12 cases**. This is not 6 real TTS passes or 12 executed integration tests. No test code/log verification by this reviewer. The original R1 “6 PASS” line is explicitly superseded by addendum.

## 2. Findings

- **F-01 / HIGH / evidence integrity:** R1 `t08_network_errors` cap check was vacuous (`buffered=0`, never updated); reported R2 correction creates `BoundedIngress.append()`, `IngressCapExceeded`, `RetryPolicy.run()` and red/green logs. Without current source and logs, reviewer cannot confirm R2 verdict. **Action:** external runner commit research-only harness + red/green logs on isolated branch or submit readable files with immutable checksums; rerun exact command with exit codes.
- **F-02 / BLOCKER / Edge TTS legal/provider:** real service calls not attempted because provider terms/privacy and authorization remain unreviewed. Independent legal/privacy reviewer must resolve permitted lab use. **Action:** attach relevant primary provider terms and explicit data-flow/disclosure assessment; do not silently call provider without permission.
- **F-03 / BLOCKER / real codec and integration:** synthetic framing is not MP3 parsing or stateful MP3→PCM decode. LiveKit Agents 1.8.10 / edge-tts 7.3.1 are lock pins, not installed runtime; no decoded PCM into LiveKit emitter. **Action:** install exact isolated versions and produce API trace; validate real decoder fidelity with permitted verified material and frame split tests. External Edge service proof only after F-02.
- **F-04 / HIGH / real barge-in/audio:** no physical first-audible or last-audible timestamps, cancellation propagation or Chrome playout. **Action:** plan/perform approved L3 with consenting learner and independent observer, label not-run until then. Do not treat fake clock as p95≤500ms.
- **F-05 / MEDIUM / capacity:** 16GiB unbounded host synthetic queue test, `tracemalloc` 88140 B and no RSS/CPU cannot establish ~4GiB voice capacity. **Action:** execute ML-04 separately with proper WSL/cgroup resource constraints, safe stop, full process accounting.
- **F-06 / MEDIUM / report precision:** R1 `out-run-R1.log` preserved after corrected R2, but original R1 summary still says ML02-08 PASS and implies cap. **Action:** ensure consolidated README/result ledger points to R2 as authoritative; keep R1 audit history. Distinguish `PASS_L1_REPORTED` from independently reproduced `PASS_L1_VERIFIED`.

## 3. Required next executor package (no further owner gate selection needed)

1. `experiments/voice-coach/ml02/ml02_harness.py`, `test_ml02_deterministic.py`, `red_ml02_08_old_oracle.py`, pre-outcome manifest and `out-run-R1.log`, `out-run-R1-red-oracle.log`, `out-run-R2.log`, plus consolidated latest report — **all on an isolated research branch commit** (or immutable attached sources/logs); preserve the original R1.
2. Exact command and exit code from isolated environment, `uv.lock` digest, runtime SDK versions, normalized case ledger and limitations.
3. Explicit `BLOCKED_PROVIDER_TERMS` packet to legal/privacy reviewer. Do not call Edge TTS live until resolved.
4. Isolated LiveKit Python SDK API-tape and PCM decoder checks; synthetic tests can continue without vendor connection.
5. L3 actual audio and ~4GiB load remain separate externally executed checks, **not** prerequisites to recognizing the narrower synthetic test evidence, but required before broader ML-02 integration acceptance.

## 4. Gate effect

`ML02_R1_REPORT_REVIEWED__L1_CLAIMS_PENDING_ARTIFACT_VERIFICATION__LIVE_INTEGRATION_BLOCKED`. No code/production artifacts changed by this review; minilab did **not** prove Edge streaming, LiveKit real playout, physical cancel, service permission or production resource capacity. Gate T/R/Architecture/P remain pending; **Gate E NOT AUTHORIZED**. External implementation fixes/reruns belong to external runner; this workstream reviews only.
