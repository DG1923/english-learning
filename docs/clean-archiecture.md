# Portable Layered Architecture Guide (Python)

A project-agnostic guide for AI agents and developers. Copy this single file into any
Python repository; an agent that follows it produces the same folder structure, naming,
settings pattern and test layout every time.

> **Prompt for the agent:** "Read `docs/portable-layered-architecture-guide.md` first.
> Follow it exactly when creating any service, lib, domain module, adapter or setting.
> Where it says *project decision*, use the value recorded in §13."

Every name below is a placeholder. `<service>` = package name, `<name>` = subdomain,
`<system>` = external system (s3, postgres, http_api…).

---

## 1. Layers and dependency direction

```
api ──► application ──► domain ◄── infra
                          ▲
                        shared   (importable by every layer)
```

| Layer | Contains | Must NOT contain |
|---|---|---|
| `api` | Routes/handlers, request & response schemas, HTTP error mapping | Business logic |
| `application` | Use-case orchestration, ordering of steps, failure translation | SQL, HTTP calls, business rules |
| `domain` | Business rules, entities, value objects, **Ports** (interfaces) | Frameworks, DB, HTTP, file I/O |
| `infra` | Adapters implementing Ports: DB, external APIs, files, model servers | Business rules |
| `shared` | Settings, shared exceptions, constants, composition root | Layer-specific logic |

### Vertical rules
1. `domain` imports nothing from `api`, `application`, `infra`.
2. `infra` implements Ports declared in `domain`.
3. `application` calls `domain` and receives `infra` through Ports (never constructs it).
4. `api` calls only `application`.

### Horizontal rules
5. Modules on the same layer never import each other: `domain/a` ↛ `domain/b`, `infra/s3` ↛ `infra/db`. Combine them in `application`.
6. Logic needed by several layers goes in `shared/`.
7. **One exception:** `shared/dependencies.py` (composition root, §8) may import all layers, because it is the only place that wires objects.

```python
# ❌ domain/extractor calls domain/parser
from <service>.domain.parser import ParserService

# ✅ application orchestrates both
class ExtractionApplication(BaseModel):
    parser: ParserService
    extractor: ExtractorService
```

---

## 2. Where does this code go?

| I am writing… | Location | Reason |
|---|---|---|
| Client/wrapper for an external system reused by **2+ services**, with its own contract and tests | `libs/<lib>/` | Reuse without copying |
| A business rule / algorithm (pure logic) | `domain/<name>/` | Unit-testable with fakes |
| Glue between 2+ domains, or a whole use case | `application/<name>_application.py` | Same-layer modules can't import each other |
| Code that talks to a DB / API / file / model server on behalf of a domain | `infra/<system>/` | Implements a Port |
| A tunable number, env var, shared exception, wiring | `shared/` | Visible to all layers |
| HTTP route / schema | `api/` | Only calls `application` |

Quick test: *testable with no network and no files?* → `domain`. *Names a vendor, URL or SDK?* → `infra` or `libs`.

---

## 3. Repository layout

```
<repo>/
├── pyproject.toml            # workspace root (if monorepo): members = libs + services
├── libs/<lib>/               # reusable packages (§4)
├── services/<service>/       # deployable packages (§5)
├── docs/                     # this guide + project docs
└── .github/workflows/        # CI: lint, test (changed packages only), secret scan
```

Single-service repos: drop `libs/`/`services/` and use `src/<service>/` at the root with the same internal layout.

---

## 4. `libs/` — when and how

Create a lib only when **all** hold:
1. It wraps an external system or heavy reusable capability.
2. It is (or will be) used by more than one service.
3. It can be tested alone, importing no service.

Business logic of one service is a `domain/` module, **not** a lib.

```
libs/<lib>/
├── pyproject.toml            # own dependencies only
├── README.md                 # install, quick start, public API, errors
└── src/
    ├── <lib>/
    │   ├── __init__.py       # the ONLY public surface (re-exports + __all__)
    │   ├── service.py        # main entry class
    │   ├── datatypes.py      # public value objects
    │   ├── exceptions.py     # <Lib>Error base + specific subclasses
    │   └── settings.py       # plain config model
    └── tests/
```

- A lib never imports a service (`service → lib`, never back).
- Consumers import only from the package root.
- A lib does not read environment variables itself (exception: a trivial settings class). The **service** owns env mapping with a `<System>ClientSetting` (§7) that builds the lib's config object.
- Register the lib in the workspace members and in each consumer's dependency sources; add it to the CI package list.

---

## 5. Service layout

