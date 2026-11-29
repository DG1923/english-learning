import { describe, expect, it } from "vitest"
// Both fixtures are read as raw strings (vite/client's *?raw declaration), so
// `tsc -b` needs no resolveJsonModule and no source fixture is edited.
import s02Raw from "../../../../../docs/contracts/fixtures/s02-voice-recovery-vectors.fixture.json?raw"
import s01Raw from "../../../../../docs/contracts/fixtures/s01-voice-session-turn.fixture.json?raw"

// TIER A ONLY. This file replays #47/#37 contract vectors with a pure,
// synchronous state machine. It proves event/epoch algebra and boundary
// classification, not a browser, server, provider, LiveKit room, physical
// audio or UI behavior. The state machine NEVER reads an `expect` field to
// decide an outcome: every decision comes from independently supplied event
// inputs (turn_id, final_text, epochs, at_ms) and the #37 rules. See
// docs/contracts/s02-50-recovery-test-evidence.md for the runtime plan.

type S02Event = {
  event: string
  candidate?: string
  producer?: string
  turn_id?: string
  stt_epoch?: number
  session_epoch?: number
  response_epoch?: number
  old_response_epoch?: number
  audio_chunk_seq?: number
  at_ms?: number
  grace_deadline_ms?: number
  final_text?: string
  text_segment_id?: string
  text_class?: string
  reason?: string
  expect?: Record<string, unknown>
}

type S02Vector = {
  id: string
  status: string
  parameters?: { hesitation_gap_ms?: number[]; binding?: string }
  initial_event_timeline: S02Event[]
  expected_observable_result: Record<string, unknown>
  competing_input_candidates_at_boundary?: S02Event[]
  requested_inputs_at_boundary?: S02Event[]
  expected_outputs?: { runtime_assertion_made: boolean }
  exact_boundary_policy?: string
  open_item_refs?: string[]
}

type S01Step = {
  event: string
  principal?: string
  uses?: string[]
  body_fields?: string[]
  expect?: Record<string, unknown>
}

type S01Fixture = {
  contract_version: string
  status: string
  synthetic_ids: { owner_a: string; session_a: string; room_a: string }
  epoch_rules: { initial_response_epoch: number }
  scenarios: Array<{ id: string; steps: S01Step[] }>
}

const recovery = JSON.parse(s02Raw) as {
  contract_version: string
  status: string
  case_result_policy: { default: string; runtime_pass_claimed: boolean }
  open_items_proposed: Array<{ id: string; status: string }>
  vectors: S02Vector[]
}
const base = JSON.parse(s01Raw) as S01Fixture

function vector(id: string): S02Vector {
  const found = recovery.vectors.find((v) => v.id === id)
  if (!found) throw new Error(`missing #47 vector: ${id}`)
  return found
}

// Product inputs supplied by the coordinator. They are inputs to this test,
// not a provider/stack selection made here and not a runtime configuration.
const PRODUCT_INPUTS = {
  primaryTutor: "gemma-4",
  fallbackTutor: "qwen",
  fallbackTimeoutMs: 10_000,
  tts: "pocket-7m",
}

type State = {
  sessionEpoch: number
  sttEpoch: number
  responseEpoch: number
  activeEpoch: number | null
  committed: Map<string, string>
  duplicates: number
  conflicts: number
  rejects: string[]
  modelCalls: number
  responses: number
  published: number
  dropped: number
  dropReasons: string[]
  terminal: boolean
  terminalReason: string | null
  report: boolean
  observerStopSeen: boolean
  decisions: string[]
}

function fresh(overrides: Partial<State> = {}): State {
  return {
    sessionEpoch: 1,
    sttEpoch: 1,
    responseEpoch: 0,
    activeEpoch: null,
    committed: new Map<string, string>(),
    duplicates: 0,
    conflicts: 0,
    rejects: [],
    modelCalls: 0,
    responses: 0,
    published: 0,
    dropped: 0,
    dropReasons: [],
    terminal: false,
    terminalReason: null,
    report: false,
    observerStopSeen: false,
    decisions: [],
    ...overrides,
  }
}

