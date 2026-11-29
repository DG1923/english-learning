# 05 · Acceptance contract, checks, evidence, and definition of done

## Layers of verification

| Layer | What it proves | Not enough for |
| --- | --- | --- |
| Static: format/lint/type/secret scans | Code conforms and builds to known contracts | Runtime correctness |
| Unit and property-based | Isolated logic/invariants | Client-server/media wiring |
| Integration | Components talk to each other | User-observable real-world voice behavior |
| Browser E2E (mocked services) | UI flow and deterministic state | Real STT, mic, speaker, streaming latency |
| Physical E2E (target environment) | End-to-end on specified browser, device, network/audio path | Universal reliability outside tested config |
| LLM quality evaluation | Topic continuity, correction quality, hallucination rules | Audio latency and barge-in performance |
| Independent reviewers | Built-vs-spec, security/architecture/parsimony | Replacing actual test execution |

## Frozen before code

For each AC, record: scenario ID, positive and negative path, expected result, test runner, mock policy, target browser/device, NFR unit, sample count, CI blocking status, approval/revision. Pstack can generate RED test code while building; the **expected behavior/scenarios** must be approved first. Reviewer must flag if a test “passed” only after its assertion was weakened.

### Minimal test traceability

| Requirement | Scenario | Layer | Outcome | Proof |
| --- | --- | --- | --- | --- |
| FR-01 | SC-01 real user interrupt | Physical E2E, mandatory | NOT RUN | N/A -> BLOCKED |
| FR-02 | SC-02 echo non-interruption | Physical E2E or explicit headphone support restriction | NOT RUN | N/A -> BLOCKED |
| FR-03 | SC-03 resume listening | Browser + physical | NOT RUN | N/A -> BLOCKED |
| NFR-01 | SC-04 latency warm runs | 20 warm turns per approved model/env | NOT RUN | N/A -> BLOCKED |

This is **illustrative expected state**, not a test execution report.

## Quality gate order

1. Confirm spec and scenario revisions are approved; catch unauthorized edits to spec/tests/CI/gate configuration.
2. Reproduce RED on old behavior when feature is new/failing; raw log with exit code and test ID.
3. Run formatter/linter + strict typecheck + build; exit code + output logged.
4. Run unit/property + integration; do not hide skipped/flaky test results.
5. Run actual browser E2E + failure/recovery matrix.
6. Run physical-device checks when mandatory; record OS/browser model, microphone route, speaker/headphones, tailnet connectivity, server revision, audio timestamps.
7. For performance, record **raw end-to-end per-turn** timings; do not sum separate component medians. For language quality, frozen dialogue set, scoring rubric, independent judge calibration and failure examples.
8. Fresh-context `/ps-review`: correctness, product built-vs-specced, parsimony, security when applicable; any blocker must be fixed or owner-approved as a change.
9. CI on **exact SHA**, independent approval, PR bundle, owner decides `/ps-close`.

## Gate fail behavior

`FAIL` -> use Superpowers `systematic-debugging` with smallest reproducible test, create defect ticket/repair and rerun. `INCONCLUSIVE` (missing/malformed evidence/infra outage) -> cannot be counted PASS; retry under policy or BLOCK. `SKIPPED` mandatory -> BLOCK. Real device unavailable -> BLOCK. `NOT APPLICABLE` requires spec-owner rationale.

## Definition of Done: all conditions

- Every approved AC mapped to mandatory SC and test evidence, including negative paths.
- No scope/threshold changed without recorded approval; required legacy regression still passes.
- Reuse decision recorded before custom build, licensing and security reviewed for new dependencies.
- Lint, strict typecheck, tests, benchmark and intended real-device E2E passed **on current SHA** (unless scope explicitly excludes them).
- Quality evaluation passes defined, repeatable rubric; no invented acoustic pronunciation diagnosis from text-only transcript.
- Independent reviewer confirms behavior, no P0/P1 blocker; evidence and residual risks present.
- PR ready with rollback/monitoring if deployment changes; merge and production release are separately approved.

## Few-shot — real test contradiction

**BAD:** Test asserts `shouldDropFinalTranscript() == true` while tutor speaks and calls it “barge-in pass”.

**GOOD:** Keep legacy echo-protection test labeled legacy, add RED product acceptance `SC-01`: learner speech during audible TTS *must reach the server and interrupt output*; separate `SC-02` ensures tutor TTS echo does not turn into user input. These must be reconciled in design, not traded off by suppressing all speech.

## Few-shot — evidence

```yaml
feature: VOICE-001
spec_revision: APPROVED-REV-1
sha: REPLACE_WITH_REAL_COMMIT
scenario: SC-01
status: NOT_RUN
environment: "target browser + microphone/speaker + actual LiveKit network"
command: "REPLACE_WITH_REAL_E2E_COMMAND"
exit_code: null
raw_artifacts: []
reviewer: null
verdict: BLOCKED
reason: "No physical run; not equivalent to mock browser test"
```

Never generate fake command output, invented SHA, invented recording or timestamps. GitHub Actions logs, raw test reports and reviewer findings must come from actual runner execution.
