# Release Evidence Manifest — implementation guide

`manifest.example.json` starts intentionally unverified, so the release checker blocks it. A release candidate must populate every required field from a **real run**. Never copy placeholder `PASS` into a production report.

## Root-level fields

| Field | Meaning |
|---|---|
| `spec_version`, `catalog_version`, `catalog_sha256` | Immutable frozen spec and catalog identity |
| `gate`, `run_id`, `code_commit` | Gate target, globally unique run ID, full 40-char git commit |
| `dataset_revision`, `prompt_version` | Which stimuli/gold labels and tutor policy were used |
| `browser_version`, `model_id`, `runtime_fingerprint`, `audio_pipeline_version` | Actual inference, runtime/hardware, browser and media versions |
| `controls` | Production path provenance and explicit anti-bypass false flags (see example) |
| `attempts` | **All** attempts of all cases through target gate, including failed attempts |
| `threshold_policy` | Signed ADR id and approval of latency/quality thresholds |
| `enabled_models`, `metrics` | Every production model and raw-sample-derived aggregate results |
| `quality` | Independently reviewed human-labelled dataset counts |
| `approvals` | Protected QA/security/privacy approvals for pilot; ops/GA additionally for G5 |

## Each case attempt (structural example, not evidence)

```json
{
  "case_id": "INT-01",
  "attempt_id": "UNIQUE_RUN_CASE_ATTEMPT_ID",
  "status": "INCONCLUSIVE",
  "trace_id": "TRACE_ID_FROM_ACTUAL_RUN",
  "source_kind": "physical_mic_rtc",
  "reviewer_id": "INDEPENDENT_QA_ID",
  "critical_oracle_checked": false,
  "evidence": [
    {
      "type": "observer_attestation",
      "path": "evidence/INT-01/live-observer-attestation.json",
      "sha256": "ACTUAL_SHA256_AFTER_COLLECTING_DATA"
    },
    {
      "type": "event_trace",
      "path": "evidence/INT-01/trace.jsonl",
      "sha256": "ACTUAL_SHA256_AFTER_COLLECTING_DATA"
    }
  ]
}
```

The validator checks the referenced file exists, is nonempty, lies within evidence root and has correct SHA-256; it also checks case coverage, required evidence *types*, reviewer IDs, status, critical oracle acknowledgement and source-kind declaration. **It cannot itself prove a physical microphone was used**; the independent observer attestation and trusted runner must establish provenance. Raw audio/video evidence is prohibited.

### Evidence types by test type

- Physical-device: `observer_attestation` + `event_trace`. Optional additional `rtc_stats` and silent redacted UI screenshots. Never include raw audio/video files.
- Human-reviewed tutor quality: `observer_attestation` + `human_rubric`; reviewers observe the session live. No raw audio/video or unapproved transcript retention.
- Security tests: `security_report`, with redacted auth logs and negative requests.
- Benchmark: `timing_rows`; for supervised real-device additionally `observer_attestation` + `event_trace`.
- Unit/static/integration: CI/trace/source artifacts. Every case at least one hash-verified file.

### Example metrics fields (values are **not** filled in until measured)

```json
{
  "enabled_models": ["model-id-from-runtime"],
  "threshold_policy": {"approved": false, "adr_id": null},
  "metrics": {
    "warm_first_audio_ms_by_model": {"model-id-from-runtime": []},
    "barge_in_audio_stop_ms": [],
    "stale_audio_replay_events": null,
    "soak_minutes": 0,
    "start_end_cycles": 0
  },
  "quality": {
    "human_labeled_cases": 0,
    "corrections_reviewed": 0,
    "correct_corrections": 0,
    "meaning_reversals": null,
    "invented_acoustic_diagnoses": null
  }
}
```

## Hardening beyond the bundled checker

The trusted runner must link each summary metric to an audio/RTC timeline row; assert unique `turn_id`, increasing monotonic stamps, matching response IDs, no omitted timeout/error, and signed provenance. Protect device-runner access, publish SHA-pinned catalogs and require review via branch protections. Review script changes as security-sensitive. The bundled checker validates metadata and artifact integrity **but does not validate human truthfulness or external cryptographic attestation**.
