#!/usr/bin/env node
// Validates the DRAFT contract schema anchor. Fails non-zero on an invalid
// schema; prints $id and version on success.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const here = dirname(fileURLToPath(import.meta.url));
const schemaPath = join(here, "..", "project-schema.draft.json");

function fail(message) {
  console.error(`shared-contracts check: ${message}`);
  process.exit(1);
}

let raw;
try {
  raw = readFileSync(schemaPath, "utf8");
} catch (err) {
  fail(`cannot read ${schemaPath}: ${err.message}`);
}

let schema;
try {
  schema = JSON.parse(raw);
} catch (err) {
  fail(`invalid JSON in ${schemaPath}: ${err.message}`);
}

if (typeof schema.$id !== "string" || schema.$id.length === 0) {
  fail(`missing or invalid "$id" in ${schemaPath}`);
}
if (typeof schema.version !== "string" || schema.version.length === 0) {
  fail(`missing or invalid "version" in ${schemaPath}`);
}
if (schema.type !== "object") {
  fail(`"type" must be "object", got ${JSON.stringify(schema.type)}`);
}

// Voice/shadowing contract shapes shared by backend (snake_case) and web.
const defs = schema.definitions;
if (typeof defs !== "object" || defs === null) {
  fail(`missing "definitions" in ${schemaPath}`);
}
for (const name of ["MissionBriefing", "Scorecard"]) {
  const def = defs[name];
  if (typeof def !== "object" || def === null) {
    fail(`missing "definitions.${name}" in ${schemaPath}`);
  }
  if (def.type !== "object") {
    fail(`"definitions.${name}.type" must be "object"`);
  }
  if (!Array.isArray(def.required) || def.required.length === 0) {
    fail(`"definitions.${name}.required" must list required fields`);
  }
}
for (const field of ["topic", "target_phrases", "habit_focus"]) {
  if (!defs.MissionBriefing.required.includes(field)) {
    fail(`"definitions.MissionBriefing.required" must include "${field}"`);
  }
}
for (const field of ["session_id", "sentence_upgrades", "grammar_habits", "pronunciation_redflags", "fluency", "target_phrase_hit_rate"]) {
  if (!defs.Scorecard.required.includes(field)) {
    fail(`"definitions.Scorecard.required" must include "${field}"`);
  }
}

console.log(`shared-contracts check: OK`);
console.log(`  $id:     ${schema.$id}`);
console.log(`  version: ${schema.version}`);