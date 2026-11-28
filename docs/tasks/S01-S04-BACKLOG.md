# S01–S04 engineering backlog

This planning PR maps the selected Story names to GitHub tickets and the Stitch canvas. The Story roots are [S01 #21](https://github.com/DG1923/english-learning/issues/21), [S02 #19](https://github.com/DG1923/english-learning/issues/19), [S03 #20](https://github.com/DG1923/english-learning/issues/20), [S04 #22](https://github.com/DG1923/english-learning/issues/22). [Story design index](../ui/README.md)

## Work that can run in parallel

Make independent Dev Tasks runnable against checked-in fixtures or existing interfaces. Keep adapters, UI, and tests in their owning feature modules. Schedule final integration after the relevant Dev Tasks complete. Task independence describes the dependency graph. Apply the repository's WIP=1 rule to execution until the owner authorizes a different workflow. [Current harness rules](../harness.md)

S01 and S02 plan the proposed general-purpose Gemma assistant. Keep its staging authorization separate from the existing coaching-first release scope. S03 and S04 use their own feature contracts. [Voice Coach Blueprint](../voice-coach/README.md)

| Story | Dev Task | Surface | Deliverable | Start dependency |
|---|---|---|---|---|
| S01 | [#23](https://github.com/DG1923/english-learning/issues/23) | BE | Authenticated voice session contract | Fixture or existing contract |
| S01 | [#24](https://github.com/DG1923/english-learning/issues/24) | UI/FE | Voice screen with fixture-backed states | Fixture or existing contract |
| S01 | [#25](https://github.com/DG1923/english-learning/issues/25) | AI | LangChain Gemma audio adapter | Fixture or existing contract |
| S01 | [#26](https://github.com/DG1923/english-learning/issues/26) | BE/AI | Stream Pocket PCM and cancel synthesis | Fixture or existing contract |
| S01 | [#27](https://github.com/DG1923/english-learning/issues/27) | FE/BE | Connect the voice screen to an authenticated room | [#23](https://github.com/DG1923/english-learning/issues/23) + [#24](https://github.com/DG1923/english-learning/issues/24) + [#25](https://github.com/DG1923/english-learning/issues/25) + [#26](https://github.com/DG1923/english-learning/issues/26) |
| S02 | [#28](https://github.com/DG1923/english-learning/issues/28) | BE/AI | Commit one turn and fence interrupted audio | [#23](https://github.com/DG1923/english-learning/issues/23) |
| S02 | [#29](https://github.com/DG1923/english-learning/issues/29) | UI/FE | Show reconnect, overload and retry states | [#24](https://github.com/DG1923/english-learning/issues/24) |
| S02 | [#30](https://github.com/DG1923/english-learning/issues/30) | BE | Bound inference admission and instrument latency | [#25](https://github.com/DG1923/english-learning/issues/25) |
| S02 | [#31](https://github.com/DG1923/english-learning/issues/31) | QA/FE/BE | Validate voice recovery and capacity through WebRTC | [#27](https://github.com/DG1923/english-learning/issues/27) + [#28](https://github.com/DG1923/english-learning/issues/28) + [#29](https://github.com/DG1923/english-learning/issues/29) + [#30](https://github.com/DG1923/english-learning/issues/30) |
| S03 | [#32](https://github.com/DG1923/english-learning/issues/32) | BE | Stabilize timed transcript contract | Fixture or existing contract |
| S03 | [#34](https://github.com/DG1923/english-learning/issues/34) | UI/FE | Replay and loop a selected YouTube sentence | Fixture or existing contract |
| S04 | [#33](https://github.com/DG1923/english-learning/issues/33) | BE/Data | Serve sourced vocabulary with independent filters | Fixture or existing contract |
| S04 | [#35](https://github.com/DG1923/english-learning/issues/35) | BE | Store idempotent personal review progress | Fixture or existing contract |
| S04 | [#36](https://github.com/DG1923/english-learning/issues/36) | UI/FE | Study and review a vocabulary card | Fixture or existing contract |

S02 completes after S01 provides the real media path. Its fixture-level turn tests, recovery UI, and admission work follow their individual dependencies. The real cancellation subtask waits for the Gemma and Pocket adapters. S03 browser fixture work can start before transcript hardening, while real-player verification waits for that contract. S04 catalog and review define a shared word ID, request shapes and response examples. The UI starts with fixtures and completes real integration after both APIs are available.

## Subtasks

| Dev Task | GitHub Subtasks |
|---|---|
| #23 | [#37](https://github.com/DG1923/english-learning/issues/37) · [#40](https://github.com/DG1923/english-learning/issues/40) |
| #24 | [#39](https://github.com/DG1923/english-learning/issues/39) · [#38](https://github.com/DG1923/english-learning/issues/38) |
| #25 | [#43](https://github.com/DG1923/english-learning/issues/43) · [#41](https://github.com/DG1923/english-learning/issues/41) |
| #26 | [#42](https://github.com/DG1923/english-learning/issues/42) · [#44](https://github.com/DG1923/english-learning/issues/44) |
| #27 | [#45](https://github.com/DG1923/english-learning/issues/45) · [#46](https://github.com/DG1923/english-learning/issues/46) |
| #28 | [#47](https://github.com/DG1923/english-learning/issues/47) · [#48](https://github.com/DG1923/english-learning/issues/48) |
| #29 | [#49](https://github.com/DG1923/english-learning/issues/49) · [#50](https://github.com/DG1923/english-learning/issues/50) |
| #30 | [#51](https://github.com/DG1923/english-learning/issues/51) · [#52](https://github.com/DG1923/english-learning/issues/52) |
| #31 | [#53](https://github.com/DG1923/english-learning/issues/53) · [#54](https://github.com/DG1923/english-learning/issues/54) |
| #32 | [#55](https://github.com/DG1923/english-learning/issues/55) · [#56](https://github.com/DG1923/english-learning/issues/56) |
| #34 | [#57](https://github.com/DG1923/english-learning/issues/57) · [#58](https://github.com/DG1923/english-learning/issues/58) |
| #33 | [#59](https://github.com/DG1923/english-learning/issues/59) · [#60](https://github.com/DG1923/english-learning/issues/60) |
| #35 | [#61](https://github.com/DG1923/english-learning/issues/61) · [#62](https://github.com/DG1923/english-learning/issues/62) |
| #36 | [#63](https://github.com/DG1923/english-learning/issues/63) · [#64](https://github.com/DG1923/english-learning/issues/64) |

## System and technical decisions

| Area | Choice and reason | Trade-off and verification |
|---|---|---|
| Voice session and media | Server-owned identity and scoped LiveKit room. Reuse LiveKit room and turn events. | Auth and dispatch add failure paths. Test token forgery, rejected joins, duplicate finals and clean closure. |
| Voice generation | LangChain Gemma audio adapter and gradual Pocket PCM. Use one authoritative turn and a response epoch for cancel. | Structured Gemma output delays synthesis until a complete reply. PCM streaming reduces output buffering and requires cancellation cleanup. Measure first audible, queue wait and stale chunks. |
| Inference capacity | Bound active turns per session and globally. Return a typed busy outcome when admission is full. | Bounded load protects useful latency at the cost of admitting fewer requests. Report busy and timeout counts separately. |
| Shadowing | Reuse the transcript API, timed captions and the YouTube player. The current sentence is the playback unit. | Caching reduces repeat fetches. Captions can be unavailable. Test seek, end time and repeated replay without timer growth. |
| Vocabulary | Use a sourced small catalog, independent exam and CEFR filters, and deterministic Again/Got it review scheduling. | Curated data has limited initial coverage. A simple review rule is easy to test. Test pagination, provenance, idempotency and cross-user access. |

## PR and Definition of Done

- Create one branch per Dev Task from the agreed base, named `voice-<GitHub issue number>`. Subtasks share that branch unless they need an independent PR. This backlog-only PR uses `voice-21` as its Story anchor.
- Record the requirement or acceptance item, expected failing case, exact test command and observed result. Include the technical choice, trade-off, and the rollback or disable path for the change.
- Review bugs and missing cases, performance under realistic input, and ease of maintenance. A runtime PR must show the smallest relevant test and `make check` for cross-area changes.
- Use Orca and computer use to verify the user path for UI changes against Stitch. Capture desktop and 390 px layouts, keyboard interaction, and applicable loading or recovery behavior.
- Use actual Chrome WebRTC, mic and output-device evidence for physical voice acceptance. Keep browser fixtures and production-path capacity results distinct.
- Close the parent Story when its Dev Tasks are integrated and its outcomes verified.
