# Reuse Decision — <Feature ID>

**Date checked**: <date>
**Researcher**: <role>
**Status**: DRAFT | APPROVED | PENDING_SPIKE
**ACs affected**: <IDs>

## Problem and required behavior
<Exact feature intent, critical safety/performance constraints>

## Existing code / version inventory
- Repository queries/commands: <exact commands + files/line refs>
- Installed packages and lock versions: <package@version>
- Current internal APIs already available: <names>

## Primary sources
- <official docs URL, specific version/release, access date>
- <source code link+revision>

## Candidate matrix
| Option | Meets AC? | Integration cost | License | Security/privacy | Latency/runtime | Maintainability | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Existing API | unknown | ... | ... | ... | ... | ... | spike |
| OSS library | unknown | ... | ... | ... | ... | ... | spike |
| Minimal custom | unknown | ... | ... | ... | ... | ... | last resort |

## Decision
`REUSE_EXISTING | ADOPT_LIBRARY | ADOPT_SERVICE | BUILD_MINIMAL_ADAPTER | BUILD_CUSTOM | PENDING_SPIKE`

Why chosen and other options rejected: <evidence, no invented claims>

## Spike / rollback
- Minimal experiment and success metric: ...
- Fallback/rollback and safety constraint: ...
- Reviewer/owner approval: ...
