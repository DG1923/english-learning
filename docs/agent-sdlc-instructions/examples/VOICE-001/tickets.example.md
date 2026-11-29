# VOICE-001 ticket dependency DAG (example only)

| Ticket | Depends | Surface | AC/SC | Required evidence |
| --- | --- | --- | --- | --- |
| T-01 Baseline RED + event instrumentation | none | client tests | AC-01/SC-01 | Red reproduction at baseline SHA |
| T-02 Spike reuse options A/B + ADR | T-01 | spike area/doc | AC-01/02 | Real source/version docs + spike logs + decision |
| T-03 Implement selected minimal path using TDD | T-02 | client/agent | AC-01/SC-01 | Red->green focused tests + diff |
| T-04 Echo suppression and session recovery | T-03 | client/session tests | AC-02/03 | Negative+regression tests |
| T-05 Physical E2E/latency/quality + review | T-04 | acceptance/evidence | AC-01/02/03/NFR-01 | Actual target browser+mic/speaker+network logs, review |

T-05 cannot be auto-labeled VERIFIED from mocked tests. Some surfaces overlap: no concurrent T-03/T-04. Criteria are illustrative; pstack phase specs and planner should be updated to approved exact scope in real repo.