// Owner-approved precedence (DECISIONS T-07 / #37 §3 item 6). Determined
// contract behavior; the *atomic* same-timestamp tie-break stays OPEN.
const terminalPrecedence = ["new_turn", "expiry", "confirmed_disconnect", "manual"]
function requestTerminal(s: State, reason: "manual" | "confirmed_disconnect" | "expiry"): void {
  if (
    s.terminal &&
    terminalPrecedence.indexOf(s.terminalReason ?? "new_turn") >= terminalPrecedence.indexOf(reason)
  ) {
    return
  }
  s.terminal = true
  s.terminalReason = reason
  s.report = reason === "expiry"
  s.activeEpoch = null
}

function apply(s: State, e: S02Event): void {
  switch (e.event) {
    case "SttInterim":
      s.decisions.push("SttInterim")
      return
    case "SttFinalProposed": {
      if (s.terminal) {
        s.rejects.push("terminal")
        return
      }
      if (e.session_epoch !== undefined && e.session_epoch !== s.sessionEpoch) {
        s.rejects.push("stale_session_epoch")
        return
      }
      if (e.stt_epoch !== undefined && e.stt_epoch < s.sttEpoch) {
        s.rejects.push("stale_stt_epoch")
        return
      }
      if (e.stt_epoch !== undefined && e.stt_epoch > s.sttEpoch) s.sttEpoch = e.stt_epoch
      const turnId = e.turn_id
      if (turnId === undefined) {
        s.rejects.push("missing_turn_id")
        return
      }
      if (s.committed.has(turnId)) {
        if (e.final_text === s.committed.get(turnId)) {
          s.duplicates += 1
          s.decisions.push("TurnDuplicate")
        } else {
          s.conflicts += 1
          s.decisions.push("TurnConflictRejected")
        }
        return
      }
      s.committed.set(turnId, e.final_text ?? "")
      s.modelCalls += 1
      s.decisions.push("TurnAccepted")
      return
    }
    case "ResponseControl.start":
      if (s.terminal) {
        s.dropped += 1
        s.dropReasons.push("terminal")
        return
      }
      s.responseEpoch = e.response_epoch ?? s.responseEpoch + 1
      s.activeEpoch = s.responseEpoch
      s.responses += 1
      s.decisions.push("ResponseControl.start")
      return
    case "ResponseControl.cancel":
    case "ResponseControl.end":
      s.responseEpoch = e.response_epoch ?? s.responseEpoch + 1
      s.activeEpoch = null
      s.decisions.push(e.event)
      return
    case "StaleAudioDropped":
      if (s.terminal) {
        s.dropped += 1
        s.dropReasons.push("terminal")
        return
      }
      if (e.response_epoch !== s.activeEpoch) {
        s.dropped += 1
        s.dropReasons.push("epoch_not_current")
      } else {
        s.published += 1
      }
      return
    case "ReconnectPending":
      s.decisions.push("ReconnectPending")
      return
    case "ReconnectRecovered":
      s.decisions.push(s.terminal ? "ReconnectIgnored:terminal" : "ReconnectRecovered")
      return
    case "ConfirmedLost":
      if (!s.terminal) requestTerminal(s, "confirmed_disconnect")
      return
    case "ManualEnd":
      requestTerminal(s, "manual")
      return
    case "ExpiryReached":
      requestTerminal(s, "expiry")
      return
    case "SessionTerminated":
      requestTerminal(s, (e.reason as "manual" | "confirmed_disconnect" | "expiry") ?? "manual")
      return
    case "ReportReady":
      s.report = true
      return
    case "OutputStopped":
      // Observer metadata only: it never changes epochs, commits or publish
      // state, and it is never derived from a cancel call in this machine.
      s.observerStopSeen = true
      s.decisions.push("OutputStopped:observer_metadata")
      return
    // Timelines mix inputs with expected-output labels; those labels are
    // intentionally ignored so no assertion can drive its own input.
    case "TurnAccepted":
    case "TurnDuplicate":
    case "TurnRejected":
    case "TurnConflictRejected":
    case "ResponseCancelRequested":
      return
    case "InterruptConfirmed":
    case "SpeechCandidate":
    case "FirstAudibleObserved":
    case "TimerStarted":
      s.decisions.push(e.event)
      return
    default:
      throw new Error(`unmapped event: ${e.event}`)
  }
}