```
services/<service>/
├── pyproject.toml            # build backend, [project.scripts] entry, workspace sources
├── README.md
├── src/<service>/
│   ├── __init__.py
│   ├── api/                  # only if the service exposes HTTP
│   │   ├── app.py            # app factory + lifespan (builds applications once)
│   │   ├── routers/v1/<name>_router.py
│   │   ├── models/<name>.py  # request/response schemas
│   │   └── helpers/exception_handler.py
│   ├── application/
│   │   └── <name>_application.py     # one use case per file
│   ├── domain/
│   │   └── <name>/                   # one folder per subdomain (§6)
│   ├── infra/
│   │   └── <system>/                 # one folder per external system (§9)
│   └── shared/
│       ├── dependencies.py           # composition root (§8)
│       ├── exception/{__init__,exceptions}.py
│       ├── settings/
│       │   ├── settings.py           # root Settings
│       │   └── <name>.py             # one Setting class per module
│       └── utils.py
└── tests/                    # mirrors src/; conftest.py + fixtures/
```

Serverless/handler services have no `api/`; the handler calls `application` the same way.

---

## 6. `domain/` — modules

```
domain/<name>/
├── __init__.py      # public API + __all__ (service, Input/Output, errors, Port)
├── models.py        # <Name>Input, <Name>Output, value objects
├── ports.py         # Protocol(s) for infra + <Name>Error hierarchy
├── service.py       # EXACTLY ONE service class
└── helpers/         # pure functions used only by this module
```

Rules
1. **One public method:** `process(self, inputs: <Name>Input) -> <Name>Output`. Not `run/extract/detect`.
2. `async def` when it awaits a Port; plain `def` when pure CPU.
3. Dependencies (ports, settings) are **fields** of the service, injected by the composition root. A service never builds an adapter.
4. Input/Output models are `frozen=True`. Output never leaks backend vocabulary (`flipped: bool`, not `'180_degree'`).
5. Business failure → raise a `<Name>Error` subclass. Never swallow and return input unchanged.
6. Tunable numbers come from `settings` (§7); helpers take them as explicit arguments and never read settings.
7. Nesting is allowed only for steps of the **same** subdomain (`domain/<name>/<step>/`); never across subdomains.

```python
# models.py
from __future__ import annotations

from pydantic import ConfigDict
from pydantic import Field

from <service>.shared.base_model import BaseModel   # project decision, §13


class PageClassifierInput(BaseModel):
    """Input of the page classifier.

    Attributes:
        image: Encoded page image bytes.
    """

    model_config = ConfigDict(frozen=True)

    image: bytes


class PageClassifierOutput(BaseModel):
    """Output of the page classifier.

    Attributes:
        is_invoice: Whether the page is an invoice.
        confidence: Confidence in ``[0.0, 1.0]``.
    """

    model_config = ConfigDict(frozen=True)

    is_invoice: bool
    confidence: float = Field(ge=0.0, le=1.0)
```

```python
# ports.py
from __future__ import annotations

from typing import Protocol


class PageClassifierError(Exception):
    """Base class for every failure of the page classifier."""


class EmptyImageError(PageClassifierError):
    """The input carries no image bytes."""


class PageClassifierClient(Protocol):
    """Scores one page image. Implemented in ``infra``."""

    async def score(self, image: bytes) -> float:
        """Score one page.

        Args:
            image: Encoded page image bytes.

        Returns:
            Invoice probability in ``[0.0, 1.0]``.
        """
        ...
```

```python
# service.py
from __future__ import annotations

from pydantic import ConfigDict
from pydantic import Field

from <service>.shared.base_model import BaseModel
from <service>.shared.settings.page_classifier import PageClassifierSetting

from .models import PageClassifierInput
from .models import PageClassifierOutput
from .ports import EmptyImageError
from .ports import PageClassifierClient


class PageClassifierService(BaseModel):
    """Decide whether a page is an invoice.

    Attributes:
        client: Scoring Port, injected at composition time.
        settings: Tuning parameters; defaults apply when omitted.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    client: PageClassifierClient
    settings: PageClassifierSetting = Field(default_factory=PageClassifierSetting)

    async def process(self, inputs: PageClassifierInput) -> PageClassifierOutput:
        """Classify one page.

        Args:
            inputs: The page image.

        Returns:
            Verdict and confidence.

        Raises:
            EmptyImageError: ``inputs.image`` is empty.
        """
        if not inputs.image:
            raise EmptyImageError('image is empty')
        score = await self.client.score(inputs.image)
        return PageClassifierOutput(
            is_invoice=score >= self.settings.min_score,
            confidence=score,
        )
```

