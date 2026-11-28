import { describe, expect, it, vi } from "vitest"
import { createPronunciationPlayer, type AudioLike } from "./pronunciation"

class FakeAudio implements AudioLike {
  src = ""
  paused = true
  currentTime = 0
  onended: ((event: Event) => void) | null = null
  onerror: ((event: Event) => void) | null = null
  play = vi.fn(async () => {
    this.paused = false
  })
  pause = vi.fn(() => {
    this.paused = true
  })
  load = vi.fn()
  removeAttribute = vi.fn((name: string) => {
    if (name === "src") {
      this.src = ""
    }
  })
}

describe("pronunciation player", () => {
  it("plays the requested audio URL and reports playing", async () => {
    const audio = new FakeAudio()
    const player = createPronunciationPlayer(() => audio)
    const onPlaying = vi.fn()

    player.play("/api/v1/vocabulary/catalog/s04-b1-agenda/audio", {
      onPlaying,
      onError: vi.fn(),
      onEnded: vi.fn(),
    })
    await Promise.resolve()

    expect(audio.src).toBe("/api/v1/vocabulary/catalog/s04-b1-agenda/audio")
    expect(audio.play).toHaveBeenCalledTimes(1)
    expect(onPlaying).toHaveBeenCalledTimes(1)
  })

  it("stops the previous clip when a new one starts", async () => {
    const audios: FakeAudio[] = []
    const player = createPronunciationPlayer(() => {
      const audio = new FakeAudio()
      audios.push(audio)
      return audio
    })

    player.play("/audio/one", {
      onPlaying: vi.fn(),
      onError: vi.fn(),
      onEnded: vi.fn(),
    })
    player.play("/audio/two", {
      onPlaying: vi.fn(),
      onError: vi.fn(),
      onEnded: vi.fn(),
    })

    expect(audios[0].pause).toHaveBeenCalled()
    expect(audios[0].src).toBe("")
    expect(audios[1].src).toBe("/audio/two")
  })

  it("ignores a late play resolution from a stopped clip", async () => {
    let resolvePlay: (() => void) | undefined
    const audio = new FakeAudio()
    audio.play = vi.fn(
      () =>
        new Promise<void>((resolve) => {
          resolvePlay = resolve
        }),
    )
    const player = createPronunciationPlayer(() => audio)
    const onPlaying = vi.fn()

    player.play("/audio/one", {
      onPlaying,
      onError: vi.fn(),
      onEnded: vi.fn(),
    })
    player.stop()
    resolvePlay?.()
    await Promise.resolve()

    expect(onPlaying).not.toHaveBeenCalled()
    expect(audio.paused).toBe(true)
  })

  it("ignores an error event from a clip that was already stopped", () => {
    const audio = new FakeAudio()
    const player = createPronunciationPlayer(() => audio)
    const onError = vi.fn()

    player.play("/audio/one", {
      onPlaying: vi.fn(),
      onError,
      onEnded: vi.fn(),
    })
    player.stop()
    audio.onerror?.(new Event("error"))

    expect(onError).not.toHaveBeenCalled()
  })

  it("reports an error when the current clip fails to play", async () => {
    const audio = new FakeAudio()
    audio.play = vi.fn(async () => {
      throw new DOMException("blocked", "NotAllowedError")
    })
    const player = createPronunciationPlayer(() => audio)
    const onError = vi.fn()

    player.play("/audio/one", {
      onPlaying: vi.fn(),
      onError,
      onEnded: vi.fn(),
    })
    await Promise.resolve()
    await Promise.resolve()

    expect(onError).toHaveBeenCalledTimes(1)
  })
})
