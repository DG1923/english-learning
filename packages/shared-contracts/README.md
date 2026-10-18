# @repo/shared-contracts

Shared contract schemas exchanged between the backend and the web app.

## Status: DRAFT

`project-schema.draft.json` is a **DRAFT anchor only**. It intentionally contains
just `$id`, `title`, `version`, and `type` — no domain fields.

**No-guess rule:** do not invent, infer, or add schema fields here. Real fields
arrive only with an approved SRS.

## Codegen

Pydantic (backend) and TypeScript (web) types generated from these schemas land
with the approved SRS. Until then the schema and the `check` script below are the
only contents of this package.

## Check

```sh
corepack pnpm --filter @repo/shared-contracts run check
```

Parses `project-schema.draft.json` and asserts `$id`, `version`, and
`type === "object"`. Exits non-zero on an invalid schema; prints `$id` and
version on success.