function replay(events: S02Event[], start: State = fresh()): State {
  const s: State = {
    ...start,
    committed: new Map(start.committed),
    rejects: [...start.rejects],
    dropReasons: [...start.dropReasons],
    decisions: [...start.decisions],
  }
  for (const e of events) apply(s, e)
  return s
}

const final = (turnId: string, sttEpoch: number, text: string, extra: Partial<S02Event> = {}): S02Event => ({
  event: "SttFinalProposed",
  producer: "browser-stt",
  turn_id: turnId,
  stt_epoch: sttEpoch,
  final_text: text,
  ...extra,
})
const interim = (segment: string, atMs?: number): S02Event => ({
  event: "SttInterim",
  producer: "browser-stt",
  text_segment_id: segment,
  ...(atMs === undefined ? {} : { at_ms: atMs }),
})
const start = (old: number, epoch: number): S02Event => ({
  event: "ResponseControl.start",
  old_response_epoch: old,
  response_epoch: epoch,
})
const cancel = (old: number, epoch: number): S02Event => ({
  event: "ResponseControl.cancel",
  old_response_epoch: old,
  response_epoch: epoch,
})
const end = (old: number, epoch: number): S02Event => ({
  event: "ResponseControl.end",
  old_response_epoch: old,
  response_epoch: epoch,
})
const pcm = (epoch: number, seq: number): S02Event => ({
  event: "StaleAudioDropped",
  producer: "tts-adapter",
  response_epoch: epoch,
  audio_chunk_seq: seq,
})
const observerStop = (): S02Event => ({ event: "OutputStopped", producer: "observer" })
const pending = (deadline = 5000): S02Event => ({
  event: "ReconnectPending",
  at_ms: 0,
  grace_deadline_ms: deadline,
})
const recovered = (atMs: number): S02Event => ({ event: "ReconnectRecovered", at_ms: atMs })
const manualEnd = (): S02Event => ({ event: "ManualEnd" })
const expiry = (): S02Event => ({ event: "ExpiryReached" })
const terminated = (reason: string): S02Event => ({ event: "SessionTerminated", reason })

// Deterministic admission oracle: capacity and arrivals are independent
// inputs, not an approved concurrency threshold or a runtime implementation.
function createAdmissionOracle(admissionLimit: number) {
  const state = { active: 0, admitted: [] as string[], rejected: [] as string[] }
  return {
    state,
    arrive(sessionId: string, provider = PRODUCT_INPUTS.primaryTutor, swapAuthorized = false) {
      if (provider !== PRODUCT_INPUTS.primaryTutor && !swapAuthorized) {
        throw new Error("silent provider/model swap")
      }
      if (state.active >= admissionLimit) {
        state.rejected.push(sessionId)
        return { status: "BUSY" as const, retryable: true, sessionCreated: false }
      }
      state.active += 1
      state.admitted.push(sessionId)
      return { status: "ACCEPTED" as const, retryable: false, sessionCreated: true }
    },
    release(sessionId: string) {
      state.active -= 1
      state.admitted = state.admitted.filter((id) => id !== sessionId)
    },
  }
}

// Owner/room gate driven by #37 T5 inputs and the synthetic ownership map
// declared in the #37 fixture. It models the contract's non-transfer rule,
// not an HTTP server or a token issuer.
function createOwnerGate(ownership: { sessions: Record<string, string>; rooms: Record<string, string> }) {
  return {
    check(principal: string, sessionId: string, roomId: string) {
      const sessionOwner = ownership.sessions[sessionId]
      const roomOwner = ownership.rooms[roomId]
      const allowed = sessionOwner !== undefined && sessionOwner === principal && roomOwner === principal
      return { allowed, http: allowed ? 200 : 404, join: allowed }
    },
  }
}

