import { describe, expect, it } from "vitest"
// Fixture text is read as a string (vite/client's *?raw declaration) so the
// `tsc -b` build never needs resolveJsonModule and no source file is edited.
import recoveryFixtureRaw from "../../../../../docs/contracts/fixtures/s02-voice-recovery-vectors.fixture.json?raw"

// TIER A ONLY. This file replays the #47/#37 contract vectors with a pure,
// synchronous reducer. It proves event/epoch algebra, not a browser, server,
// provider, LiveKit room, physical audio or UI behavior. No test here may be
// reported as runtime acceptance for #29/#50; see the integration plan in
// docs/contracts/s02-50-recovery-test-evidence.md.

type AnyEvent = {
  event: string
  candidate?: string
  producer?: string
  turn_id?: string
  stt_epoch?: number
  session_epoch?: number
  response_epoch?: number
  old_response_epoch?: number
  at_ms?: number
  grace_deadline_ms?: number
  reason?: string
  text_class?: string
  expect?: Record<string, unknown>
}

type Vector = {
  id: string
  status: string
  initial_event_timeline: AnyEvent[]
  expected_observable_result: Record<string, unknown>
  competing_input_candidates_at_boundary?: AnyEvent[]
  requested_inputs_at_boundary?: AnyEvent[]
  expected_outputs?: {
    runtime_assertion_made: boolean
    events: AnyEvent[]
  }
}

const fixture = JSON.parse(recoveryFixtureRaw) as {
  contract_version: string
  status: string
  case_result_policy: { default: string; runtime_pass_claimed: boolean }
  open_items_proposed: Array<{ id: string; status: string }>
  vectors: Vector[]
}

function vector(id: string): Vector {
  const found = fixture.vectors.find((v) => v.id === id)
  if (!found) throw new Error(`missing fixture vector: ${id}`)
  return found
}

type State = {
  sessionId: string
  sessionEpoch: number
  sttEpoch: number
  responseEpoch: number
  activeEpoch: number | null
  committed: string[]
  responses: number
  modelCalls: number
  published: number
  dropped: number
  terminal: boolean
  terminalReason: string | null
  report: boolean
  reconnectPending: boolean
  graceDeadlineMs: number | null
  decisions: string[]
}

function initial(overrides: Partial<State> = {}): State {
  return {
    sessionId: "sess-s01-0001",
    sessionEpoch: 1,
    sttEpoch: 1,
    responseEpoch: 0,
    activeEpoch: null,
    committed: [],
    responses: 0,
    modelCalls: 0,
    published: 0,
    dropped: 0,
    terminal: false,
    terminalReason: null,
    report: false,
    reconnectPending: false,
    graceDeadlineMs: null,
    decisions: [],
    ...overrides,
  }
}

// Owner-approved precedence (DECISIONS T-07 / #37 §3 item 6). Higher priority
// replaces a lower-priority terminal reason even when it arrives later; a
// lower-priority event never overrides a higher one. This is a contract
// replay, not a claim about atomic runtime tie-breaking (still OPEN).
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
  // A terminal transition fences every active response; no later chunk can
  // be published against the old epoch.
  s.activeEpoch = null
}

