import { expect, test } from "@playwright/test"

test("model selection is sent with each sequential voice turn", async ({ page }) => {
  await page.route("**/api/voice/sessions", (route) => route.fulfill({ json: {
    session_id: "session-1", briefing: { topic: "travel", target_phrases: [] },
  } }))
  // Force the explicit WS fallback; the LiveKit path intentionally never opens a socket.
  await page.route("**/api/livekit/token", (route) => route.fulfill({
    status: 503, json: { detail: "LiveKit unavailable" },
  }))
  await page.addInitScript(() => {
    const w = window as any
    w.sentTurns = []
    Object.defineProperty(navigator, "mediaDevices", { value: { getUserMedia: async () => ({ getTracks: () => [{ stop() {} }] }) } })
    w.MediaRecorder = class {
      mimeType = "audio/webm"
      ondataavailable: any
      onstop: any
      start() {}
      stop() { this.ondataavailable({ data: new Blob(["a"], { type: this.mimeType }) }); this.onstop() }
    }
    w.WebSocket = class {
      readyState = 0
      onopen: any
      onmessage: any
      onerror: any
      onclose: any
      constructor() { w.voiceSocket = this; setTimeout(() => { this.readyState = 1; this.onopen?.() }, 0) }
      send(value: string) { w.sentTurns.push(JSON.parse(value)) }
      close() {}
    }
    w.reply = (data: object) => w.voiceSocket.onmessage({ data: JSON.stringify(data) })
  })
  await page.goto("/voice")
  await page.getByRole("button", { name: "Start practice" }).click()
  const model = page.getByLabel("Coach model")
  await page.getByRole("button", { name: "Start recording" }).click()
  await page.getByRole("button", { name: "Send recording" }).click()
  await expect(model).toBeDisabled()
  await expect.poll(() => page.evaluate(() => (window as any).sentTurns)).toEqual([{ audio: "YQ==", model: "qwen2.5:0.5b" }])
  await page.evaluate(() => (window as any).reply({ transcript: "First turn", reply: "Hello" }))
  await expect(model).toBeEnabled()
  await model.selectOption("hf.co/LiquidAI/LFM2.5-350M-GGUF:Q4_K_M")
  await page.getByRole("button", { name: "Start recording" }).click()
  await page.getByRole("button", { name: "Send recording" }).click()
  await expect.poll(() => page.evaluate(() => (window as any).sentTurns)).toEqual([
    { audio: "YQ==", model: "qwen2.5:0.5b" },
    { audio: "YQ==", model: "hf.co/LiquidAI/LFM2.5-350M-GGUF:Q4_K_M" },
  ])
  await page.evaluate(() => (window as any).reply({ error: "Model unavailable" }))
  await expect(page.getByRole("alert")).toContainText("Model unavailable")
  await expect(model).toBeEnabled()
  await expect(page.getByText("First turn")).toBeVisible()
  await expect(page.getByText("Hello")).toBeVisible()
})
