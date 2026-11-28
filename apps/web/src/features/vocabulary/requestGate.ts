export interface GatedRequest {
  signal: AbortSignal
  isCurrent: () => boolean
}

export interface RequestGate {
  begin: () => GatedRequest
  cancel: () => void
}

/**
 * Keeps exactly one catalog request authoritative. Starting a new request
 * aborts the previous one and makes its late response stale.
 */
export function createRequestGate(): RequestGate {
  let sequence = 0
  let controller: AbortController | null = null

  return {
    begin() {
      controller?.abort()
      controller = new AbortController()
      const id = ++sequence

      return {
        signal: controller.signal,
        isCurrent: () => id === sequence,
      }
    },
    cancel() {
      controller?.abort()
      controller = null
      sequence += 1
    },
  }
}
