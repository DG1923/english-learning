import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react"
import { LOGIN_HREF } from "../identity/api"
import { rememberReturnTarget } from "../identity/returnTarget"
import type { IdentitySession } from "../identity/types"
import { fetchCatalogPage, CatalogApiError } from "./api"
import {
  getOptionalCollocations,
  getOptionalMorphology,
  hasConfirmedUsPronunciation,
} from "./catalogPresentation"
import {
  DEFAULT_FILTERS,
  hasActiveFilters,
  type CatalogFilters,
  type CefrFilter,
  type ExamFilter,
} from "./filters"
import { createPronunciationPlayer, type PronunciationPlayer } from "./pronunciation"
import { createRequestGate, type RequestGate } from "./requestGate"
import {
  resolveReviewGateway,
  type ReviewGateway,
  type ReviewRating,
  type ReviewResult,
} from "./review"
import { createReviewSession } from "./reviewSession"
import type { CatalogCard } from "./types"
import "./vocabulary.css"

const PAGE_SIZE = 10

const EXAM_OPTIONS: Array<{ value: ExamFilter; label: string }> = [
  { value: "ALL", label: "All exams" },
  { value: "TOEIC", label: "TOEIC" },
  { value: "IELTS", label: "IELTS" },
]

const CEFR_OPTIONS: Array<{ value: CefrFilter; label: string }> = [
  { value: "ALL", label: "All levels" },
  { value: "B1", label: "B1" },
  { value: "B2", label: "B2" },
]

type LoadStatus = "loading" | "ready" | "error"
type AudioState = "idle" | "loading" | "playing" | "error"

interface LoadOptions {
  focus?: "first" | "last"
}

interface VocabularyPageProps {
  identityEnabled: boolean
  session: IdentitySession | null
  onLocalSignIn?: () => void
}

