# Research R-VOICE-001 (EXAMPLE: candidates only, not researched in live repo)

Status: PENDING_SPIKE — must validate against repository and installed package versions.
ACs: AC-01/02/03.

## Repo inventory (TODO by agent)
- Inspect actual `VoicePage.tsx`, `webSpeech.ts`, `livekit_agent.py`, package lock versions and tests; capture source paths/line numbers and SHA.
- Read installed LiveKit AgentSession and browser Web Speech API code/docs and official version-specific references.

## Alternatives
| Option | Product-fit proof | Tradeoffs | Decision |
| --- | --- | --- | --- |
| A. Reuse current text/LiveKit inputs with controlled interruption | Not verified: requires browser real mic spike | Low change size, echo risk | SPIKE |
| B. Adopt native audio-input/VAD/turn handling on LiveKit | Not verified: full pipeline integration | Larger change, may support better interruption, needs measurement | SPIKE |
| C. Custom VAD/interruption engine | No proof alternatives fail | High maintenance, safety/echo risks | NOT JUSTIFIED |

Research sources must include official LiveKit API docs for installed version, actual code, design ADRs and validated test logs. Do not mark `REUSE_EXISTING` until decisive experiment passes. Avoid taking a repo README's claims as production proof.
