## Current Verified State
- Startup path: `./init.sh` (or `make setup` then direct app starts)
- Verification path: `make check`
- Feature ưu tiên: refactor clean-architecture (in progress)
- Blocker: none

## Session Record
- Goal: Refactor backend to portable layered architecture (clean-archiecture.md + harness.md)
- Completed: Tasks 1–3 (conventions updated, import-direction lint, shared/ layer)
- Verification run: `make check` — 149 backend tests passed, turbo 4/4, uv lock OK
- Evidence: commits 4683176, fb90303, 9ba707c
- Known risks: Tasks 4–15 pending; incremental refactor may surface import issues
- Next best action: Task 4 — rename share/ → infra/