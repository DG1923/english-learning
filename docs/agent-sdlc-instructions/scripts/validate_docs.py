#!/usr/bin/env python3
"""Static validation of the sample instruction pack. NOT a product quality gate."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    "README.md", "AGENTS.md", "docs/00-OPERATING-CONTRACT.md",
    "docs/01-INIT-SKILLS.md", "docs/02-PIPELINE.md",
    "docs/03-SKILL-ROUTING.md", "docs/04-SEARCH-BEFORE-BUILD.md",
    "docs/05-QUALITY-GATES.md", "docs/06-AUTONOMOUS-EXECUTION.md",
    "docs/07-FEW-SHOTS.md", "docs/08-ADOPTION.md", "docs/09-AGENT-EVALS.md", "docs/REFERENCES.md",
    "templates/phase-spec.md", "templates/acceptance-contract.md",
    "templates/reuse-decision.md", "templates/task-ticket.md",
    "templates/evidence-report.md", "examples/VOICE-001/phase-spec.example.md",
    "examples/VOICE-001/acceptance.example.md",
    "examples/VOICE-001/reuse-decision.example.md",
    "examples/VOICE-001/tickets.example.md",
    "examples/VOICE-001/completion-report.example.md",
]
MANDATORY = {
    "docs/01-INIT-SKILLS.md": ["superpowers", "pstack", "find-skills", "research", "ps-doctor"],
    "docs/02-PIPELINE.md": ["spec", "acceptance", "research", "tasks", "review", "gate"],
    "docs/04-SEARCH-BEFORE-BUILD.md": ["installed", "official", "candidate", "license", "decision"],
    "docs/05-QUALITY-GATES.md": ["SC-01", "physical", "SHA", "review"],
    "examples/VOICE-001/completion-report.example.md": ["BLOCKED", "NOT_RUN"],
}

def validate(root=ROOT):
    problems = []
    for rel in REQUIRED:
        file = root / rel
        if not file.is_file():
            problems.append(f"Missing: {rel}")
        elif not file.read_text(encoding="utf-8").strip():
            problems.append(f"Empty: {rel}")
    for rel, terms in MANDATORY.items():
        file = root / rel
        if file.is_file():
            content = file.read_text(encoding="utf-8").lower()
            for term in terms:
                if term.lower() not in content:
                    problems.append(f"Missing term '{term}' in {rel}")
    ex = root / 'examples/VOICE-001/acceptance.example.md'
    if ex.is_file():
        content = ex.read_text(encoding='utf-8')
        sc_ids = set(re.findall(r'SC-\d+', content))
        for i in range(1,5):
            if f'SC-0{i}' not in sc_ids:
                problems.append(f'Missing acceptance scenario SC-0{i}')
    return problems

if __name__ == '__main__':
    errors = validate()
    if errors:
        for error in errors:
            print('FAIL', error)
        sys.exit(1)
    print('PASS: instruction pack structure/illustrative scenarios present.')
    print('NOTE: No third-party skills installed, no product tests or physical voice tests run.')
