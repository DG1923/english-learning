import { expect, test } from "@playwright/test"

const livekitClientStub = `
export class Room {
  constructor() {
    this.handlers = new Map()
    this.remoteParticipants = new Map()
    this.textHandlers = new Map()
    this.localParticipant = {
      identity: "user-default",
      setMicrophoneEnabled: async (...args) => { window.__micCalls.push(args) },
      sendText: async (text, options) => { window.__sentTexts.push({ text, options }) },
      publishData: async (...args) => {
        window.__published.push({
          text: new TextDecoder().decode(args[0]),
          options: args[1],
        })
      },
    }
    window.__rooms.push(this)
  }
  on(event, callback) {
    const callbacks = this.handlers.get(event) || []
    callbacks.push(callback)
    this.handlers.set(event, callbacks)
  }
  registerTextStreamHandler(topic, callback) { this.textHandlers.set(topic, callback) }
  emit(event, ...args) {
    for (const callback of this.handlers.get(event) || []) callback(...args)
  }
  async connect(url, token) { window.__connection = { url, token } }
  async disconnect() { window.__disconnects += 1 }
}
`

test("LiveKit auto-join publishes mic + data and suppresses echo turns", async ({ page }) => {
  // SYNTHETIC ONLY (QA pack §2: L2, never real-device E2E): stubbed Room and
  // fake SpeechRecognition. Real mic/audio proof needs Slice 4 device runs.
  let tokenRequest: any
  await page.route("**/api/voice/sessions", (route) => route.fulfill({ json: {
    session_id: "session-livekit-1",
    briefing: { topic: "travel", target_phrases: [] },
  } }))
  await page.route("**/api/livekit/token", async (route) => {
    tokenRequest = route.request().postDataJSON()
    await route.fulfill({ json: {
      token: "join-token",
      url: "wss://test.livekit.cloud",
      room: "session-livekit-1",
      identity: "user-default",
    } })
  })
  await page.route("**/node_modules/.vite/deps/livekit-client.js*", (route) =>
    route.fulfill({ contentType: "application/javascript", body: livekitClientStub }),
  )
  await page.route("**/api/voice/sessions/session-livekit-1/end", (route) =>
    route.fulfill({ json: { session_id: "session-livekit-1", ended: true } }),
  )
  await page.route("**/api/xray/session-livekit-1", (route) =>
    route.fulfill({ json: { session_id: "session-livekit-1" } }),
  )
  await page.addInitScript(() => {
    const w = window as any
    w.__rooms = []
    w.__micCalls = []
    w.__sentTexts = []
    w.__published = []
    w.__recognitions = []
    w.__disconnects = 0
    w.__voiceWebSockets = []
    w.WebSocket = class {
      constructor(url: string) {
        if (String(url).includes("/api/voice/")) w.__voiceWebSockets.push(String(url))
      }
    }
    w.SpeechRecognition = class {
      onresult: any
      onerror: any
      onend: any
      startCalls = 0
      abortCalls = 0
      lang = ""
      interimResults = false
      continuous = false
      maxAlternatives = 1
      constructor() { w.__recognitions.push(this) }
      start() { this.startCalls += 1 }
      stop() {}
      abort() { this.abortCalls += 1 }
    }
    w.__emitFinal = (recognition: any, text: string) => {
      const result = Object.assign([{ transcript: text }], { isFinal: true })
      recognition.onresult?.({ resultIndex: 0, results: [result] })
    }
    HTMLMediaElement.prototype.play = function () { return Promise.resolve() }
  })

  await page.goto("/voice")
  await page.getByRole("button", { name: "Start practice" }).click()
  await expect(page.getByTestId("livekit-status")).toContainText("LiveKit: connected")
  await expect.poll(() => page.evaluate(() => (window as any).__recognitions.length)).toBe(1)

  expect(tokenRequest).toEqual({ user_id: "default", room: "session-livekit-1" })
  expect(await page.evaluate(() => (window as any).__connection)).toEqual({
    url: "wss://test.livekit.cloud", token: "join-token",
  })
  expect(await page.evaluate(() => (window as any).__micCalls)).toEqual([[true]])
  await expect(page.locator("body")).not.toContainText("session-livekit-1")
  await expect(page.getByRole("button", { name: "Start recording" })).toHaveCount(0)

  await page.evaluate(() => {
    const room = (window as any).__rooms[0]
    room.emit("trackSubscribed", { kind: "audio", attach: () => document.createElement("audio") })
  })
  await expect(page.locator("#livekit-agent-audio audio")).toHaveCount(1)

  // R1 without a pending user turn: agent audio alone must not create a data turn.
  await page.evaluate(() => {
    const w = window as any
    w.__rooms[0].emit("activeSpeakersChanged", [{ identity: "lk-agent", isLocal: false }])
    w.__emitFinal(w.__recognitions[0], "coach echo while speaking")
  })
  await expect(page.getByRole("status").filter({ hasText: "Tutor is speaking" })).toBeVisible()
  expect(await page.evaluate(() => (window as any).__sentTexts)).toEqual([])
  expect(await page.evaluate(() => (window as any).__recognitions[0].abortCalls)).toBe(0)
  expect(await page.evaluate(() => (window as any).__recognitions.length)).toBe(1)

  // The +300ms tail is protected too, then hands-free recognition resumes.
  await page.evaluate(() => (window as any).__rooms[0].emit("activeSpeakersChanged", []))
  await page.waitForTimeout(100)
  await page.evaluate(() => {
    const w = window as any
    w.__emitFinal(w.__recognitions[0], "trailing coach echo")
  })
  expect(await page.evaluate(() => (window as any).__sentTexts)).toEqual([])
  await page.waitForTimeout(350)

  await page.evaluate(() => {
    const w = window as any
    w.__emitFinal(w.__recognitions[0], "I would like to visit the British Museum")
  })
  // LiveKit's reliable publishData is transport-only; no committed learner
  // turn until the *agent* sends a separate correlated application ACK.
  await expect.poll(() => page.evaluate(() => {
    const w = window as any
    return w.__published.filter((p: any) => p.options?.topic === "voice.turn.v1").length
  })).toBe(1)
  await expect(page.getByText("I would like to visit the British Museum")).toHaveCount(0)
  // A forged message from another non-agent participant is not authoritative.
  await page.evaluate(() => {
    const w = window as any
    const sent = w.__published.find((p: any) => p.options?.topic === "voice.turn.v1")
    const proposed = JSON.parse(sent.text)
    w.__rooms[0].emit(
      "dataReceived",
      new TextEncoder().encode(JSON.stringify({
        type: "turn_ack", status: "accepted",
        session_id: proposed.session_id, turn_id: proposed.turn_id,
        stt_epoch: proposed.stt_epoch, response_epoch: 999,
      })),
      { identity: "another-learner", isAgent: false }, undefined, "voice.ack.v1",
    )
  })
  await expect(page.getByText("I would like to visit the British Museum")).toHaveCount(0)
  await page.evaluate(() => {
    const w = window as any
    const sent = w.__published.find((p: any) => p.options?.topic === "voice.turn.v1")
    const proposal = JSON.parse(sent.text)
    w.__turnProposal = proposal
    w.__rooms[0].emit(
      "dataReceived",
      new TextEncoder().encode(JSON.stringify({
        type: "turn_ack", status: "accepted",
        session_id: proposal.session_id, turn_id: proposal.turn_id,
        stt_epoch: proposal.stt_epoch, response_epoch: 1,
      })),
      { identity: "lk-agent", isAgent: true }, undefined, "voice.ack.v1",
    )
  })
  await expect(page.getByText("I would like to visit the British Museum")).toBeVisible()
  // Replayed ACK must not insert a second visible learner turn.
  await page.evaluate(() => {
    const w = window as any
    const proposed = w.__turnProposal
    w.__rooms[0].emit(
      "dataReceived",
      new TextEncoder().encode(JSON.stringify({
        type: "turn_ack", status: "duplicate",
        session_id: proposed.session_id, turn_id: proposed.turn_id,
        stt_epoch: proposed.stt_epoch, response_epoch: 1,
      })),
      { identity: "lk-agent", isAgent: true }, undefined, "voice.ack.v1",
    )
  })
  await expect(page.getByText("I would like to visit the British Museum")).toHaveCount(1)
  expect(await page.evaluate(() => (window as any).__recognitions[0].abortCalls)).toBe(1)
  expect(await page.evaluate(() => (window as any).__voiceWebSockets)).toEqual([])

  // One agent reply, then recognition resumes automatically for the next user turn.
  await page.evaluate(() => {
    const w = window as any
    w.__rooms[0].emit("activeSpeakersChanged", [{ identity: "lk-agent", isLocal: false }])
  })
  await expect(page.getByRole("status").filter({ hasText: "Tutor is speaking" })).toBeVisible()
  await page.evaluate(() => (window as any).__rooms[0].emit("activeSpeakersChanged", []))
  // Silence alone must not mark the server turn completed.
  await page.waitForTimeout(350)
  expect(await page.evaluate(() => (window as any).__recognitions.length)).toBe(1)
  await page.evaluate(() => {
    const w = window as any
    const proposal = w.__turnProposal
    w.__rooms[0].emit(
      "dataReceived",
      new TextEncoder().encode(JSON.stringify({
        type: "turn_complete", session_id: proposal.session_id,
        turn_id: proposal.turn_id, stt_epoch: proposal.stt_epoch, response_epoch: 1,
      })),
      { identity: "lk-agent", isAgent: true }, undefined, "voice.ack.v1",
    )
  })
  await expect.poll(() => page.evaluate(() => (window as any).__recognitions.length)).toBe(2)

  // No-headphone protocol: after one answer and one reply, 10s silence creates no ghost turn.
  await page.waitForTimeout(10_000)
  expect(await page.evaluate(() => {
    const w = window as any
    return w.__published.filter((p: any) => p.options?.topic === "voice.turn.v1").length
  })).toBe(1)
  expect(await page.evaluate(() => (window as any).__sentTexts)).toEqual([])
  expect(await page.evaluate(() => (window as any).__voiceWebSockets)).toEqual([])

  await page.getByRole("button", { name: "End session" }).click()
  await expect(page.getByRole("button", { name: "Start practice" })).toBeVisible()
  expect(await page.evaluate(() => (window as any).__disconnects)).toBe(1)
})