describe("fixture provenance (#47 + #37)", () => {
  it("#47 stays a synthetic NOT_RUN vector set with no runtime PASS", () => {
    expect(recovery.contract_version).toBe("s02-voice-recovery-vectors/V1")
    expect(recovery.case_result_policy.default).toBe("NOT_RUN")
    expect(recovery.case_result_policy.runtime_pass_claimed).toBe(false)
    expect(recovery.vectors.every((v) => v.status === "NOT_RUN")).toBe(true)
    expect(recovery.open_items_proposed.map((i) => i.id)).toEqual([
      "OPEN-RECONNECT-EXACT-BOUNDARY",
      "OPEN-DISCONNECT-CONFIRMATION-EVENT",
      "OPEN-ATOMIC-TERMINAL-TIEBREAK",
      "OPEN-PAUSE-INFLIGHT-AUDIO",
    ])
    expect(recovery.open_items_proposed.every((i) => i.status === "PROPOSED__OWNER_DECISION_OPEN")).toBe(true)
    expect(recovery.vectors.map((v) => v.id)).toContain("S02-HES-02")
  })

  it("#37 supplies independent T5 ownership inputs and the epoch rule", () => {
    expect(base.contract_version).toBe("s01-session-turn/V1")
    expect(base.status).toBe("PLANNING_FIXTURE_SYNTHETIC_ONLY_NOT_RUN")
    expect(base.epoch_rules.initial_response_epoch).toBe(0)
    const t5 = base.scenarios.find((scenario) => scenario.id === "T5_PLANNED_DENIALS")
    expect(t5?.steps[0].event).toBe("OwnerMismatchDenied")
    expect(t5?.steps[0].uses).toEqual([base.synthetic_ids.session_a, base.synthetic_ids.room_a])
  })
})

describe("hesitation coverage (#47 S02-HES-01 / S02-HES-02)", () => {
  it("S02-HES-01@1100ms: gap emits only interims; the single final commits once", () => {
    const v = vector("S02-HES-01")
    expect(v.parameters?.hesitation_gap_ms).toContain(1100)
    expect(v.parameters?.binding).toContain("at_ms_after_first_interim")
    const during = replay([interim("seg-a"), interim("seg-b", 1100)])
    expect(during.decisions.filter((d) => d === "SttInterim")).toHaveLength(2)
    expect(during.committed.size).toBe(0)
    expect(during.modelCalls).toBe(0)
    expect(during.responses).toBe(0)
    const after = replay([interim("seg-a"), interim("seg-b", 1100), final("turn-s01-0001", 1, "we went"), start(0, 1)])
    expect(after.committed.size).toBe(1)
    expect(after.modelCalls).toBe(1)
    expect(after.responses).toBe(1)
    expect(after.activeEpoch).toBe(1)
  })

  it("S02-HES-01@500ms: the shorter parameter run has the same single-commit result", () => {
    const v = vector("S02-HES-01")
    expect(v.parameters?.hesitation_gap_ms).toContain(500)
    const during = replay([interim("seg-a"), interim("seg-b", 500)])
    expect(during.committed.size).toBe(0)
    expect(during.modelCalls).toBe(0)
    const after = replay([interim("seg-a"), interim("seg-b", 500), final("turn-s01-0001", 1, "we went"), start(0, 1)])
    expect(after.committed.size).toBe(1)
    expect(after.modelCalls).toBe(1)
    expect(after.responses).toBe(1)
    expect(after.activeEpoch).toBe(1)
  })

  it("S02-HES-02: word-search final is one turn with no coach-minted turn or forced completion", () => {
    const v = vector("S02-HES-02")
    const finals = v.initial_event_timeline.filter((e) => e.event === "SttFinalProposed")
    expect(finals).toHaveLength(1)
    expect(finals[0].turn_id).toBe("turn-s01-0001")
    expect(finals[0].text_class).toBe("word_search_hesitation")
    const s = replay([
      final("turn-s01-0001", 1, "the, uh, the thing", { text_class: "word_search_hesitation" }),
      start(0, 1),
    ])
    expect([...s.committed.keys()]).toEqual(["turn-s01-0001"])
    expect(s.modelCalls).toBe(1)
    expect(s.responses).toBe(1)
    expect(s.decisions.filter((d) => d === "TurnAccepted")).toHaveLength(1)
    expect(v.expected_observable_result.forced_sentence_completion).toBe(false)
    expect(v.expected_observable_result.coach_created_new_learner_turn_id).toBe(false)
  })
})