function replay(events: AnyEvent[], start: State = initial()): State {
  const s: State = {
    ...start,
    committed: [...start.committed],
    decisions: [...start.decisions],
  }
  for (const e of events) {
    switch (e.event) {
      case "SttInterim":
        s.decisions.push("SttInterim:transient")
        break
      case "SttFinalProposed": {
        if (s.terminal || (e.session_epoch !== undefined && e.session_epoch !== s.sessionEpoch)) {
          s.decisions.push(s.terminal ? "TurnRejected:terminal" : "TurnRejected:stale_session_epoch")
          break
        }
        if (e.stt_epoch !== undefined && e.stt_epoch < s.sttEpoch) {
          s.decisions.push("TurnRejected:stale_stt_epoch")
          break
        }
        // A higher stt_epoch models a recognizer restart/provider replacement;
        // the new epoch becomes current and only later low-epoch callbacks are
        // stale (#37 §2 / S02-DUP-03).
        if (e.stt_epoch !== undefined && e.stt_epoch > s.sttEpoch) s.sttEpoch = e.stt_epoch
        if (e.turn_id !== undefined && s.committed.includes(e.turn_id)) {
          s.decisions.push(e.expect?.text_differs_from_first ? "TurnConflictRejected" : "TurnDuplicate")
          break
        }
        if (e.turn_id !== undefined) s.committed.push(e.turn_id)
        s.modelCalls += 1
        s.decisions.push("TurnAccepted")
        break
      }
      case "ResponseControl.start":
        if (s.terminal) {
          s.dropped += 1
          break
        }
        s.responseEpoch = e.response_epoch ?? s.responseEpoch + 1
        s.activeEpoch = s.responseEpoch
        s.responses += 1
        s.decisions.push("ResponseControl.start")
        break
      case "ResponseControl.cancel":
      case "ResponseControl.end":
        s.responseEpoch = e.response_epoch ?? s.responseEpoch + 1
        s.activeEpoch = null
        s.decisions.push(e.event)
        break
      case "StaleAudioDropped":
        if (s.terminal || e.response_epoch !== s.activeEpoch) s.dropped += 1
        else s.published += 1
        break
      case "ReconnectPending":
        s.reconnectPending = true
        s.graceDeadlineMs = e.grace_deadline_ms ?? 5000
        s.decisions.push("ReconnectPending")
        break
      case "ReconnectRecovered":
        if (s.terminal) s.decisions.push("ReconnectIgnored:terminal")
        else if (
          typeof e.at_ms === "number" &&
          s.graceDeadlineMs !== null &&
          e.at_ms >= s.graceDeadlineMs
        ) {
          s.decisions.push("ReconnectAfterGrace:not_selected")
        } else {
          s.decisions.push("ReconnectRecovered")
        }
        break
      case "ConfirmedLost":
        if (s.terminal) break
        if (
          typeof e.at_ms === "number" &&
          s.graceDeadlineMs !== null &&
          e.at_ms <= s.graceDeadlineMs
        ) {
          // Exactly on the grace deadline is an OPEN owner decision; the
          // harness deliberately selects nothing.
          s.decisions.push("BoundaryOPEN:no_selector")
          break
        }
        requestTerminal(s, "confirmed_disconnect")
        break
      case "ManualEnd":
        requestTerminal(s, "manual")
        break
      case "ExpiryReached":
        requestTerminal(s, "expiry")
        break
      case "SessionTerminated":
        requestTerminal(s, (e.reason as "manual" | "confirmed_disconnect" | "expiry") ?? "manual")
        break
      case "ReportReady":
        s.report = true
        break
      case "TurnAccepted":
        // Some vectors start from an already-accepted turn instead of a
        // proposed final. Seed that commit once; never re-count a commit
        // already derived from the preceding SttFinalProposed.
        if (!s.terminal && e.turn_id !== undefined && !s.committed.includes(e.turn_id)) {
          s.committed.push(e.turn_id)
          s.modelCalls += 1
        }
        break
      // TurnDuplicate / TurnRejected / TurnConflictRejected in a timeline are
      // expected *outputs*, not new inputs; the decisions above derive them
      // from the proposed final and must not be counted twice.
      case "TurnDuplicate":
      case "TurnRejected":
      case "TurnConflictRejected":
      case "ResponseCancelRequested":
        break
      case "InterruptConfirmed":
      case "SpeechCandidate":
      case "OutputStopped":
      case "FirstAudibleObserved":
      case "TimerStarted":
        s.decisions.push(e.event)
        break
      default:
        throw new Error(`unmapped fixture event: ${e.event}`)
    }
  }
  return s
}

function boundaryEvent(candidate: AnyEvent): AnyEvent {
  return { ...candidate, event: candidate.candidate ?? candidate.event }
}

// Proposed same-timestamp batch application for S02-REC-04: terminal requests
// are resolved by owner-approved precedence before a competing final is
// offered. This models the fixture's expected output, NOT an atomic runtime
// implementation (OPEN-ATOMIC-TERMINAL-TIEBREAK stays OPEN).
const terminalRank: Record<string, number> = { ManualEnd: 3, ConfirmedLost: 2, ExpiryReached: 1 }
function boundaryBatch(events: AnyEvent[]): AnyEvent[] {
  return [...events].sort((a, b) => (terminalRank[b.event] ?? 0) - (terminalRank[a.event] ?? 0))
}