`__init__.py` re-exports every public name and defines `__all__`; callers import from the package (`from ..domain.page_classifier import PageClassifierService`), never from `service.py`/`ports.py` (tests may).

---

## 7. Settings — `pydantic-settings`

Two kinds, both in `shared/settings/<name>.py` (infra can't import domain; `shared` is visible to all):

| Kind | Class name | Holds |
|---|---|---|
| Domain tuning | `<Name>Setting` | Thresholds, top-N, DPI, worker count, ratios |
| Client / connection | `<System>ClientSetting` | URL, timeout, retries, model names, adapter policy |

Rules
- Every **tunable constant** lives here, not in the module. Only mathematical constants stay in code.
- `BaseSettings`, `env_prefix='<NAME>__'` (double underscore), `frozen=True`, `extra='ignore'`.
- **Every field has a default** so the code runs without `.env`; validate with `Field(gt=0, ge=0, le=1…)`.
- Docstring shows the env-var form and lists every field under `Attributes`.
- Never read `os.environ` in domain/application/infra — always a Setting.
- Secrets get **no** hard-coded default: `str | None = None`, and fail fast where required.
- Never hard-code env values in compose/deploy files; use `${ENV_VAR}` or `env_file`.

```python
# shared/settings/page_classifier.py
from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict


class PageClassifierSetting(BaseSettings):
    """Tunable parameters for the page classifier.

    Override via env with the ``PAGE_CLASSIFIER__`` prefix, e.g.
    ``PAGE_CLASSIFIER__MIN_SCORE=0.7``. Constructor arguments win over env;
    all fields have defaults.

    Attributes:
        min_score: Score at or above which a page counts as an invoice.
        max_workers: Pages scored concurrently.
    """

    model_config = SettingsConfigDict(
        env_prefix='PAGE_CLASSIFIER__',
        frozen=True,
        extra='ignore',
    )

    min_score: float = Field(default=0.5, ge=0.0, le=1.0)
    max_workers: int = Field(default=4, gt=0)
```

Register in the root `Settings` (`shared/settings/settings.py`):

```python
class Settings(BaseSettings):
    page_classifier: PageClassifierSetting = Field(
        default_factory=PageClassifierSetting,
    )
```

When a lib's own setting does not read env, the service defines an env-loadable `<System>ClientSetting` with a `to_<lib>_setting()` method that builds the lib's object.

---

## 8. `application/` and the composition root

### Application
- One file `application/<name>_application.py`, one class, one `process(inputs) -> output`.
- Holds domain services (and stores) as **fields**; never constructs them.
- The **only** place that calls more than one domain module.
- Owns orchestration, short-circuit rules and the transaction boundary; no business rule, no SQL/HTTP.
- Translates failures: domain `<Name>Error` and infra `*ApiError` → `shared/exception` types so `api` maps them to HTTP status in one place.
- A new flow/variant gets its **own** application; do not branch an existing one with `if kind == …`.
- Importing an infra **error class** to translate it is the only infra import allowed here. Never import an adapter.

```python
class PageClassificationApplication(BaseModel):
    """Classify an uploaded page.

    Attributes:
        classifier: Domain service that scores the page.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    classifier: PageClassifierService

    async def process(self, inputs: PageClassifierInput) -> PageClassifierOutput:
        """Classify one page, mapping failures to service exceptions.

        Args:
            inputs: The page image.

        Returns:
            The classifier verdict.

        Raises:
            ValidationException: The image is empty.
            InfrastructureException: The scoring backend failed.
        """
        try:
            return await self.classifier.process(inputs)
        except EmptyImageError as exc:
            raise ValidationException(str(exc)) from exc
        except PageClassifierApiError as exc:
            raise InfrastructureException(str(exc)) from exc
```

### Composition root — `shared/dependencies.py`
The only module that wires objects: build infra → inject into domain → inject domain into application. Factories that verify a remote backend are `async` and run at startup (app `lifespan`) so a misconfigured backend stops the process instead of failing a request.

```python
def get_page_classification_application(
    settings: Settings,
) -> PageClassificationApplication:
    """Build the page-classification use case.

    Args:
        settings: Root application settings.

    Returns:
        A ready ``PageClassificationApplication``.
    """
    adapter = HttpPageClassifierAdapter(settings=settings.page_classifier_client)
    classifier = PageClassifierService(client=adapter, settings=settings.page_classifier)
    return PageClassificationApplication(classifier=classifier)
```

### Shared exceptions — `shared/exception/exceptions.py`
One subclass of the project's base error per outcome the API must distinguish: `ValidationException`, `NotFoundException`, `UnauthorizedException`, `InfrastructureException`, … Re-export in `__init__.py`.

---

## 9. `infra/` — adapters

```
infra/<system>/
├── __init__.py          # adapters + errors + __all__
├── errors.py            # <System>ApiError
└── <name>_adapter.py
```

1. Class name states backend and Port: `HttpPageClassifierAdapter`, `PostgresDocumentRepository`.
2. Match the Port's signature exactly (structural `Protocol`; inheritance not required).
3. Receive a ready client as a **field** built by the composition root. An adapter never constructs the SDK client.
4. Catch SDK/lib errors and re-raise your own `errors.py` type (`raise X(str(exc)) from exc`); SDK exceptions never reach `application`.
5. Adapter-level policy (score cut-off, retries) comes from a `<System>ClientSetting`.
6. `infra/a` never imports `infra/b`; share a client by passing the same instance from the composition root.
7. Import `domain` only for **models and ports**, never `service.py`.
8. No adapter folder unless a Port needs it — an empty pass-through folder is dead weight.

```python
class HttpPageClassifierAdapter(BaseModel):
    """Score a page over HTTP; implements ``PageClassifierClient``.

    Attributes:
        client: A ready HTTP client built by the composition root.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    client: HttpClient

    async def score(self, image: bytes) -> float:
        """Score one page.

        Args:
            image: Encoded page image bytes.

        Returns:
            Invoice probability in ``[0.0, 1.0]``.

        Raises:
            PageClassifierApiError: The backend call failed.
        """
        try:
            return await self.client.score(image)
        except HttpClientError as exc:
            raise PageClassifierApiError(str(exc)) from exc
```

---

## 10. `api/`

- Router: parse request → call **one** application → map result to a response model.
- Schemas in `api/models/`; versioned paths `/api/v1/…` (`routers/v1/`).
- Map exceptions → HTTP status centrally in `api/helpers/exception_handler.py`.
- Build applications once in `lifespan`, not per request.

---

## 11. Tests

- `tests/` mirrors `src/`: `tests/domain/<name>/{test_service,test_models,test_settings}.py`, `tests/infra/<system>/`, `tests/api/`.
- Domain: unit-test with a **fake** satisfying the Port. Application: mock the whole infra layer. No real DB/network.
- Settings: instantiate directly (`PageClassifierSetting()`); no mock needed.
- Cross-layer flows (application → domain → infra mock) need integration tests.
- File `test_*.py`, function `test_<function_name>`, coverage ≥ 80% per package.

---

## 12. Style rules

- `from __future__ import annotations` in every module.
- Google-style docstrings (`Args / Returns / Raises`, `Attributes` for classes).
- Classes = nouns (PascalCase); functions = verbs (snake_case); booleans `is_/has_/can_`; `@property` = nouns; modules = nouns (entry scripts may be verbs).
- Function length: aim 15–20 lines, consider splitting at ~50, **must** split above 80.
- Linter/formatter clean, no disabled rules, no `# noqa` / `# type: ignore` to dodge a check.
- Never commit secrets; no hard-coded credentials.

---

## 13. Project decisions (fill in when adopting this guide)

| Decision | Value for this project |
|---|---|
| Base model for all Pydantic models | e.g. `pydantic.BaseModel` or `<pkg>.CustomBaseModel` |
| Import style inside a service | relative (`from ..domain.x`) or absolute |
| Quote style / import style | e.g. single quotes, one import per line |
| Logger | e.g. `get_logger(__name__)` from `<pkg>` |
| Base error class for `shared/exception` | e.g. `<pkg>.ApplicationError` |
| Root settings base class | e.g. `pydantic_settings.BaseSettings` |
| Build backend / package manager | e.g. hatchling + uv workspace |
| Test runner & coverage floor | e.g. pytest, 80% |
| Reference module in this repo | path of the best existing module |

---

## 14. Checklist — new domain module

1. `shared/settings/<name>.py` → `<Name>Setting`; register in root `Settings`
2. `domain/<name>/{models,ports,service,__init__}.py` (+ `helpers/`)
3. `infra/<system>/` adapter + `errors.py` if a new external system is involved
4. Factory in `shared/dependencies.py`
5. Application (new file, or a new step in the owning application)
6. Router + schema in `api/` if exposed over HTTP
7. Tests mirroring each item above
8. Linter and formatter clean; `domain/` imports nothing from `api`, `application`, `infra` or a sibling domain