describe("retry and duplicate final (#47 S02-DUP-01/02/03)", () => {
  it("same final text on the same turn_id is a duplicate with no second response", () => {
    const v = vector("S02-DUP-01")
    const text = "I went to school"
    const s = replay([final("turn-s01-0001", 1, text), start(0, 1), final("turn-s01-0001", 1, text)])
    expect(s.duplicates).toBe(1)
    expect(s.conflicts).toBe(0)
    expect(s.committed.size).toBe(1)
    expect(s.modelCalls).toBe(1)
    expect(s.responses).toBe(1)
    expect(s.activeEpoch).toBe(1)
    expect(v.expected_observable_result.duplicate_no_new_response).toBe(true)
  })

  it("different text on the same turn_id is a conflict, not a retry commit", () => {
    const v = vector("S02-DUP-02")
    const s = replay([
      final("turn-s01-0001", 1, "first text"),
      start(0, 1),
      final("turn-s01-0001", 1, "different text"),
    ])
    expect(s.conflicts).toBe(1)
    expect(s.duplicates).toBe(0)
    expect(s.committed.size).toBe(1)
    expect(s.modelCalls).toBe(1)
    expect(s.responses).toBe(1)
    expect(v.expected_observable_result.conflicting_commit).toBe(false)
  })

  it("a coaching retry uses a new turn_id and advances the epoch by one", () => {
    const s = replay([
      final("turn-s01-0001", 1, "first attempt"),
      start(0, 1),
      final("turn-s01-0002", 1, "corrected attempt"),
      start(1, 2),
    ])
    expect([...s.committed.keys()]).toEqual(["turn-s01-0001", "turn-s01-0002"])
    expect(s.modelCalls).toBe(2)
    expect(s.responses).toBe(2)
    expect(s.responseEpoch).toBe(2)
    expect(s.activeEpoch).toBe(2)
    expect(vector("S02-DUP-02").exact_boundary_policy).toContain("new turn_id")
  })

  it("a late final from a restarted recognizer is rejected with zero model calls", () => {
    const v = vector("S02-DUP-03")
    const s = replay([
      final("turn-s01-0002", 2, "current recognizer"),
      start(0, 1),
      final("turn-s01-0001", 1, "old recognizer"),
    ])
    expect(s.rejects).toContain("stale_stt_epoch")
    expect([...s.committed.keys()]).toEqual(["turn-s01-0002"])
    expect(s.modelCalls).toBe(1)
    expect(s.responses).toBe(1)
    expect(Number(v.expected_observable_result.model_calls_from_stale_final)).toBe(0)
  })

  it("reconnect and a new final after manual End cannot reactivate the session", () => {
    const ended = replay([manualEnd()], fresh({ responseEpoch: 3, activeEpoch: 3 }))
    const s = replay([pending(5000), recovered(100), final("turn-s01-0002", 1, "late")], ended)
    expect(s.decisions).toContain("ReconnectIgnored:terminal")
    expect(s.rejects).toContain("terminal")
    expect(s.committed.size).toBe(0)
    expect(s.responses).toBe(0)
    expect(s.terminalReason).toBe("manual")
  })
})

describe("overload admission oracle (contract F-C2; no approved capacity)", () => {
  it("over-capacity arrivals are retryable BUSY with no session and a retained failure", () => {
    const gate = createAdmissionOracle(1)
    const accepted = gate.arrive("sess-a")
    const busy = gate.arrive("sess-b")
    expect(accepted.sessionCreated).toBe(true)
    expect(busy).toEqual({ status: "BUSY", retryable: true, sessionCreated: false })
    expect(gate.state.rejected).toEqual(["sess-b"])
    gate.release("sess-a")
    expect(gate.arrive("sess-c").status).toBe("ACCEPTED")
    expect(gate.state.rejected).toHaveLength(1)
  })

  it("no silent provider swap; the supplied fallback/timeout/tts inputs are not a runtime claim", () => {
    expect(PRODUCT_INPUTS).toEqual({
      primaryTutor: "gemma-4",
      fallbackTutor: "qwen",
      fallbackTimeoutMs: 10_000,
      tts: "pocket-7m",
    })
    const gate = createAdmissionOracle(1)
    gate.arrive("sess-a")
    expect(() => gate.arrive("sess-b", PRODUCT_INPUTS.fallbackTutor)).toThrow("silent provider/model swap")
    expect(gate.state.rejected).toEqual([])
    expect(gate.arrive("sess-b", PRODUCT_INPUTS.fallbackTutor, true).status).toBe("BUSY")
    gate.release("sess-a")
    expect(gate.arrive("sess-b", PRODUCT_INPUTS.fallbackTutor, true).status).toBe("ACCEPTED")
  })
})

