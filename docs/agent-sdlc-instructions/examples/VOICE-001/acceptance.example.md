# Acceptance contract (EXAMPLE, NOT APPROVED)

Status: DRAFT; spec: phase-spec.example.md; real target environment must be defined by owner before coding.

| AC | SC | Test layer | Mock allowed? | Expected behavior | Status |
| --- | --- | --- | --- | --- | --- |
| AC-01 | SC-01 | Real mic + speaker browser E2E | No | TTS interrupts, utterance reaches agent, next reply follows | NOT_RUN |
| AC-02 | SC-02 | Real mic + loudspeaker/headphone as approved | No | Tutor echo alone doesn't create user turn | NOT_RUN |
| AC-03 | SC-03 | Browser/session + real path | Limited for UI state; not for acceptance | 5 consecutive turns after interruption, listening resumes | NOT_RUN |
| NFR-01 | SC-04 | Raw E2E timestamps for >=20 warm turns/model | No | p50/p95, target pending approval | NOT_RUN |

## SC-01
Given actual tutor audio playing on declared browser+device+LiveKit environment.
When the learner speaks an utterance before tutor finishes.
Then tutor playback stops within owner-approved threshold, that utterance becomes next learner turn, response matches the user utterance, and listening resumes.
Required evidence: browser/agent event logs, timestamps, current commit, app versions, privacy-safe audio observation record.

## SC-02 (negative)
Given tutor TTS audible but learner silent, and setup is the one owner plans to support.
When tutor playback continues.
Then no false learner turn is attributed to the tutor. Required evidence: same route, log and negative sample protocol.

## SC-03
Given interruption succeeded and session is live. When 5 turn exchanges occur and tab switched/minimized then restored. Then tutor and mic remain usable and session state is consistent. Test close/reopen separately.

## SC-04
Given warmed system and declared environment. When 20+ learner turns per selected model are measured. Then store raw speech-end->first-audio results, compute p50/p95 on same per-turn samples, and compare to *approved* numerical targets. Do not infer from component medians.

## Anti-bypass
Existing mock-only tests for suppressing transcript while tutor speaks cannot serve as SC-01 proof; current behavior likely contradicts AC-01. Existing tests may need architecture migration, but no spec rewrite without owner approval.