// Fixture-local synthetic admission harness for F-C2. `capacity` is NOT an
// approved supported-concurrency number; no such threshold exists. The only
// oracle encoded here is the contract's typed, bounded, epoch-fenced rejection.
function createAdmissionGate(capacity: number) {
  const state = { active: 0, rejections: 0, failures: [] as string[], sessions: [] as string[] }
  return {
    state,
    admit(sessionId: string, provider = "ollama-qwen0.5b") {
      if (provider !== "ollama-qwen0.5b") throw new Error("silent provider/model swap is not allowed")
      if (state.active >= capacity) {
        state.rejections += 1
        state.failures.push(`session_rejected_overload:${sessionId}`)
        return { status: "BUSY" as const, retryable: true, sessionCreated: false, response: undefined }
      }
      state.active += 1
      state.sessions.push(sessionId)
      return { status: "accepted" as const, retryable: false, sessionCreated: true }
    },
    complete(sessionId: string) {
      state.active -= 1
      state.sessions = state.sessions.filter((id) => id !== sessionId)
    },
  }
}

describe("S02 recovery fixture provenance (#50 tier A)", () => {
  it("stays a synthetic NOT_RUN vector set and never claims a runtime PASS", () => {
    expect(fixture.contract_version).toBe("s02-voice-recovery-vectors/V1")
    expect(fixture.case_result_policy.default).toBe("NOT_RUN")
    expect(fixture.case_result_policy.runtime_pass_claimed).toBe(false)
    expect(fixture.vectors.every((v) => v.status === "NOT_RUN")).toBe(true)
    expect(fixture.open_items_proposed.map((item) => item.id)).toEqual([
      "OPEN-RECONNECT-EXACT-BOUNDARY",
      "OPEN-DISCONNECT-CONFIRMATION-EVENT",
      "OPEN-ATOMIC-TERMINAL-TIEBREAK",
      "OPEN-PAUSE-INFLIGHT-AUDIO",
    ])
    expect(fixture.open_items_proposed.every((i) => i.status === "PROPOSED__OWNER_DECISION_OPEN")).toBe(true)
  })
})

describe("retry and duplicate final (#50, #29 build plan)", () => {
  it("hesitation interims never commit or start a response", () => {
    const v = vector("S02-HES-01")
    const s = replay(v.initial_event_timeline)
    expect(s.committed).toEqual(["turn-s01-0001"])
    expect(s.responses).toBe(v.expected_observable_result.responses)
    expect(s.decisions.filter((d) => d === "TurnAccepted")).toHaveLength(1)
    expect(s.decisions.indexOf("TurnAccepted")).toBeLessThan(s.decisions.indexOf("ResponseControl.start"))
    expect(s.decisions.filter((d) => d.startsWith("SttInterim")).length).toBe(2)
    expect(s.modelCalls).toBe(1)
  })

  it("transport replay of the same final is TurnDuplicate with no second response or model call", () => {
    const v = vector("S02-DUP-01")
    const s = replay(v.initial_event_timeline)
    expect(s.decisions).toContain("TurnDuplicate")
    expect(s.committed).toHaveLength(1)
    expect(s.responses).toBe(v.expected_observable_result.responses)
    expect(s.responseEpoch).toBe(v.expected_observable_result.active_response_epoch)
    expect(s.modelCalls).toBe(1)
  })

  it("same turn_id with different text is a conflict, not a retry commit", () => {
    const v = vector("S02-DUP-02")
    const s = replay(v.initial_event_timeline)
    expect(s.decisions).toContain("TurnConflictRejected")
    expect(s.committed).toHaveLength(1)
    expect(s.responses).toBe(1)
    expect(s.modelCalls).toBe(1)
  })

  it("a coaching retry uses a new turn_id and advances exactly one epoch", () => {
    const first = vector("S02-DUP-01")
    const s = replay([
      ...first.initial_event_timeline.slice(0, 3),
      { event: "SttFinalProposed", turn_id: "turn-s01-0002", stt_epoch: 1 },
    ])
    expect(s.decisions).toContain("TurnAccepted")
    expect(s.committed).toEqual(["turn-s01-0001", "turn-s01-0002"])
    expect(s.modelCalls).toBe(2)
  })

  it("a late final from a restarted recognizer is rejected with zero model calls", () => {
    const v = vector("S02-DUP-03")
    const s = replay(v.initial_event_timeline)
    expect(s.decisions).toContain("TurnRejected:stale_stt_epoch")
    expect(s.committed).toHaveLength(1)
    expect(s.modelCalls).toBe(Number(v.expected_observable_result.model_calls_from_stale_final) + 1)
    expect(s.responses).toBe(1)
  })

  it("reconnect callbacks after a manual End cannot reactivate a terminal session", () => {
    const ended = replay([{ event: "ManualEnd" }], initial({ responseEpoch: 3, activeEpoch: 3 }))
    const revived = replay(
      [
        { event: "ReconnectPending", at_ms: 0, grace_deadline_ms: 5000 },
        { event: "ReconnectRecovered", at_ms: 100 },
        { event: "SttFinalProposed", turn_id: "turn-s01-0002", stt_epoch: 1 },
      ],
      ended,
    )
    expect(revived.decisions).toContain("ReconnectIgnored:terminal")
    expect(revived.decisions).toContain("TurnRejected:terminal")
    expect(revived.committed).toEqual([])
    expect(revived.responses).toBe(0)
    expect(revived.terminalReason).toBe("manual")
  })
})