test("FC-03 explicit stop control silences local audio and waits for agent ACK", async ({ page }) => {
  // SYNTHETIC ONLY. No measured acoustic/physical barge-in claim.
  await page.route("**/api/voice/sessions", (route) => route.fulfill({ json: {
    session_id: "room-manual-interrupt",
    briefing: { topic: "travel", target_phrases: [] },
  } }))
  await page.route("**/api/livekit/token", (route) => route.fulfill({ json: {
    token: "join-token", url: "wss://test.livekit.cloud", room: "room-manual-interrupt",
    identity: "user-default",
  } }))
  await page.route("**/node_modules/.vite/deps/livekit-client.js*", (route) =>
    route.fulfill({ contentType: "application/javascript", body: livekitClientStub }),
  )
  await page.addInitScript(() => {
    const w = window as any
    w.__rooms = []
    w.__micCalls = []
    w.__published = []
    w.__sentTexts = []
    w.__recognitions = []
    w.__disconnects = 0
    w.SpeechRecognition = class {
      onresult: any
      onend: any
      onerror: any
      lang = ""
      continuous = false
      interimResults = false
      maxAlternatives = 1
      constructor() { w.__recognitions.push(this) }
      start() {}
      stop() {}
      abort() {}
    }
    HTMLMediaElement.prototype.play = function () { return Promise.resolve() }
  })
  await page.goto("/voice")
  await page.getByRole("button", { name: "Start practice" }).click()
  await expect(page.getByTestId("livekit-status")).toContainText("LiveKit: connected")
  await expect.poll(() => page.evaluate(() => (window as any).__recognitions.length)).toBe(1)
  await page.evaluate(() => {
    const room = (window as any).__rooms[0]
    room.emit("trackSubscribed", {
      kind: "audio", attach: () => document.createElement("audio"),
    })
    room.emit("activeSpeakersChanged", [{ identity: "lk-agent", isLocal: false }])
  })
  await expect(page.getByTestId("interrupt-coach-button")).toBeEnabled()
  await page.getByTestId("interrupt-coach-button").click()

  await expect.poll(() => page.evaluate(() =>
    (window as any).__published.filter((p: any) =>
      p.options?.topic === "voice.interrupt.v1").length,
  )).toBe(1)
  expect(await page.locator("#livekit-agent-audio audio").evaluate(
    (audio) => ({ muted: (audio as HTMLAudioElement).muted, paused: (audio as HTMLAudioElement).paused }),
  )).toEqual({ muted: true, paused: true })

  // Another learner cannot forge a valid agent cancellation ACK.
  await page.evaluate(() => {
    const w = window as any
    const request = JSON.parse(w.__published.find((p: any) =>
      p.options?.topic === "voice.interrupt.v1").text)
    w.__interruptRequest = request
    w.__rooms[0].emit("dataReceived",
      new TextEncoder().encode(JSON.stringify({
        type: "interrupt_ack", status: "processed",
        session_id: request.session_id, interrupt_id: request.interrupt_id,
      })),
      { identity: "other-user", isAgent: false }, undefined, "voice.interrupt.ack.v1",
    )
  })
  await expect(page.getByRole("status").filter({ hasText: "awaiting server acknowledgment" })).toBeVisible()
  expect(await page.evaluate(() => (window as any).__recognitions.length)).toBe(1)

  // A real agent-origin ACK confirms SDK processing, NOT physical silence.
  await page.evaluate(() => {
    const w = window as any
    const request = w.__interruptRequest
    w.__rooms[0].emit("dataReceived",
      new TextEncoder().encode(JSON.stringify({
        type: "interrupt_ack", status: "processed",
        session_id: request.session_id, interrupt_id: request.interrupt_id,
      })),
      { identity: "lk-agent", isAgent: true }, undefined, "voice.interrupt.ack.v1",
    )
  })
  await expect.poll(() => page.evaluate(() => (window as any).__recognitions.length)).toBe(2)
  expect(await page.locator("#livekit-agent-audio audio").evaluate(
    (audio) => (audio as HTMLAudioElement).muted,
  )).toBe(true)
  // No new learner turn is invented by clicking Stop.
  expect(await page.evaluate(() => (window as any).__published.filter(
    (p: any) => p.options?.topic === "voice.turn.v1",
  ))).toEqual([])
})
