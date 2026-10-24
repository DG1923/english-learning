# Project conventions

User-owned. The agent may **propose** a change; it writes this file only after you approve the exact edit.

Must / must-not for **this** repo. The authoritative rules live in the portable guides:

- **Layered architecture:** [`docs/clean-archiecture.md`](../docs/clean-archiecture.md) (Python clean layers, §1–§14).
- **Harness / long-running agent workflow:** [`docs/harness.md`](../docs/harness.md).

EL-8 clean-layers (`docs` previously in `.agent-workflow/`) is **superseded** by the
portable guide above. Do not resurrect EL-8 wording or the old `share/`/`application_*`
vocabulary as authoritative; the refactor plan in
`docs/superpowers/plans/2026-10-18-refactor-clean-architecture.md` migrates the codebase
to the new layout incrementally.

## Backend layout (target, per guide §3–§5)

```text
apps/backend/src/english_learning_api/
  api/            # HTTP only: app.py, routers/v1/, models/, helpers/exception_handler.py
  application/    # <name>_application.py, one use case per file
  domain/<name>/  # models.py, ports.py, service.py, helpers/, __init__.py (+ __all__)
  infra/<system>/ # adapters + errors.py
  shared/         # base_model, exception/, settings/, utils, dependencies (composition root)
```

- `domain` imports nothing from `api`, `application`, `infra`, or sibling domains.
- `infra` implements Ports declared in `domain`.
- `application` calls `domain` and receives `infra` through Ports (never constructs).
- `api` calls only `application`.
- Same-layer modules never import each other; combine in `application`.
- `shared/dependencies.py` is the only composition root.
- `libs/db` is a uv workspace member (Python-only); see `docs/monorepo-map.md`.

## Layer rules (summary)

Full rules, naming, settings pattern, and test layout: `docs/clean-archiecture.md`.
Harness rules (WIP = 1, evidence before done, clean state): `docs/harness.md` and
`AGENTS.md`.

## §13 Project decisions (filled from current codebase)

| Decision | Value for this project |
|---|---|
| Base model for all Pydantic models | `pydantic.BaseModel` (no custom base model yet; `shared/base_model.BaseModel` planned, Task 3 of the refactor plan) |
| Import style inside a service | absolute (`from english_learning_api.<layer>.<module> import ...`) |
| Quote / import style | double quotes; grouped imports in parentheses; absolute imports |
| Logger | stdlib `logging` (`logging.getLogger(__name__)`; `shared/utils.py` `get_logger` planned, Task 3) |
| Base error class for `shared/exception` | planned `english_learning_api.shared.exception.ApplicationError` (Task 3); shared exceptions subclass it |
| Root settings base class | `pydantic_settings.BaseSettings` |
| Build backend / package manager | hatchling + uv workspace (root `pyproject.toml`, `apps/backend/pyproject.toml`) |
| Test runner & coverage floor | pytest, ≥ 80% per package |
| Reference module in this repo | `domain/translate` (best existing module; target of Task 5) |
| Libs location | `libs/db` (uv workspace member, Python-only; follows guide §4) |