describe("stale callbacks, cancel and epoch fencing (#47 S02-STALE-01)", () => {
  it("cancel fences epoch 1, a late epoch-1 chunk is dropped, and the new turn starts at 3", () => {
    const v = vector("S02-STALE-01")
    const s = replay([
      final("turn-s01-0001", 1, "hello"),
      start(0, 1),
      cancel(1, 2),
      pcm(1, 1),
      final("turn-s01-0002", 1, "next"),
      start(2, 3),
    ])
    expect(s.decisions).toContain("ResponseControl.cancel")
    expect(s.responseEpoch).toBe(3)
    expect(s.activeEpoch).toBe(3)
    expect(s.responses).toBe(2)
    expect(s.published).toBe(0)
    expect(s.dropped).toBe(1)
    expect(s.dropReasons).toEqual(["epoch_not_current"])
    expect(v.expected_observable_result.stale_chunk_published).toBe(false)
  })

  it("OutputStopped is observer metadata, not cancel-derived stop proof", () => {
    const stopEvent = vector("S02-STALE-01").initial_event_timeline.find((e) => e.event === "OutputStopped")
    expect(stopEvent?.producer).toBe("observer")
    expect(stopEvent?.expect?.measured).toBe("physical_audible_stop")
    expect(String(stopEvent?.expect?.not_inferred_from)).toContain("tts.cancel")
    const cancelledOnly = replay([final("turn-s01-0001", 1, "hello"), start(0, 1), cancel(1, 2)])
    const observed = replay([final("turn-s01-0001", 1, "hello"), start(0, 1), cancel(1, 2), observerStop()])
    expect(cancelledOnly.observerStopSeen).toBe(false)
    expect(observed.observerStopSeen).toBe(true)
    expect(observed.activeEpoch).toBeNull()
    expect(observed.published).toBe(0)
  })

  it("a stale session_epoch callback cannot commit on a newer session", () => {
    const s = replay([final("turn-s01-0099", 1, "old session", { session_epoch: 0 })])
    expect(s.rejects).toContain("stale_session_epoch")
    expect(s.committed.size).toBe(0)
    expect(s.modelCalls).toBe(0)
  })
})

describe("reconnect/expiry boundaries that the contract already determines", () => {
  it("S02-REC-01: recovery at 4999 ms keeps the same session and active epoch 3", () => {
    const v = vector("S02-REC-01")
    const pendingEvent = v.initial_event_timeline.find((e) => e.event === "ReconnectPending")
    const recoveredEvent = v.initial_event_timeline.find((e) => e.event === "ReconnectRecovered")
    expect(pendingEvent?.at_ms).toBe(0)
    expect(pendingEvent?.grace_deadline_ms).toBe(5000)
    expect(recoveredEvent?.at_ms).toBe(4999)
    const s = replay(v.initial_event_timeline, fresh({ responseEpoch: 3, activeEpoch: 3 }))
    expect(s.decisions).toContain("ReconnectRecovered")
    expect(s.terminal).toBe(false)
    expect(s.activeEpoch).toBe(3)
    expect(s.responses).toBe(0)
    expect(s.committed.size).toBe(0)
  })

  it("S02-REC-02: 5001 ms plus confirmed loss is terminal and fences late callbacks", () => {
    const v = vector("S02-REC-02")
    const lost = v.initial_event_timeline.find((e) => e.event === "ConfirmedLost")
    expect(lost?.at_ms).toBe(5001)
    const s = replay(v.initial_event_timeline, fresh({ responseEpoch: 3, activeEpoch: 3 }))
    expect(s.terminalReason).toBe("confirmed_disconnect")
    expect(s.report).toBe(false)
    expect(s.activeEpoch).toBeNull()
    expect(s.responses).toBe(0)
    expect(s.rejects).toContain("terminal")
    expect(s.dropped).toBeGreaterThanOrEqual(1)
  })

  it("S02-REC-04: approved precedence selects manual in every same-timestamp order", () => {
    const v = vector("S02-REC-04")
    const inputs = (v.requested_inputs_at_boundary ?? []).map((e) => ({ ...e, event: e.candidate ?? e.event }))
    expect(inputs).toHaveLength(4)
    expect(inputs.every((e) => e.at_ms === 5000)).toBe(true)
    const rank: Record<string, number> = { ManualEnd: 3, ConfirmedLost: 2, ExpiryReached: 1 }
    const batch = (events: S02Event[]) => [...events].sort((a, b) => (rank[b.event] ?? 0) - (rank[a.event] ?? 0))
    for (const order of [inputs, [...inputs].reverse(), [inputs[3], inputs[0], inputs[2], inputs[1]]]) {
      const s = replay([...v.initial_event_timeline, ...batch(order), pcm(3, 1)], fresh({ responseEpoch: 3, activeEpoch: 3 }))
      expect(s.terminalReason).toBe("manual")
      expect(s.report).toBe(false)
      expect(s.committed.size).toBe(0)
      expect(s.rejects).toContain("terminal")
      expect(s.activeEpoch).toBeNull()
      expect(s.dropped).toBe(1)
    }
    expect(v.expected_outputs?.runtime_assertion_made).toBe(false)
  })

  it("expiry as sole boundary completes the bounded turn and reports visually", () => {
    const v = vector("S02-REC-04")
    const s = replay(
      [expiry(), end(3, 4), { event: "ReportReady" }, terminated("expiry"), pcm(3, 1)],
      fresh({
        responseEpoch: 3,
        activeEpoch: 3,
        committed: new Map([["turn-s01-0001", "bounded turn"]]),
      }),
    )
    expect(s.terminalReason).toBe("expiry")
    expect(s.responseEpoch).toBe(4)
    expect(s.activeEpoch).toBeNull()
    expect([...s.committed.keys()]).toEqual(["turn-s01-0001"])
    expect(s.responses).toBe(0)
    expect(s.report).toBe(true)
    expect(s.dropped).toBe(1)
    expect(String(v.expected_observable_result.expiry_only_comparison)).toContain("visual-only")
  })
})