export function VocabularyPage({ identityEnabled, session, onLocalSignIn }: VocabularyPageProps) {
  const [studying, setStudying] = useState(() => window.location.pathname === "/vocabulary/study")
  const [revealed, setRevealed] = useState(false)
  const [filters, setFilters] = useState<CatalogFilters>(DEFAULT_FILTERS)
  const [items, setItems] = useState<CatalogCard[]>([])
  const [total, setTotal] = useState(0)
  const [offset, setOffset] = useState(0)
  const [hasMore, setHasMore] = useState(false)
  const [nextOffset, setNextOffset] = useState<number | null>(null)
  const [status, setStatus] = useState<LoadStatus>("loading")
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [index, setIndex] = useState(0)
  const [audioState, setAudioState] = useState<AudioState>("idle")
  const [reviewNotice, setReviewNotice] = useState<string | null>(null)
  const [reviewing, setReviewing] = useState(false)
  const [progressLoading, setProgressLoading] = useState(false)
  const [reviewState] = useState(() => createReviewSession())
  const [reviewSnapshot, setReviewSnapshot] = useState(() => reviewState.snapshot())

  const gateRef = useRef<RequestGate | null>(null)
  gateRef.current ??= createRequestGate()
  const studyHeadingRef = useRef<HTMLHeadingElement>(null)
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const playerRef = useRef<PronunciationPlayer | null>(null)
  playerRef.current ??= createPronunciationPlayer(
    () => audioRef.current as HTMLAudioElement,
  )
  const reviewControllers = useRef<Map<string, AbortController>>(new Map())
  const cardRef = useRef<CatalogCard | null>(null)
  const reviewGateway = useMemo<ReviewGateway>(() => resolveReviewGateway(), [])

  const card = items[index] ?? null
  // Labels and optional sections are derived only from fields the real catalog
  // returns; absent fields are never rendered as if they existed.
  const usPronunciation = card
    ? hasConfirmedUsPronunciation(card.audio.source)
    : false
  const collocations = card ? getOptionalCollocations(card) : []
  const morphology = card ? getOptionalMorphology(card) : null

  const ownerId = session?.authenticated ? session.owner_id : null
  // The explicit dev fixture may be practised without an account; the real API
  // never submits on behalf of a signed-out browser.
  const canReview = reviewGateway.mode === "fixture" || ownerId !== null
  const currentProgress = card ? reviewSnapshot.progress[card.word_id] ?? null : null
  const currentPending = card ? reviewSnapshot.pending[card.word_id] ?? null : null
  const noticeText =
    reviewNotice ??
    (progressLoading
      ? "Loading your saved progress…"
      : canReview
        ? "Rate this card to save your progress."
        : identityEnabled
          ? "Sign in to rate and save your progress."
          : "Review isn't connected. Sign-in is unavailable — nothing is saved.")

  const syncReviewSnapshot = useCallback(() => {
    setReviewSnapshot(reviewState.snapshot())
  }, [reviewState])

  const abortReviewRequests = useCallback(() => {
    for (const controller of reviewControllers.current.values()) {
      controller.abort()
    }
    reviewControllers.current.clear()
  }, [])

  const stopAudio = useCallback(() => {
    playerRef.current?.stop()
  }, [])

  const loadPage = useCallback(
    async (nextPageOffset: number, options: LoadOptions = {}) => {
      const request = gateRef.current?.begin()
      if (!request) {
        return
      }

      stopAudio()
      setStatus("loading")
      setErrorMessage(null)
      setItems([])
      setIndex(0)
      setRevealed(false)

      try {
        const page = await fetchCatalogPage({
          filters,
          offset: nextPageOffset,
          limit: PAGE_SIZE,
          signal: request.signal,
        })
        if (!request.isCurrent()) {
          return
        }

        setItems(page.items)
        setTotal(page.total)
        setOffset(page.offset)
        setHasMore(page.has_more)
        setNextOffset(page.next_offset)
        setIndex(
          options.focus === "last" ? Math.max(0, page.items.length - 1) : 0,
        )
        setStatus("ready")
      } catch (error: unknown) {
        if (!request.isCurrent()) {
          return
        }
        if (error instanceof DOMException && error.name === "AbortError") {
          return
        }
        setStatus("error")
        setErrorMessage(
          error instanceof CatalogApiError || error instanceof Error
            ? error.message
            : "Could not load vocabulary cards.",
        )
      }
    },
    [filters, stopAudio],
  )

  useEffect(() => {
    void loadPage(0)
    return () => gateRef.current?.cancel()
  }, [loadPage])

  // Pronunciation is card-scoped: changing cards stops and clears the old clip.
  useEffect(() => {
    stopAudio()
    setAudioState("idle")
  }, [card?.word_id, stopAudio])

  // A verified-account change (including sign-out) discards every in-memory
  // review value and pending command, and invalidates in-flight responses.
  useEffect(() => {
    reviewState.setOwner(ownerId)
    abortReviewRequests()
    setReviewNotice(null)
    setReviewing(false)
    setProgressLoading(false)
    syncReviewSnapshot()
  }, [abortReviewRequests, ownerId, reviewState, syncReviewSnapshot])

  const pageWordIds = useMemo(() => items.map((item) => item.word_id), [items])
  const pageWordKey = pageWordIds.join("|")

  useEffect(() => {
    if (!ownerId || reviewGateway.mode === "fixture") {
      return
    }
    const generation = reviewState.generation
    const controller = new AbortController()
    setProgressLoading(true)

    void reviewGateway
      .loadProgress(pageWordIds, { signal: controller.signal })
      .then((records) => {
        if (generation !== reviewState.generation) return
        reviewState.recordProgressList(records)
        syncReviewSnapshot()
      })
      .catch(() => {
        // A transient progress-read failure must not invent or clear saved state.
      })
      .finally(() => {
        if (generation === reviewState.generation) setProgressLoading(false)
      })

    return () => controller.abort()
  }, [ownerId, pageWordKey, pageWordIds, reviewGateway, reviewState, syncReviewSnapshot])

  const advance = useCallback(() => {
    if (index < items.length - 1) {
      setRevealed(false)
      setIndex((current) => current + 1)
      return
    }
    if (hasMore && nextOffset !== null) {
      void loadPage(nextOffset)
    }
  }, [hasMore, index, items.length, loadPage, nextOffset])

  const handleReview = useCallback(
    async (rating: ReviewRating) => {
      if (!card || reviewing || !revealed) {
        return
      }
      if (!canReview) {
        setReviewNotice(
          identityEnabled
            ? "Not saved — sign in to rate and save your progress."
            : "Not saved — review isn't connected.",
        )
        return
      }

      const wordId = card.word_id
      cardRef.current = card
      const submission = reviewState.begin(wordId, rating)
      const generation = reviewState.generation
      const controller = new AbortController()
      reviewControllers.current.set(wordId, controller)

      setReviewing(true)
      setReviewNotice(null)

      let result: ReviewResult
      try {
        result = await reviewGateway.submit(submission, {
          signal: controller.signal,
        })
      } catch {
        result = { saved: false, reason: "error" }
      }

      if (reviewControllers.current.get(wordId) === controller) {
        reviewControllers.current.delete(wordId)
      }
      // Sign-out/account switch invalidates this response entirely.
      if (generation !== reviewState.generation) {
        return
      }
      setReviewing(false)

      if (result.saved) {
        if (!result.fixture) {
          // Accept the server's word ID and due date verbatim; never the client's.
          reviewState.recordProgress({
            wordId: result.wordId,
            rating: result.rating,
            reviewedAt: result.reviewedAt,
            dueAt: result.dueAt,
          })
        }
        reviewState.settle(wordId)
        syncReviewSnapshot()
        setReviewNotice(reviewMessage(result))
        if (cardRef.current?.word_id === wordId) advance()
        return
      }

      reviewState.fail(wordId, result.reason === "error")
      syncReviewSnapshot()
      setReviewNotice(reviewMessage(result))
      // A failed review never advances the card and never claims a save.
    },
    [
      advance,
      canReview,
      card,
      identityEnabled,
      reviewGateway,
      reviewState,
      revealed,
      reviewing,
      syncReviewSnapshot,
    ],
  )

  function updateFilter<K extends keyof CatalogFilters>(
    key: K,
    value: CatalogFilters[K],
  ) {
    setReviewNotice(null)
    setFilters((current) =>
      current[key] === value ? current : { ...current, [key]: value },
    )
  }

  function clearFilters() {
    setReviewNotice(null)
    if (hasActiveFilters(filters)) {
      setFilters(DEFAULT_FILTERS)
    } else {
      void loadPage(0)
    }
  }

  const playPronunciation = useCallback(() => {
    if (!card) {
      return
    }
    setAudioState("loading")
    playerRef.current?.play(card.audio.url, {
      onPlaying: () => setAudioState("playing"),
      onError: () => setAudioState("error"),
      onEnded: () => setAudioState("idle"),
    })
  }, [card])

  const goPrevCard = useCallback(() => {
    if (reviewing) return
    if (index > 0) {
      setRevealed(false)
      setIndex((current) => current - 1)
      return
    }
    if (offset > 0) {
      void loadPage(Math.max(0, offset - PAGE_SIZE), { focus: "last" })
    }
  }, [index, loadPage, offset, reviewing])

  function startStudy(selectedIndex = 0) {
    setIndex(selectedIndex)
    setRevealed(false)
    setReviewNotice(null)
    window.history.replaceState(window.history.state, "", "/vocabulary/study")
    setStudying(true)
    window.scrollTo({ top: 0, behavior: "instant" })
  }

  useEffect(() => {
    if (studying) studyHeadingRef.current?.focus({ preventScroll: true })
  }, [studying])

  function backToHub() {
    window.history.replaceState(window.history.state, "", "/vocabulary")
    setStudying(false)
    setRevealed(false)
    stopAudio()
    setAudioState("idle")
  }

  const isFirstCard = index === 0 && offset === 0
  const isLastCard = index === items.length - 1 && !hasMore

  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (
        event.defaultPrevented || event.repeat || event.isComposing ||
        event.metaKey || event.ctrlKey || event.altKey ||
        isTypingTarget(event.target) || !studying || status !== "ready" || !card
      ) {
        return
      }

      const key = event.key.toLowerCase()
      if (key === " " && event.target instanceof Element && event.target.closest("button, a, summary")) {
        return
      }
      switch (key) {
        case " ":
          setRevealed((current) => !current)
          break
        case "r":
          playPronunciation()
          break
        case "arrowleft":
          goPrevCard()
          break
        case "arrowright":
          if (!reviewing) advance()
          break
        case "1":
        case "2":
          if (!revealed || !canReview) return
          void handleReview(key === "1" ? "again" : "got_it")
          break
        default:
          return
      }
      event.preventDefault()
    }

    window.addEventListener("keydown", onKeyDown)
    return () => window.removeEventListener("keydown", onKeyDown)
  }, [advance, canReview, card, goPrevCard, handleReview, playPronunciation, revealed, reviewing, status, studying])

  return (
    <div
      data-testid="vocab-page"
      className="vocab-page min-h-screen w-full"
    >
      <main className="mx-auto w-full max-w-[1200px] px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
        {studying ? (
          <button
            type="button"
            onClick={backToHub}
            disabled={reviewing}
            className="mb-4 inline-flex min-h-11 items-center text-sm font-medium text-[var(--vocab-accent)]"
          >
            ← Vocabulary Hub
          </button>
        ) : (
          <header className="flex flex-col gap-5 border-b border-[var(--vocab-rule)] pb-6 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <h1 className="text-4xl font-normal tracking-tight">Vocabulary</h1>
              <p className="mt-2 text-sm text-[var(--vocab-muted)]">
                Browse curated English vocabulary by exam and level, then study with flashcards.
              </p>
            </div>
            <button
              type="button"
              data-testid="vocab-start-study"
              onClick={() => startStudy()}
              disabled={status !== "ready" || items.length === 0}
              className="min-h-11 shrink-0 rounded-lg bg-[var(--vocab-accent)] px-5 text-sm font-medium text-white disabled:opacity-50"
            >
              Study vocabulary
            </button>
          </header>
        )}

        {!studying ? <section
          aria-labelledby="vocab-filters-heading"
          className="mt-6 rounded-xl border border-[var(--vocab-rule)] bg-[var(--vocab-sheet)] p-4 sm:p-5"
        >
          <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
            <div className="flex flex-col gap-3 sm:flex-row sm:gap-6">
              <FilterGroup
                id="vocab-filters-heading"
                legend="Target exam"
                name="exam"
                options={EXAM_OPTIONS}
                value={filters.exam}
                onChange={(value) => updateFilter("exam", value as ExamFilter)}
              />
              <FilterGroup
                legend="CEFR level"
                name="cefr"
                options={CEFR_OPTIONS}
                value={filters.cefr}
                onChange={(value) => updateFilter("cefr", value as CefrFilter)}
              />
            </div>
            <div className="flex items-center gap-3">
              <span className="text-sm text-[var(--vocab-muted)]">
                {status === "ready" ? `${total} cards` : "Loading cards"}
              </span>
              <button
                type="button"
                onClick={clearFilters}
                disabled={!hasActiveFilters(filters)}
                className="inline-flex min-h-11 items-center justify-center rounded-lg border border-[var(--vocab-rule)] bg-[var(--vocab-sheet)] px-4 text-sm font-medium text-[var(--vocab-ink)] transition-colors hover:bg-[var(--vocab-surface)] disabled:cursor-not-allowed disabled:opacity-50"
              >
                Clear filters
              </button>
            </div>
          </div>
        </section> : null}

        <div className={studying ? "mx-auto mt-6 w-full max-w-[680px]" : "mt-6"}>
          <section
            aria-label={studying ? "Vocabulary flashcards" : "Curated vocabulary"}
            className="min-w-0"
          >
            {status === "loading" ? <LoadingCard /> : null}

            {status === "error" ? (
              <ErrorState
                message={errorMessage ?? "Could not load vocabulary cards."}
                onRetry={() => void loadPage(offset)}
              />
            ) : null}

            {status === "ready" && items.length === 0 ? (
              <EmptyState
                onClear={clearFilters}
                onRetry={() => void loadPage(0)}
              />
            ) : null}

            {!studying && status === "ready" && items.length > 0 ? (
              <section aria-labelledby="vocab-collection-heading">
                <h2 id="vocab-collection-heading" className="mb-3 text-2xl font-medium">Curated vocabulary</h2>
                <div className="overflow-x-auto rounded-xl border border-[var(--vocab-rule)] bg-white">
                  <table className="w-full text-left text-sm">
                    <thead className="bg-[var(--vocab-surface)] text-[var(--vocab-muted)]">
                      <tr>
                        <th scope="col" className="px-4 py-3">Word</th>
                        <th scope="col" className="px-4 py-3">Definition</th>
                        <th scope="col" className="px-4 py-3">Level</th>
                      </tr>
                    </thead>
                    <tbody>
                      {items.map((item, position) => (
                        <tr key={item.word_id} className="border-t border-[var(--vocab-rule)]">
                          <th scope="row" className="px-4 font-normal">
                            <button type="button" onClick={() => startStudy(position)} className="vocab-display min-h-11 text-lg font-medium text-[var(--vocab-accent)]">
                              {item.word}
                            </button>
                          </th>
                          <td className="px-4 py-2">{item.meaning}</td>
                          <td className="px-4 py-2">{item.cefr_level}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <div className="mt-4 flex items-center justify-between gap-2 text-sm">
                  <button type="button" disabled={offset === 0} onClick={() => void loadPage(Math.max(0, offset - PAGE_SIZE))} className="min-h-11 px-2 disabled:opacity-50">Previous page</button>
                  <button type="button" disabled={!hasMore || nextOffset === null} onClick={() => nextOffset !== null && void loadPage(nextOffset)} className="min-h-11 px-2 disabled:opacity-50">Next page</button>
                </div>
              </section>
            ) : null}

            {studying && status === "ready" && card ? (
              <article
                data-testid="vocab-card"
                className="vocab-card-shadow overflow-hidden rounded-xl border border-[var(--vocab-rule)] bg-[var(--vocab-sheet)]"
              >
                <div className="flex flex-wrap items-start justify-between gap-3 px-4 pt-4 text-sm text-[var(--vocab-muted)] sm:px-8">
                  <span>Card {offset + index + 1} of {total}</span>
                  <details key={card.word_id} className="text-right">
                    <summary className="min-h-11 cursor-pointer">ⓘ Information</summary>
                    <p>{card.provenance.source_name} · {card.provenance.license}</p>
                    <p data-testid="vocab-exam-tags">{card.exam_tags.join(" · ")}</p>
                    <p data-testid="vocab-cefr">{card.cefr_level}</p>
                  </details>
                </div>

                <div className="p-4 sm:p-8">
                  <div className="flex flex-col items-center gap-5 py-4 text-center">
                    <h1 ref={studyHeadingRef} tabIndex={-1} id="vocab-card-heading" data-testid="vocab-word" className="vocab-display text-5xl font-normal tracking-tight">
                      {card.word}
                    </h1>
                    <button
                      type="button"
                      data-testid="vocab-listen"
                      onClick={playPronunciation}
                      aria-describedby="vocab-audio-status"
                      aria-keyshortcuts="R"
                      className="inline-flex min-h-11 items-center gap-2 rounded-lg bg-[var(--vocab-surface)] px-3.5 text-sm font-medium text-[var(--vocab-ink)] transition-colors hover:bg-[var(--vocab-surface-high)]"
                    >
                      <span aria-hidden="true" className="text-lg leading-none text-[var(--vocab-accent)]">
                        {audioState === "playing" ? "◼" : "▶"}
                      </span>
                      {audioState === "playing"
                        ? "Playing"
                        : audioState === "error"
                          ? "Retry pronunciation"
                          : usPronunciation
                            ? "Listen (US)"
                            : "Listen"}
                    </button>
                  </div>

                  <p
                    id="vocab-audio-status"
                    role="status"
                    aria-live="polite"
                    className="sr-only"
                  >
                    {audioState === "loading"
                      ? "Loading pronunciation audio."
                      : audioState === "playing"
                        ? `Playing pronunciation for ${card.word}.`
                        : audioState === "error"
                          ? `Pronunciation for ${card.word} did not play.`
                          : ""}
                  </p>

                  {audioState === "error" ? (
                    <p
                      data-testid="vocab-audio-error"
                      role="alert"
                      className="mt-3 rounded-lg border border-[var(--vocab-danger)]/30 bg-[var(--vocab-danger)]/10 px-3 py-2 text-sm text-[var(--vocab-danger-text)]"
                    >
                      Pronunciation audio didn&apos;t play. Check your sound or
                      try again.
                    </p>
                  ) : null}

                  <div className="mt-6 flex justify-center">
                    <button
                      type="button"
                      data-testid="vocab-reveal"
                      aria-controls="vocab-answer"
                      aria-expanded={revealed}
                      aria-keyshortcuts="Space"
                      onClick={() => setRevealed((current) => !current)}
                      className="inline-flex min-h-11 items-center gap-2 rounded-lg bg-[var(--vocab-accent)] px-5 text-sm font-medium text-white"
                    >
                      {revealed ? "Hide meaning" : "Reveal meaning"}
                      <kbd className="rounded border border-white/30 px-1 text-xs">Space</kbd>
                    </button>
                  </div>
                  <div id="vocab-answer" hidden={!revealed} className="mt-8 border-t border-[var(--vocab-rule)] pt-5">
                    {revealed ? (
                      <>
                        <p className="vocab-mono text-sm text-[var(--vocab-muted)]">{card.phonetic} · {card.part_of_speech}</p>
                        <p
                          data-testid="vocab-meaning"
                          className="mt-6 text-[20px] leading-8 text-[var(--vocab-ink)] sm:text-[22px]"
                        >
                          {card.meaning}
                        </p>

                        <div className="mt-6 rounded-lg bg-[var(--vocab-canvas)] p-4 sm:p-5">
                          <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[var(--vocab-muted)]">
                            Example
                          </p>
                          <p className="mt-2 text-[16px] leading-7 italic text-[var(--vocab-ink)]">
                            “{highlightWord(card.example, card.word)}”
                          </p>
                          <p className="vocab-mono mt-2 text-[11px] text-[var(--vocab-muted)]">
                            Source: {card.provenance.source_name}
                          </p>
                        </div>

                        {collocations.length > 0 ? (
                          <div className="mt-4 rounded-lg border border-[var(--vocab-rule)] bg-[var(--vocab-canvas)] p-4">
                            <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[var(--vocab-muted)]">
                              Collocations
                            </p>
                            <ul className="mt-2 flex flex-wrap gap-2">
                              {collocations.map((item) => (
                                <li
                                  key={item}
                                  className="rounded-lg border border-[var(--vocab-rule)] bg-[var(--vocab-sheet)] px-2.5 py-1 text-xs font-medium text-[var(--vocab-ink)]"
                                >
                                  {item}
                                </li>
                              ))}
                            </ul>
                          </div>
                        ) : null}

                        {morphology ? (
                          <details className="mt-4 rounded-lg border border-[var(--vocab-rule)] bg-[var(--vocab-canvas)] p-4">
                            <summary className="cursor-pointer text-sm font-medium text-[var(--vocab-ink)]">
                              Morphology
                            </summary>
                            <p className="mt-2 text-sm leading-6 text-[var(--vocab-muted)]">
                              {morphology}
                            </p>
                          </details>
                        ) : null}

                      </>
                    ) : null}
                  </div>
                </div>

                <div className="border-t border-[var(--vocab-rule)] bg-[var(--vocab-surface)]/40 p-4 sm:p-6">
                  <div className="flex flex-col gap-3 sm:flex-row">
                    <button
                      type="button"
                      data-testid="vocab-again"
                      aria-keyshortcuts="1"
                      onClick={() => void handleReview("again")}
                      disabled={!revealed || reviewing || !canReview}
                      className="inline-flex min-h-12 flex-1 items-center justify-center gap-2 rounded-lg bg-[var(--vocab-surface)] px-4 text-sm font-medium text-[var(--vocab-muted)] transition-colors hover:bg-[var(--vocab-danger)]/10 hover:text-[var(--vocab-danger)] disabled:cursor-not-allowed disabled:opacity-60"
                    >
                      <span aria-hidden="true">↺</span>
                      Again
                      <span className="hidden text-xs opacity-70 sm:inline">
                        (1)
                      </span>
                    </button>
                    <button
                      type="button"
                      data-testid="vocab-got-it"
                      aria-keyshortcuts="2"
                      onClick={() => void handleReview("got_it")}
                      disabled={!revealed || reviewing || !canReview}
                      className="inline-flex min-h-12 flex-1 items-center justify-center gap-2 rounded-lg bg-[var(--vocab-accent)] px-4 text-sm font-medium text-white transition-opacity hover:opacity-95 disabled:cursor-not-allowed disabled:opacity-60"
                    >
                      <span aria-hidden="true">✓</span>
                      Got it
                      <span className="hidden text-xs opacity-80 sm:inline">
                        (2)
                      </span>
                    </button>
                  </div>

                  <p
                    data-testid="vocab-review-notice"
                    role="status"
                    aria-live="polite"
                    className="mt-3 min-h-5 text-center text-[13px] text-[var(--vocab-muted)]"
                  >
                    {noticeText}
                  </p>
                  {currentProgress ? (
                    <p
                      className="mt-1 text-center text-xs text-[var(--vocab-muted)]"
                      data-testid="vocab-due"
                      data-word-id={currentProgress.wordId}
                      data-due-at={currentProgress.dueAt}
                    >
                      Saved · due {formatDueDate(currentProgress.dueAt)}
                    </p>
                  ) : null}
                  <div className="mt-2 flex flex-wrap items-center justify-center gap-3">
                    {revealed && currentPending?.status === "retryable-error" &&
                    !reviewing &&
                    canReview ? (
                      <button
                        type="button"
                        data-testid="vocab-review-retry"
                        onClick={() => void handleReview(currentPending.submission.rating)}
                        className="inline-flex min-h-10 items-center rounded-lg border border-[var(--vocab-rule)] px-3 text-[13px] font-medium text-[var(--vocab-ink)] transition-colors hover:bg-[var(--vocab-surface)]"
                      >
                        Retry save
                      </button>
                    ) : null}
                    {!canReview && identityEnabled ? (
                      onLocalSignIn ? (
                        <button type="button" data-testid="vocab-review-signin" onClick={onLocalSignIn} className="inline-flex min-h-11 items-center rounded-lg border border-rule px-3 text-sm text-active">Sign in to save</button>
                      ) : <a
                        data-testid="vocab-review-signin"
                        href={LOGIN_HREF}
                        onClick={() => rememberReturnTarget("/vocabulary/study")}
                        className="inline-flex min-h-10 items-center rounded-lg border border-[var(--vocab-rule)] px-3 text-[13px] font-medium text-[var(--vocab-accent)]"
                      >
                        Sign in to save
                      </a>
                    ) : null}
                  </div>
                </div>

                <div className="flex flex-col gap-3 border-t border-[var(--vocab-rule)] px-4 py-4 sm:flex-row sm:items-center sm:justify-between sm:px-6">
                  <div className="flex w-full flex-wrap items-center justify-between gap-2">
                    <button
                      type="button"
                      data-testid="vocab-prev"
                      onClick={goPrevCard}
                      disabled={isFirstCard || reviewing}
                      className="inline-flex min-h-11 items-center gap-1 rounded-lg border border-[var(--vocab-rule)] px-3 text-sm font-medium transition-colors hover:bg-[var(--vocab-surface)] disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      <span aria-hidden="true">←</span> Previous card
                    </button>
                    <button
                      type="button"
                      data-testid="vocab-next"
                      onClick={advance}
                      disabled={isLastCard || reviewing}
                      className="inline-flex min-h-11 items-center gap-1 rounded-lg border border-[var(--vocab-rule)] px-3 text-sm font-medium transition-colors hover:bg-[var(--vocab-surface)] disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      Next card <span aria-hidden="true">→</span>
                    </button>
                  </div>

                </div>

                {isLastCard ? (
                  <div
                    data-testid="vocab-end"
                    className="border-t border-[var(--vocab-rule)] bg-[var(--vocab-accent-tint)]/60 px-4 py-5 sm:px-6"
                  >
                    <p className="text-sm font-medium text-[var(--vocab-ink)]">
                      You&apos;ve reached the last card in this set.
                    </p>
                    <p className="mt-1 text-sm text-[var(--vocab-muted)]">
                      Start over or change the filters to keep practising.
                    </p>
                    <button
                      type="button"
                      data-testid="vocab-start-over"
                      onClick={() => void loadPage(0)}
                      className="mt-3 inline-flex min-h-11 items-center rounded-lg bg-[var(--vocab-accent)] px-4 text-sm font-medium text-white"
                    >
                      Start over
                    </button>
                  </div>
                ) : null}
              </article>
            ) : null}
          </section>

        </div>
      </main>

      <audio
        ref={audioRef}
        data-testid="vocab-audio"
        aria-hidden="true"
        className="hidden"
      />
    </div>
  )
}

interface FilterGroupProps {
  id?: string
  legend: string
  name: string
  options: Array<{ value: string; label: string }>
  value: string
  onChange: (value: string) => void
}

function FilterGroup({
  id,
  legend,
  name,
  options,
  value,
  onChange,
}: FilterGroupProps) {
  return (
    <fieldset className="min-w-0">
      <legend
        id={id}
        className="text-xs font-semibold uppercase tracking-[0.14em] text-[var(--vocab-muted)]"
      >
        {legend}
      </legend>
      <div className="mt-2 inline-flex flex-wrap gap-1 rounded-lg bg-[var(--vocab-surface)] p-1">
        {options.map((option) => (
          <label key={option.value} className="cursor-pointer">
            <input
              type="radio"
              name={name}
              value={option.value}
              checked={value === option.value}
              onChange={() => onChange(option.value)}
              className="peer sr-only"
            />
            <span className="inline-flex min-h-11 items-center rounded-lg px-3 text-sm text-[var(--vocab-muted)] transition-colors peer-checked:bg-[var(--vocab-accent-tint)] peer-checked:font-semibold peer-checked:text-[var(--vocab-accent)] peer-checked:shadow-sm peer-focus-visible:ring-2 peer-focus-visible:ring-[var(--vocab-accent)]">
              {option.label}
            </span>
          </label>
        ))}
      </div>
    </fieldset>
  )
}

function LoadingCard() {
  return (
    <div
      role="status"
      aria-live="polite"
      className="vocab-card-shadow rounded-xl border border-[var(--vocab-rule)] bg-[var(--vocab-sheet)] p-6"
    >
      <span className="sr-only">Loading vocabulary cards…</span>
      <div className="h-4 w-24 animate-pulse rounded bg-[var(--vocab-surface-high)]" />
      <div className="mt-6 h-12 w-2/3 animate-pulse rounded bg-[var(--vocab-surface-high)]" />
      <div className="mt-3 h-4 w-32 animate-pulse rounded bg-[var(--vocab-surface-high)]" />
      <div className="mt-8 h-6 w-full animate-pulse rounded bg-[var(--vocab-surface-high)]" />
      <div className="mt-3 h-6 w-5/6 animate-pulse rounded bg-[var(--vocab-surface-high)]" />
      <div className="mt-8 h-24 w-full animate-pulse rounded bg-[var(--vocab-surface-high)]" />
    </div>
  )
}

function ErrorState({
  message,
  onRetry,
}: {
  message: string
  onRetry: () => void
}) {
  return (
    <div
      data-testid="vocab-error"
      role="alert"
      className="vocab-card-shadow rounded-xl border border-[var(--vocab-danger)]/30 bg-[var(--vocab-sheet)] p-6"
    >
      <h2 className="text-[24px] font-medium text-[var(--vocab-ink)]">
        Vocabulary couldn&apos;t load
      </h2>
      <p className="mt-2 text-sm leading-6 text-[var(--vocab-danger)]">
        {message}
      </p>
      <button
        type="button"
        data-testid="vocab-retry"
        onClick={onRetry}
        className="mt-4 inline-flex min-h-11 items-center rounded-lg bg-[var(--vocab-accent)] px-4 text-sm font-medium text-white"
      >
        Try again
      </button>
    </div>
  )
}

function EmptyState({
  onClear,
  onRetry,
}: {
  onClear: () => void
  onRetry: () => void
}) {
  return (
    <div
      data-testid="vocab-empty"
      className="vocab-card-shadow rounded-xl border border-[var(--vocab-rule)] bg-[var(--vocab-sheet)] p-6"
    >
      <h2 className="text-[24px] font-medium text-[var(--vocab-ink)]">
        No cards match these filters
      </h2>
      <p className="mt-2 text-sm leading-6 text-[var(--vocab-muted)]">
        Clear the filters to see the full curated set, or retry the request.
      </p>
      <div className="mt-4 flex flex-wrap gap-2">
        <button
          type="button"
          data-testid="vocab-clear-filters"
          onClick={onClear}
          className="inline-flex min-h-11 items-center rounded-lg bg-[var(--vocab-accent)] px-4 text-sm font-medium text-white"
        >
          Clear filters
        </button>
        <button
          type="button"
          data-testid="vocab-retry"
          onClick={onRetry}
          className="inline-flex min-h-11 items-center rounded-lg border border-[var(--vocab-rule)] px-4 text-sm font-medium"
        >
          Try again
        </button>
      </div>
    </div>
  )
}

function reviewMessage(result: ReviewResult): string {
  if (result.saved) {
    return result.fixture
      ? "Dev fixture only: this choice is kept in memory for this session and is not persisted."
      : `Saved to your account. Next review due ${formatDueDate(result.dueAt)}.`
  }
  switch (result.reason) {
    case "unauthenticated":
      return "Not saved — your session has ended. Sign in again."
    case "conflict":
      return "Not saved — that review was already recorded with different details. Start a new review."
    case "cancelled":
      return "Not saved — the review request was cancelled."
    case "error":
      return "Not saved — the review service didn't respond. Retry when ready."
    default:
      return "Not saved — the review service isn't connected."
  }
}

function formatDueDate(value: string): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date)
}

function isTypingTarget(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) {
    return false
  }
  if (target.isContentEditable) {
    return true
  }
  if (target instanceof HTMLTextAreaElement) {
    return true
  }
  if (target instanceof HTMLSelectElement) {
    return true
  }
  if (target instanceof HTMLInputElement) {
    return !["radio", "checkbox", "button", "submit", "reset"].includes(
      target.type,
    )
  }
  return false
}

function highlightWord(example: string, word: string): ReactNode {
  const start = example.toLowerCase().indexOf(word.toLowerCase())
  if (start < 0) {
    return example
  }
  const end = start + word.length
  return (
    <>
      {example.slice(0, start)}
      <mark className="rounded bg-[var(--vocab-accent-tint)] px-0.5 text-[var(--vocab-accent)]">
        {example.slice(start, end)}
      </mark>
      {example.slice(end)}
    </>
  )
}