describe("overload and bounded retry (#50; F-C2 contract vector, no approved capacity)", () => {
  it("rejects over-capacity sessions as retryable BUSY without silent success", () => {
    const gate = createAdmissionGate(1)
    const first = gate.admit("sess-fixture-1")
    const second = gate.admit("sess-fixture-2")
    expect(first.sessionCreated).toBe(true)
    expect(second).toEqual({ status: "BUSY", retryable: true, sessionCreated: false, response: undefined })
    expect(gate.state.failures).toEqual(["session_rejected_overload:sess-fixture-2"])
    expect(gate.state.sessions).toEqual(["sess-fixture-1"])
  })

  it("a later retry is admitted after capacity frees, with a fresh session and no epoch reuse", () => {
    const gate = createAdmissionGate(1)
    gate.admit("sess-fixture-1")
    expect(gate.admit("sess-fixture-2").status).toBe("BUSY")
    gate.complete("sess-fixture-1")
    expect(gate.admit("sess-fixture-3")).toMatchObject({ status: "accepted", sessionCreated: true })
    expect(gate.state.failures).toHaveLength(1)
    expect(gate.state.active).toBe(1)
  })

  it("never silently swaps provider or turns a timeout/overload into success", () => {
    const gate = createAdmissionGate(1)
    gate.admit("sess-fixture-1")
    expect(() => gate.admit("sess-fixture-2", "other-provider")).toThrow(
      "silent provider/model swap is not allowed",
    )
    const busy = gate.admit("sess-fixture-2")
    expect(busy.status).toBe("BUSY")
    expect(busy.response).toBeUndefined()
    expect(gate.state.failures).toHaveLength(1)
  })
})

describe("stale callbacks, cancel and epoch fencing (#50)", () => {
  it("cancel fences the active epoch and a late chunk is dropped, not published", () => {
    const v = vector("S02-STALE-01")
    const s = replay(v.initial_event_timeline)
    expect(s.decisions).toContain("ResponseControl.cancel")
    expect(s.published).toBe(0)
    expect(s.dropped).toBe(1)
    expect(v.expected_observable_result.stale_chunk_published).toBe(false)
    expect(s.activeEpoch).toBe(v.expected_observable_result.active_response_epoch_after_new_turn)
    expect(s.responses).toBe(2)
    expect(s.committed).toHaveLength(2)
  })

  it("OutputStopped is observer-measured, never inferred from a cancel call", () => {
    const stopped = vector("S02-STALE-01").initial_event_timeline.find((e) => e.event === "OutputStopped")
    expect(stopped?.producer).toBe("observer")
    expect(stopped?.expect?.measured).toBe("physical_audible_stop")
    expect(String(stopped?.expect?.not_inferred_from)).toContain("tts.cancel")
    expect(vector("S02-STALE-01").expected_observable_result.cancel_acknowledgement_is_not_stop_proof).toBe(true)
  })

  it("a stale session_epoch callback cannot mutate a newer session state", () => {
    const s = replay([
      { event: "SttFinalProposed", turn_id: "turn-s01-0099", session_epoch: 0, stt_epoch: 1 },
    ])
    expect(s.decisions).toContain("TurnRejected:stale_session_epoch")
    expect(s.committed).toEqual([])
    expect(s.responses).toBe(0)
  })
})

