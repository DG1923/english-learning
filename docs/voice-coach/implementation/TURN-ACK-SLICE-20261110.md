# Voice Coach v2.1 — FC-02 LiveKit Application-level Turn ACK Slice

> **Status:** `DRAFT_RESEARCH_INTEGRATION__NOT_PRODUCTION_AUTHORIZED__NOT_GATE_PASS`  
> Date: 2026-11-10 | Stacked on draft PR #16 (which stacks on #15).  
> Canonical functional baseline: [v2.1](../../documents/voice-speaking-coach-production-spec-v2.md); [79 BDD scenarios](../FEATURE-ACCEPTANCE-CASES-V2.1.md) owner-approved as specifications, **NOT RUN** as full product tests.

## 1. Delivered source code

| File | New contract |
|---|---|
| `apps/backend/src/english_learning_api/domain/voice/livekit_turn_gate.py` | Per-agent-job, synchronous `LiveKitTurnGate` verifies **SDK-derived LiveKit participant identity** vs trusted job dispatch owner, room ID, Chrome source, bounded size, epoch, turn ID and transcript; distinguishes accepted, ack_pending, duplicate, replay_conflict, busy, stale, quota and invalid. ACK never includes learner text |
| `apps/backend/tests/test_livekit_turn_gate.py` | Actual repository pytest source for positive, negative, cross-room/owner, malicious JSON, oversized payload, overlap claim, duplicate, stale epoch and ACK rollback |
| `apps/backend/scripts/livekit_agent.py` | Receives `voice.turn.v1` reliable packet; sends targeted `voice.ack.v1` to the same SDK participant **before** generating tutor reply; tracks completion with `response_epoch`; disables auto `lk.chat` and server audio STT to avoid dual transcript authority; keeps existing TTS/LLM baseline, not silently swapped |
| `apps/web/src/lib/speech/turnProtocol.ts` | Encodes Chrome final turn proposal; validates server ACK/complete/failure only from **agent** on matching room, turn ID, STT epoch and response epoch |
| `apps/web/src/lib/speech/turnProtocol.test.ts` | Contract test definitions for invalid/forged ACK, proposal bounds and correlation |
| `apps/web/src/features/voice/VoicePage.tsx` | Sends proposal via LiveKit `publishData`; learner utterance is **not displayed as accepted** until authoritative ACK; 5s ACK wait plus one **same-ID** retransmission; 45s bounded completion wait; ignores stale sender/response events; no LLM trigger on transport-send success |
| `apps/web/e2e/voice-livekit.e2e.ts` | Updated **synthetic stub** to check no premature UI acceptance, reject unauthorized ACK, duplicate ACK doesn't add another learner turn, and speaker silence alone doesn't close the current response |

## 2. Critical correctness and anti-bypass rules

1. `publishData(...)` success is **transport-only**, not `TurnAccepted`. `turn_ack accepted` is emitted from the agent after admission and before `generate_reply(user_input=...)`. The sender check is **LiveKit SDK participant identity**, not a client-claimed `owner_id`.
2. Turn duplicates preserve their original `response_epoch`, never cause a second tutor generation, and return only metadata. Conflicting reused IDs are rejected. While first ACK publication is in flight, duplicates are `ack_pending`, not falsely accepted.
3. An ACK publication exception rolls back the pending admission so exact retransmission can be admitted. One client retry reuses the **same payload, epoch and turn ID**; packet delivery remains best effort. Some disconnect races remain L2/L3 unverified.
4. Client only trusts agent-origin, expected room + pending `turn_id/stt_epoch/response_epoch`. No transcript is inserted before accepted ACK, and no pending turn is completed by audio silence or wrong response epoch.
5. Real echo and barge-in **NOT SOLVED**: the old browser suppression heuristic is still present; overlap claims are rejected without independent acoustic confirmation. This branch must **not** be advertised as full-duplex voice. The server has **not** been wired to a production-authenticated token issuer; unsafe local dev endpoint remains fail-closed by default through PR #15.
6. The existing worker still uses a legacy Pocket/llama.cpp-aligned path. Owner-selected **Edge TTS + Ollama fixed Qwen2.5 0.5B** remains the target, not a claim of completed migration. Provider legal/privacy, streaming decoder, cancellation, actual 4GiB resource and scoring expert tests remain separately blocked.

## 3. SDK feasibility checks (documentation only; NOT runtime evidence)

- LiveKit JS v2.23: `LocalParticipant.publishData` accepts `{ reliable, topic, destinationIdentities }`: https://docs.livekit.io/reference/client-sdk-js/classes/LocalParticipant.html
- LiveKit Python: `LocalParticipant.publish_data` accepts `destination_identities` and `topic`: https://docs.livekit.io/reference/python/livekit/rtc/participant.html
- Room events have `data_received(DataPacket)`: https://docs.livekit.io/reference/python/livekit/rtc/room.html
- `RoomOptions(text_input=False, audio_input=False)` disables built-in dual text/audio inputs; `AgentSession.generate_reply(user_input=...)` is manual text input: https://docs.livekit.io/agents/multimodality/text/ ; https://docs.livekit.io/agents/logic/sessions/

Documentation supports a **proposed API binding**; exact pinned LiveKit `1.8.x`/JS `2.23.x` behavior is **not independently executed**. Do not treat docs or a passing pure reducer as Gate R compatibility proof.

## 4. Test evidence — precise limitations

Independent, manually reconstructed **mirror** tests run in the current container:

```sh
cd /mnt/data/voice_turn_gate_check
python -m py_compile livekit_turn_gate.py
pytest -q test_gate.py
# 23 passed (standalone mirror: Python gate only)

cd /mnt/data/voice_stt_check
tsc --noEmit --strict --skipLibCheck --target es2023 --lib es2023,dom \
  --module esnext --erasableSyntaxOnly true --moduleResolution bundler \
  sttProvider.ts turnProtocol.ts
node --experimental-transform-types --test turnProtocol.node.test.mjs
# typecheck passed, 6/6 Node test cases passed (standalone mirror)
```

**NOT RUN** against this GitHub branch: backend pytest from installed monorepo, real frontend Vitest/Playwright, `pnpm build`, `make check`, browser mic, real LiveKit packets/AgentSession SDK binding, Edge TTS, physical G50 and 79 full acceptance scenarios. No repository source SHA can be claimed to have these external mirror results as directly executable CI evidence. Red/green full gate and L2 target fixtures are required in real branch CI.

## 5. Independent code review / next-step blockers

- [ ] Full repo CI on exact PR head, test existing tests + new backend/TS/Playwright; fix test failures before merge
- [ ] Independently review LiveKit SDK version, `ctx.job.metadata` trust boundary and authenticated room/token issuer; do not enable dev token in production
- [ ] Verify ACK before generation using **actual** agent and browser, including lost ACK/reconnect, replayed packet, multi-participant attack and forged ACK
- [ ] Integrate authoritative pause/end/timer state machine, response cancellation and durable event fences (current gate is memory only)
- [ ] Resolve Chrome overlap/echo genuine barge-in via isolated minilab, not by trusting client flags or automatically dropping every voice final
- [ ] Validate selected Ollama+Edge runtime and provider terms, 4GiB capacity; no production provider change in this slice
- [ ] Separate T/R/Architecture/P independent sign-offs and **owner Gate E authorization** still OPEN; this PR stays **DRAFT/NO MERGE/NO DEPLOY**

**Verdict:** `FC02_APP_LEVEL_TURN_ACK_CODE_DRAFT__L1_MIRROR_PASS__REAL_SDK_E2E_NOT_RUN__GATES_OPEN`.
