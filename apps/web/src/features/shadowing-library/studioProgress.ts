import type { SelectionOrder } from "./types"

export type { SelectionOrder } from "./types"

export interface StudioPersistenceDeps {
  save: (videoId: string, signal?: AbortSignal) => Promise<boolean>
  record: (
    videoId: string,
    sentenceId: string,
    order: SelectionOrder,
    signal?: AbortSignal,
  ) => Promise<boolean>
  /** Injectable in tests; production uses an opaque per-instance id. */
  sessionId?: () => string
}

export interface StudioPersistence {
  /** Start (or reuse) the single save for a video. */
  ensureSetup(videoId: string): Promise<void>
  /** Persist a click after setup, carrying the click's own intent order. */
  recordProgress(videoId: string, sentenceId: string): Promise<void>
}

function opaqueSessionId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID().replace(/-/g, "")
  }
  // Never a wall clock: two random opaque parts stay a session token only.
  const random = () => Math.random().toString(36).slice(2)
  return `${random()}${random()}`.slice(0, 32)
}

/**
 * Serializes the video save before any line progress and stamps each click with
 * a per-session relative sequence. The sequence is captured at click time, so
 * a delayed earlier request still carries the intent order the user produced.
 * A failed setup is bounded: it is never retried in a loop and no progress is
 * fabricated for a video that was not saved.
 */
export function createStudioPersistence(
  deps: StudioPersistenceDeps,
): StudioPersistence {
  const newSessionId = deps.sessionId ?? opaqueSessionId
  let sessionId: string | null = null
  let sequence = 0
  let setupVideoId: string | null = null
  let setup: Promise<void> | null = null
  let failed = false

  function ensureSetup(videoId: string): Promise<void> {
    if (failed) return Promise.reject(new Error("library setup already failed"))
    if (setupVideoId === videoId && setup !== null) return setup
    setupVideoId = videoId
    setup = deps.save(videoId).then(
      () => undefined,
      (error: unknown) => {
        failed = true
        throw error
      },
    )
    return setup
  }

  function nextOrder(): SelectionOrder {
    if (sessionId === null) sessionId = newSessionId()
    sequence += 1
    return { session_id: sessionId, sequence }
  }

  return {
    ensureSetup,
    async recordProgress(videoId, sentenceId) {
      if (failed) return
      const order = nextOrder() // click-time intent, before any await
      try {
        await ensureSetup(videoId)
        await deps.record(videoId, sentenceId, order)
      } catch {
        // Playback remains primary; a failed write is neither retried nor faked.
      }
    },
  }
}
