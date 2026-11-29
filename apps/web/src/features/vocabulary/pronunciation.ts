export interface AudioLike {
  src: string
  paused: boolean
  currentTime: number
  onended: ((event: Event) => void) | null
  onerror: ((event: Event) => void) | null
  play: () => Promise<void>
  pause: () => void
  load: () => void
  removeAttribute: (name: string) => void
}

export interface PronunciationHandlers {
  onPlaying: () => void
  onError: () => void
  onEnded: () => void
}

export interface PronunciationPlayer {
  play: (url: string, handlers: PronunciationHandlers) => void
  stop: () => void
}

/**
 * One authoritative pronunciation clip at a time. Stopping or replacing the
 * clip invalidates every callback from the previous clip, so a late play
 * promise or error cannot update the card that is now on screen.
 */
export function createPronunciationPlayer(
  createAudio: () => AudioLike,
): PronunciationPlayer {
  let generation = 0
  let current: AudioLike | null = null

  function stop() {
    generation += 1
    const audio = current
    current = null
    if (!audio) {
      return
    }
    audio.onended = null
    audio.onerror = null
    audio.pause()
    audio.removeAttribute("src")
    audio.load()
  }

  return {
    stop,
    play(url, handlers) {
      stop()
      const myGeneration = generation
      const audio = createAudio()
      current = audio
      audio.src = url
      audio.onended = () => {
        if (myGeneration !== generation) {
          return
        }
        handlers.onEnded()
      }
      audio.onerror = () => {
        if (myGeneration !== generation) {
          return
        }
        handlers.onError()
      }

      void audio.play().then(
        () => {
          if (myGeneration !== generation) {
            return
          }
          handlers.onPlaying()
        },
        () => {
          if (myGeneration !== generation) {
            return
          }
          handlers.onError()
        },
      )
    },
  }
}