describe("unresolved contract boundary (no outcome asserted)", () => {
  it("S02-REC-03 at exactly 5000 ms stays OPEN with no winner and no runtime PASS", () => {
    const v = vector("S02-REC-03")
    const candidates = v.competing_input_candidates_at_boundary ?? []
    expect(candidates.map((c) => c.candidate).sort()).toEqual(["ConfirmedLost", "ReconnectRecovered"])
    expect(candidates.every((c) => c.at_ms === 5000)).toBe(true)
    expect(v.expected_observable_result.winning_candidate).toBe("OPEN__NOT_SELECTED_BY_THIS_FIXTURE")
    expect(v.expected_observable_result.selection_status).toBe("PROPOSED__OWNER_DECISION_OPEN")
    expect(v.expected_observable_result.pass_claimed).toBe(false)
    expect(v.expected_observable_result.dual_active_session).toBe(false)
    expect(v.open_item_refs).toContain("OPEN-RECONNECT-EXACT-BOUNDARY")
    // Deliberately no replay: the contract has not selected a winner, so no
    // branch outcome is asserted and no fake selection stands in for one.
  })
})

describe("owner/room non-transfer (#37 T5_PLANNED_DENIALS, tier A only)", () => {
  it("a foreign principal cannot use another owner's session or room", () => {
    const step = base.scenarios.find((s) => s.id === "T5_PLANNED_DENIALS")?.steps[0]
    const principal = step?.principal ?? ""
    const [sessionId, roomId] = step?.uses ?? []
    expect(step?.event).toBe("OwnerMismatchDenied")
    expect(principal).toBe("own-s01-b")
    expect([sessionId, roomId]).toEqual([base.synthetic_ids.session_a, base.synthetic_ids.room_a])
    const gate = createOwnerGate({
      sessions: { [base.synthetic_ids.session_a]: base.synthetic_ids.owner_a },
      rooms: { [base.synthetic_ids.room_a]: base.synthetic_ids.owner_a },
    })
    const denied = gate.check(principal, sessionId, roomId)
    expect(denied.allowed).toBe(false)
    expect(denied.http).toBe(Number(step?.expect?.http))
    expect(denied.join).toBe(false)
    const owner = gate.check(base.synthetic_ids.owner_a, sessionId, roomId)
    expect(owner.allowed).toBe(true)
    expect(owner.http).toBe(200)
    expect(owner.join).toBe(true)
  })
})
