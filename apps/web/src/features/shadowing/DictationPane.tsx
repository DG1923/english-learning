import { useEffect, useState, type KeyboardEvent } from "react"
import { Button } from "@/components/ui/button"
import { matchDictation, MAX_DICTATION_LENGTH, type DictationResult } from "./dictationMatcher"
import { formatTimestampMs } from "./playbackSync"
import type { Sentence } from "./types"

type Outcome = "correct" | "revealed"

interface DictationPaneProps {
  sentences: Sentence[]
  canPlay: boolean
  initialIndex: number
  onReplay: (index: number) => void
  onClearPlayback: () => void
}

export function DictationPane({ sentences, canPlay, initialIndex, onReplay, onClearPlayback }: DictationPaneProps) {
  const [index, setIndex] = useState(initialIndex)
  const [input, setInput] = useState("")
  const [result, setResult] = useState<DictationResult | null>(null)
  const [showHint, setShowHint] = useState(false)
  const [outcomes, setOutcomes] = useState<Record<string, Outcome>>({})
  const [showTranscript, setShowTranscript] = useState(false)
  const sentence = sentences[index]
  const outcome = outcomes[sentence.id]
  const completed = Object.keys(outcomes).length
  const missingHint = result?.kind === "checked" ? result.words.find((word) => word.kind === "missing")?.hint : undefined

  function move(direction: -1 | 1) {
    const next = index + direction
    if (next < 0 || next >= sentences.length) return
    onClearPlayback()
    setIndex(next)
    setInput("")
    setResult(null)
    setShowHint(false)
    if (canPlay) onReplay(next)
  }

  function check() {
    if (outcome === "correct") {
      move(1)
      return
    }
    if (!input.trim()) return
    const checked = matchDictation(sentence.en, input)
    setResult(checked)
    setShowHint(false)
    if (checked.kind === "checked" && checked.correct && !outcome) {
      setOutcomes((current) => ({ ...current, [sentence.id]: "correct" }))
    }
  }

  function handleInputKey(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key !== "Enter" || event.shiftKey || event.altKey || event.ctrlKey || event.metaKey || event.nativeEvent.isComposing) return
    event.preventDefault()
    if (!event.repeat) check()
  }

  useEffect(() => {
    function onKey(event: globalThis.KeyboardEvent) {
      if (showTranscript || !canPlay || event.isComposing || event.repeat || event.ctrlKey || event.altKey || event.metaKey) return
      if (event.key.toLowerCase() !== "r") return
      if (event.target instanceof HTMLElement && (event.target.isContentEditable || event.target.closest("input, textarea, select"))) return
      event.preventDefault()
      onReplay(index)
    }
    window.addEventListener("keydown", onKey)
    return () => window.removeEventListener("keydown", onKey)
  }, [canPlay, index, onReplay, showTranscript])

  return (
    <section aria-labelledby="dictation-heading" className="min-w-0 rounded-xl border border-rule bg-sheet p-4 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 id="dictation-heading" className="font-reading text-2xl">Sentence {index + 1} of {sentences.length}</h2>
        <div className="flex gap-2">
          <Button variant="outline" disabled={index === 0} onClick={() => move(-1)} className="min-h-11">Previous</Button>
          <Button variant="outline" disabled={index + 1 === sentences.length} onClick={() => move(1)} className="min-h-11">Next</Button>
        </div>
      </div>
      <progress aria-label="Sentences checked or revealed" value={completed} max={sentences.length} className="mt-3 h-2 w-full accent-[var(--active)]" />
      <div className="mt-4 flex flex-wrap gap-2 border-b border-rule pb-2" aria-label="Dictation views" role="group">
        <Button variant={showTranscript ? "outline" : "default"} aria-pressed={!showTranscript} onClick={() => setShowTranscript(false)} className="min-h-11">Dictation practice</Button>
        <Button variant={showTranscript ? "default" : "outline"} aria-pressed={showTranscript} onClick={() => { onClearPlayback(); setShowTranscript(true) }} className="min-h-11">Full transcript</Button>
      </div>
      {showTranscript ? (
        <div className="mt-4 space-y-3">
          <p role="status" className="text-sm text-ink-secondary">{sentences.length - completed} sentences stay hidden until you get them right or show the answer.</p>
          <ol className="max-h-80 space-y-3 overflow-auto">
            {sentences.filter((item) => outcomes[item.id]).map((item) => (
              <li key={item.id} className="border-b border-rule pb-2">
                <span className="font-mono text-xs text-ink-secondary">{formatTimestampMs(item.startMs)}</span>
                <p>{item.en}</p>
                {item.vi ? <p className="text-sm text-ink-secondary">{item.vi}</p> : null}
              </li>
            ))}
          </ol>
        </div>
      ) : (
        <div className="mt-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-mono text-sm text-ink-secondary">{formatTimestampMs(sentence.startMs)} – {formatTimestampMs(sentence.endMs)}</span>
            <Button variant="outline" disabled={!canPlay} onClick={() => onReplay(index)} aria-keyshortcuts="R" className="min-h-11">Replay <kbd className="ml-1">R</kbd></Button>
          </div>
          <div>
            <label htmlFor="dictation-input" className="text-sm font-medium">Type what you hear</label>
            <textarea id="dictation-input" value={input} onChange={(event) => { setInput(event.target.value); setResult(null); setShowHint(false) }} onKeyDown={handleInputKey} maxLength={MAX_DICTATION_LENGTH} rows={3} spellCheck={false} className="mt-2 w-full rounded-lg border border-rule bg-background px-3 py-3 text-base focus-visible:outline-2 focus-visible:outline-active" />
          </div>
          <div className="flex flex-wrap gap-2">
            <Button onClick={check} disabled={!input.trim() || (outcome === "correct" && index + 1 === sentences.length)} className="min-h-11">{outcome === "correct" ? "Next sentence" : "Check"}</Button>
            <Button variant="outline" disabled={!missingHint || Boolean(outcome)} onClick={() => setShowHint(true)} className="min-h-11">Hint</Button>
            <Button variant="outline" disabled={Boolean(outcome)} onClick={() => setOutcomes((current) => ({ ...current, [sentence.id]: "revealed" }))} className="min-h-11">Show answer</Button>
          </div>
          {result?.kind === "checked" && !result.correct && !outcome ? (
            <div role="status" className="rounded-lg border border-rule p-3">
              <p className="text-sm text-ink-secondary">Listen again and check the missing or changed words.</p>
              {showHint && missingHint ? <p className="mt-2 text-sm">The first missing word starts with {missingHint}</p> : null}
              <ul aria-label="Word feedback" className="mt-2 flex flex-wrap gap-2">
                {result.words.map((word, position) => (
                  <li key={position} className={word.kind === "matched" ? "text-green-800" : "text-red-800"}>
                    {word.kind === "matched" && <><span className="sr-only">Correct: </span>{word.text}</>}
                    {word.kind === "extra" && <><span className="sr-only">Extra: </span><s>{word.text}</s></>}
                    {word.kind === "missing" && <span aria-label="Missing word">{word.mask}</span>}
                    {word.kind === "incorrect" && <><span className="sr-only">{word.nearMatch ? "Almost right: " : "Incorrect: "}</span><u>{word.text}</u> <span className="text-ink-secondary">{word.hint}</span></>}
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
          {result?.kind === "too_long" ? <p role="status" className="text-sm">This response or transcript line is too long to check.</p> : null}
          {result?.kind === "no_reference" ? <p role="status" className="text-sm">This line has no words to check.</p> : null}
          {outcome ? (
            <div role="status" className="rounded-lg bg-active-tint p-3">
              <p className="text-sm font-medium">{outcome === "correct" ? "Correct" : "Answer shown"}</p>
              <p className="mt-1 font-reading text-lg">{sentence.en}</p>
              {sentence.vi ? <p className="mt-1 text-sm text-ink-secondary">{sentence.vi}</p> : null}
            </div>
          ) : null}
        </div>
      )}
    </section>
  )
}
