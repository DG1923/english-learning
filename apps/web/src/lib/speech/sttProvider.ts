/**
 * FC-02: the single authoritative browser STT source, behind a swappable port.
 *
 * This module emits *proposals* for learner finals, not authenticated server
 * TurnAccepted acknowledgements. It deliberately has no LiveKit dependencies.
 * The caller must validate room/session ownership and echo/barge-in intent.
 */
export const CHROME_WEB_SPEECH = "chrome_web_speech" as const

export type SttSource = typeof CHROME_WEB_SPEECH

export type SttTranscriptEvent = {
  source: SttSource
  epoch: number
  turnId: string
  text: string
}

export type SttErrorEvent = {
  source: SttSource
  epoch: number
  code: string
}

export type SttCallbacks = {
  onInterim?: (event: SttTranscriptEvent) => void
  onFinal: (event: SttTranscriptEvent) => void
  onError?: (event: SttErrorEvent) => void
  onEnd?: (epoch: number) => void
}

export type SttStartResult =
  | { ok: true; epoch: number }
  | { ok: false; epoch: number; error: string }

/** Future providers implement this same boundary; no dual final authorities. */
export interface SttProvider {
  readonly source: SttSource
  readonly epoch: number
  isSupported(): boolean
  start(callbacks: SttCallbacks, lang?: string): SttStartResult
  stop(): void
  abort(): void
}

type SpeechAlternative = { transcript?: string }
type SpeechResult = {
  isFinal?: boolean
  [index: number]: SpeechAlternative
}
type SpeechResultEvent = {
  resultIndex?: number
  results: ArrayLike<SpeechResult>
}

export interface BrowserRecognizer {
  lang: string
  interimResults: boolean
  continuous: boolean
  maxAlternatives: number
  onresult: ((event: SpeechResultEvent) => void) | null
  onerror: ((event: { error?: string }) => void) | null
  onend: (() => void) | null
  start(): void
  stop(): void
  abort(): void
}

type Constructor = new () => BrowserRecognizer

function browserConstructor(): Constructor | null {
  if (typeof window === "undefined") return null
  const win = window as unknown as {
    SpeechRecognition?: Constructor
    webkitSpeechRecognition?: Constructor
  }
  return win.SpeechRecognition ?? win.webkitSpeechRecognition ?? null
}

function browserIsSupported(): boolean {
  if (typeof navigator !== "undefined" && /Firefox/i.test(navigator.userAgent ?? "")) {
    return false
  }
  return browserConstructor() !== null
}

/**
 * A single instance must survive recognizer restarts within one voice session
 * so epochs never reset. Browser callbacks from an aborted recognizer are fenced.
 */
export class ChromeWebSpeechProvider implements SttProvider {
  readonly source = CHROME_WEB_SPEECH
  private generation = 0
  private current: BrowserRecognizer | null = null
  private readonly makeRecognizer?: () => BrowserRecognizer

  constructor(makeRecognizer?: () => BrowserRecognizer) {
    this.makeRecognizer = makeRecognizer
  }

  get epoch(): number {
    return this.generation
  }

  isSupported(): boolean {
    return this.makeRecognizer !== undefined || browserIsSupported()
  }

  start(callbacks: SttCallbacks, lang = "en-US"): SttStartResult {
    // Stop any prior recognizer and invalidate its onresult/onerror/onend.
    this.abort()
    const epoch = ++this.generation
    if (!this.isSupported()) {
      return { ok: false, epoch, error: "unsupported" }
    }

    let recognizer: BrowserRecognizer
    try {
      if (this.makeRecognizer) {
        recognizer = this.makeRecognizer()
      } else {
        const Ctor = browserConstructor()
        if (!Ctor) return { ok: false, epoch, error: "unsupported" }
        recognizer = new Ctor()
      }
    } catch {
      return { ok: false, epoch, error: "create-failed" }
    }

    const valid = () => this.generation === epoch && this.current === recognizer
    const deliveredFinals = new Set<number>()
    recognizer.lang = lang
    recognizer.continuous = true
    recognizer.interimResults = true
    recognizer.maxAlternatives = 1

    recognizer.onresult = (event) => {
      if (!valid()) return
      const results = event.results
      const count = results?.length ?? 0
      const startIndex = Math.max(0, Math.trunc(event.resultIndex ?? 0))
      const interim: string[] = []
      for (let i = startIndex; i < count; i++) {
        // Callbacks can synchronously abort/restart the recognizer.
        if (!valid()) return
        const result = results[i]
        const text = (result?.[0]?.transcript ?? "").trim()
        if (!text) continue
        const base: SttTranscriptEvent = {
          source: CHROME_WEB_SPEECH,
          epoch,
          turnId: `chrome:${epoch}:${i}`,
          text,
        }
        if (result.isFinal) {
          if (!deliveredFinals.has(i)) {
            deliveredFinals.add(i)
            callbacks.onFinal(base)
          }
        } else {
          interim.push(text)
        }
      }
      if (valid() && interim.length > 0) {
        callbacks.onInterim?.({
          source: CHROME_WEB_SPEECH,
          epoch,
          turnId: `chrome:${epoch}:interim`,
          text: interim.join(" "),
        })
      }
    }

    recognizer.onerror = (event) => {
      if (!valid()) return
      callbacks.onError?.({
        source: CHROME_WEB_SPEECH,
        epoch,
        code: event.error || "unknown",
      })
    }

    recognizer.onend = () => {
      if (!valid()) return
      this.current = null
      callbacks.onEnd?.(epoch)
    }

    this.current = recognizer
    try {
      recognizer.start()
    } catch {
      this.current = null
      this.generation += 1
      try {
        recognizer.abort()
      } catch {
        // The underlying browser recognizer has already failed.
      }
      return { ok: false, epoch, error: "start-failed" }
    }
    return { ok: true, epoch }
  }

  stop(): void {
    try {
      this.current?.stop()
    } catch {
      // onend or a later restart remains authoritative.
    }
  }

  abort(): void {
    const current = this.current
    if (!current) return
    // Fence callbacks BEFORE calling abort, which can synchronously fire onend.
    this.current = null
    this.generation += 1
    try {
      current.abort()
    } catch {
      // A browser can throw when recognition is already stopped.
    }
  }
}

export function createChromeSttProvider(): SttProvider {
  return new ChromeWebSpeechProvider()
}
