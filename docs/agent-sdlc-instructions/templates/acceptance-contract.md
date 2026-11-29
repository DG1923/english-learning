# Acceptance Contract — <Feature ID>

**Status**: DRAFT | OWNER_APPROVED
**Approved spec**: <path + revision>
**Owner approval record**: <review link/time>
**Contract revision**: <hash>

## Traceability
| AC | SC | Priority | Test layer | Mock allowed? | Evidence | Owner approval |
| --- | --- | --- | --- | --- | --- | --- |
| AC-01 | SC-01 | P0 | real browser/mic | NO | raw trace + recording policy | pending |

## Scenarios

### SC-01 — <title>
- **Given**: <environment and state>
- **When**: <event from real user>
- **Then**: <observable outcome>
- **Negative case**: <what must not happen>
- **Test runner**: <actual command or manual protocol>
- **Environment**: <browser/device/network/runtime versions>
- **Metrics**: <numeric threshold and sample count; or OPEN>
- **Artifacts**: <log, screenshot, trace, timestamp, URL; do not pre-fill fake PASS>
- **Blocking**: yes/no (owner approval)

## Protocol for revisions
Expected behavior/threshold edits need written owner review. New RED test code should reference frozen scenario IDs. Keep history and regression of original intent.