describe("reconnect and expiry boundary (#50 tier A only)", () => {
  it("recovery at 4999 ms keeps the same session and epochs with no new turn", () => {
    const v = vector("S02-REC-01")
    const s = replay(v.initial_event_timeline, initial({ responseEpoch: 3, activeEpoch: 3 }))
    expect(s.decisions).toContain("ReconnectRecovered")
    expect(s.terminal).toBe(v.expected_observable_result.session_terminated)
    expect(s.activeEpoch).toBe(v.expected_observable_result.active_response_epoch)
    expect(s.responses).toBe(0)
    expect(s.committed).toEqual([])
    expect(s.report).toBe(false)
  })

  it("5001 ms plus confirmed loss is terminal with no report and fences late callbacks", () => {
    const v = vector("S02-REC-02")
    const s = replay(v.initial_event_timeline, initial({ responseEpoch: 3, activeEpoch: 3 }))
    expect(s.terminalReason).toBe(v.expected_observable_result.terminal_reason)
    expect(s.report).toBe(false)
    expect(s.responses).toBe(0)
    expect(s.activeEpoch).toBeNull()
    expect(s.decisions).toContain("TurnRejected:terminal")
    expect(s.published).toBe(0)
    expect(s.dropped).toBeGreaterThanOrEqual(1)
  })

  it("exactly 5000 ms selects no winner: invariants only, no PASS and no dual ACTIVE", () => {
    const v = vector("S02-REC-03")
    const candidates = v.competing_input_candidates_at_boundary ?? []
    expect(candidates.map((c) => c.candidate).sort()).toEqual(["ConfirmedLost", "ReconnectRecovered"])
    expect(candidates.every((c) => c.at_ms === 5000)).toBe(true)
    expect(v.expected_observable_result.winning_candidate).toBe("OPEN__NOT_SELECTED_BY_THIS_FIXTURE")
    expect(v.expected_observable_result.pass_claimed).toBe(false)
    const s = replay(
      [...v.initial_event_timeline, ...candidates.map(boundaryEvent)],
      initial({ responseEpoch: 3, activeEpoch: 3 }),
    )
    expect(s.decisions).toContain("BoundaryOPEN:no_selector")
    expect(s.decisions).not.toContain("ReconnectRecovered")
    expect(s.terminal).toBe(false)
    expect(s.activeEpoch).toBe(3)
    expect(s.responses).toBe(0)
  })

  it("same-timestamp collision selects manual under approved precedence, in every order", () => {
    const v = vector("S02-REC-04")
    const inputs = (v.requested_inputs_at_boundary ?? []).map(boundaryEvent)
    const permutations = [inputs, [...inputs].reverse(), [inputs[3], inputs[0], inputs[2], inputs[1]]]
    for (const order of permutations) {
      const s = replay(
        [
          ...v.initial_event_timeline,
          ...boundaryBatch(order),
          { event: "StaleAudioDropped", response_epoch: 3 },
        ],
        initial({ responseEpoch: 3, activeEpoch: 3 }),
      )
      expect(s.terminalReason).toBe(v.expected_observable_result.selected_terminal_reason)
      expect(s.report).toBe(false)
      expect(s.committed).toEqual([])
      expect(s.decisions).toContain("TurnRejected:terminal")
      expect(s.activeEpoch).toBeNull()
      expect(s.dropped).toBeGreaterThanOrEqual(1)
    }
    expect(v.expected_outputs?.runtime_assertion_made).toBe(false)
    expect(v.expected_observable_result.terminal_fence_monotonic).toBe(true)
  })

  it("expiry-only completes the bounded active turn, fences output and reports visually", () => {
    const v = vector("S02-REC-04")
    const s = replay(
      [
        { event: "ExpiryReached" },
        { event: "ResponseControl.end", old_response_epoch: 3, response_epoch: 4 },
        { event: "ReportReady" },
        { event: "SessionTerminated", reason: "expiry" },
        { event: "StaleAudioDropped", response_epoch: 3 },
      ],
      initial({ responseEpoch: 3, activeEpoch: 3, committed: ["turn-s01-0001"] }),
    )
    expect(s.terminalReason).toBe("expiry")
    expect(s.responseEpoch).toBe(4)
    expect(s.activeEpoch).toBeNull()
    expect(s.committed).toEqual(["turn-s01-0001"])
    expect(s.responses).toBe(0)
    expect(s.report).toBe(true)
    expect(s.dropped).toBe(1)
    expect(String(v.expected_observable_result.expiry_only_comparison)).toContain("visual-only")
  })
})
