# Real-Time Voice Agent QA Pack (v1.1.0-draft)

This pack makes the **Production Voice Speaking Coach Spec v2** testable and harder to bypass during development. The current contract is v2.0.4-draft: fixed Qwen 2.5 0.5B via Ollama; earlier Qwen/LFM runtime-selection scenarios are superseded.

- `TEST-PLAN.md` — master test methodology, anti-bypass rules, 12 real-world scenarios, gates G0–G5, 108 detailed cases.
- `test-cases.json` — canonical machine-readable catalog; keep frozen for release candidate.
- `test-cases.csv` — import to Sheets/Jira/test management systems, with case IDs & pass oracles.
- `eval-stimuli.csv` / `.json` — 60 frozen candidate learner utterances (unexecuted) for human-rated quality scenarios.
- `release_gate.py` — stdlib Python fail-closed manifest/artifact checker (not physical proof by itself).
- `manifest.example.json` — example manifest **intentionally not approved**. Run it to verify it blocks release.
- `test_gate_checker.py` — unit tests for anti-bypass checks and rejecting bad evidence.
- `AGENT-IMPLEMENTATION-RULES.md` — rules to embed into repository coding-agent instructions.
- `MANIFEST-SCHEMA.md` — precise field/evidence guidance to produce a real release-run manifest.
- `CI-INTEGRATION.example.yml` — protected CI template; requires self-hosted hardware runner and secure evidence provisioning.

**Reference (separate existing file):** `docs/documents/voice-speaking-coach-production-spec-v2.md` v2.0.4-draft. This QA pack does not supersede product requirements.

## Run quick self-test

```bash
python3 -m unittest -v test_gate_checker.py
python3 release_gate.py --catalog test-cases.json --manifest manifest.example.json --gate G1
# Expected nonzero exit, because no test has been run and real-device proof is absent.
```

## Production gate workflow

```bash
python3 release_gate.py --catalog test-cases.json --manifest runs/R1/manifest.json --gate G4 --evidence-root runs/R1
```

The script verifies consistency but **cannot** cryptographically know that your device audio came from a human. Use a trusted hardware runner + independent QA + protected checks. Do not pass test reports from mocks for real-device acceptance.

Suggested repo location: `docs/qa/voice-agent/` for docs/catalog, and `tools/qa/release_gate.py` + protected CI job. Do not record or persist raw audio/video in any flow, even with session consent. Verify live-device behavior with an independent observer and non-content telemetry.
