// Turn transport seam for the voice practice feature.
//
// One interface; the page never touches WebSocket directly. A second
// adapter (e.g. LiveKit data channel) justifies the seam — until then this
// single adapter keeps every wire detail in one module.

export type TurnMessage = {
  reply: string
  followUp: string | null
}

export interface Transport {
  onMessage: ((msg: TurnMessage) => void) | null
  connect(sessionId: string): void
  send(text: string): void
  disconnect(): void
}

function parseMessage(raw: string): TurnMessage | null {
  try {
    const data = JSON.parse(raw) as {
      reply?: string
      reply_text?: string
      text?: string
      follow_up?: string | null
      followUp?: string | null
    }
    return {
      reply: data?.reply ?? data?.reply_text ?? data?.text ?? "",
      followUp: data?.follow_up ?? data?.followUp ?? null,
    }
  } catch {
    return null
  }
}

export class WebSocketTransport implements Transport {
  onMessage: ((msg: TurnMessage) => void) | null = null
  private ws: WebSocket | null = null

  connect(sessionId: string): void {
    if (typeof WebSocket === "undefined" || !sessionId) return
    try {
      const ws = new WebSocket(`/api/voice/sessions/${encodeURIComponent(sessionId)}`)
      ws.onmessage = (event: MessageEvent) => {
        const msg = parseMessage(event.data)
        if (msg) this.onMessage?.(msg)
      }
      this.ws = ws
    } catch {
      this.ws = null
    }
  }

  send(text: string): void {
    const ws = this.ws
    if (ws && ws.readyState === 1) {
      try {
        ws.send(JSON.stringify({ text }))
      } catch {
        // ignore send errors; the turn stays local
      }
    }
  }

  disconnect(): void {
    if (this.ws) {
      try {
        this.ws.close()
      } catch {
        // ignore close errors
      }
      this.ws = null
    }
  }
}
