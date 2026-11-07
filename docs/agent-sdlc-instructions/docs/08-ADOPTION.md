# 08 · Adoption for your existing Voice Agent repository

## Low-risk rollout

**Pilot only one phase**: true barge-in + echo negative control. Don't enable `/ps-dormammu --parallel` for many phases until a single run produces truthful evidence on the current branch. Existing voice paths and real target environment must be audited rather than replaced by a greenfield architecture.

### Day 0: baseline and documentation

- Record repo branch, required systems, current test commands and actual failing/product-deficient behavior. In known design notes (2026-11-06), browser STT sends `lk.chat` and drops transcripts during tutor speech; this is a **design finding**, not live repo inspection. Confirm against current source.
- Merge AGENTS.md rules, keep existing pstack files if any. Verify skills and Capabilities in current host.
- Create `dump.md`, `/ps-start` or `/ps-resume`/`/ps-init` as appropriate.

### Phase A: approve contract before code

- Populate pstack `specs/NN-voice-barge-in.md`; owner approve desired behavior, test environment, echo/headphone policy, latency threshold, normal/non-normal cases.
- Freeze `docs/acceptance/VOICE-001.md` and approve revision.
- Run Search Before Build, select option from LiveKit/native vs adapter vs custom; record decision and spike.
- Planner produces dependency tickets. Cross-reference AC/SC and scope.

### Phase B: execute a single phase

- `/ps-build` with Superpowers TDD. RED first, smallest implementation then GREEN.
- pstack mechanical gates and `/ps-review`; required physical tests use actual supported browser, mic, speaker and Tailscale path.
- At most three repairs/root cause and document blockers. Do not report Voice Agent as production-ready until observed.

### Phase C: scale autonomous mode safely

- Only after 1 pilot has real approved acceptance evidence: `/ps-dormammu mvp` (supported version), with approved dependencies, contracts and max budget. Add parallel waves only for disjoint surfaces.
- Enforce protected CI/approval, monitor false-pass rate, time-to-repair, skipped-test count, quality/mutation findings and remediation cost.
- Do not build a custom orchestrator before showing what pstack already handles and what remains genuinely missing.

## Quick copy-paste prompts

**Init / discover skills**

```text
Read AGENTS.md and docs/01-INIT-SKILLS.md. Audit rather than assume
Superpowers and pstack are installed. Report Capabilities PRESENT/MISSING,
show the supported commands in my host, and propose only required installs.
Do not install anything before inspecting upstream source and getting approval.
```

**Start a new feature**

```text
Use pstack as the ONLY outer conductor. First inspect the current repo.
Turn my feature request into PRODUCT/phase spec and acceptance scenarios;
include explicit real-device tests for user-observable voice behavior.
Before creating tickets, perform Search Before Build and save a cited
reuse decision. Do not code until contract and reuse gates are approved.
```

**Execute after approvals**

```text
Implement the approved phase using /ps-build (or /ps-dormammu only
if preflight passed). Inside the assigned work use Superpowers TDD,
systematic debugging and verification-before-completion. Do not
modify frozen contract/gates. Run real commands; independent review,
CI and product acceptance decide VERIFIED. Record actual SHA and logs;
if hardware absent, BLOCKED, not DONE.
```

## Rollback of this instruction pack

Only docs/templates are provided. No runtime dependencies or repo modifications occur until explicitly copied. You can remove docs and revert AGENTS.md edits through git; third-party skills should be uninstalled using their own supported tool and verified not to leave hooks. Review any local prompt changes before reverting.
