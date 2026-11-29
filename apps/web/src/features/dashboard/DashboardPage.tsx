import { useEffect, useState, type FormEvent, type ReactNode } from "react"
import { AudioLines, BookOpen, Layers, Link2, Mic, Play, Video } from "lucide-react"
import type { IdentitySession } from "@/features/identity/types"
import { shadowingHref } from "@/features/shadowing/shadowingDeepLink"
import { fetchSavedVideos } from "@/features/shadowing-library/api"
import type { SavedVideoItem } from "@/features/shadowing-library/types"
import { parseYouTubeId } from "@/lib/youtube"
import { loadDueToday, type DueTodaySummary } from "./dueToday"

type CardState<T> =
  | { status: "unavailable" | "signed-out" | "loading" | "empty" }
  | { status: "ready"; data: T }
  | { status: "error"; message: string }

interface DashboardPageProps {
  identityEnabled: boolean
  session: IdentitySession | null
  vocabularyEnabled: boolean
  libraryEnabled: boolean
}

function errorMessage(error: unknown, fallback: string): string {
  return error instanceof Error && error.message ? error.message : fallback
}

function savedTime(video: SavedVideoItem): number {
  const value = Date.parse(video.saved_at)
  return Number.isFinite(value) ? value : 0
}

function SummaryCard({
  testId,
  title,
  icon,
  children,
  action,
}: {
  testId: string
  title: string
  icon: ReactNode
  children: ReactNode
  action?: ReactNode
}) {
  return (
    <section
      data-testid={testId}
      aria-labelledby={`${testId}-title`}
      className="flex flex-col justify-between gap-6 rounded-xl border border-rule bg-card p-6 shadow-[0_1px_2px_rgba(0,0,0,0.04)]"
    >
      <div className="space-y-4">
        <div className="flex size-9 items-center justify-center rounded-lg bg-muted text-ink">
          {icon}
        </div>
        <div>
          <h2 id={`${testId}-title`} className="font-serif text-[22px] leading-7 text-ink">
            {title}
          </h2>
          <div className="mt-2">{children}</div>
        </div>
      </div>
      {action}
    </section>
  )
}

const actionClass =
  "inline-flex min-h-11 items-center justify-center gap-2 rounded-lg bg-ink px-4 text-center text-sm font-medium text-card hover:bg-neutral-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-active"

/** S08 Stitch export with application-backed summary and entry actions. */
export function DashboardPage({
  identityEnabled,
  session,
  vocabularyEnabled,
  libraryEnabled,
}: DashboardPageProps) {
  const authenticated = identityEnabled && session?.authenticated === true
  const ownerId = session?.owner_id ?? null

  const [due, setDue] = useState<CardState<DueTodaySummary>>(() => ({
    status: !vocabularyEnabled ? "unavailable" : authenticated ? "loading" : "signed-out",
  }))
  const [dueRetry, setDueRetry] = useState(0)
  const [recent, setRecent] = useState<CardState<SavedVideoItem>>(() => ({
    status: !libraryEnabled ? "unavailable" : authenticated ? "loading" : "signed-out",
  }))
  const [recentRetry, setRecentRetry] = useState(0)
  const [urlInput, setUrlInput] = useState("")
  const [urlError, setUrlError] = useState<string | null>(null)

  useEffect(() => {
    if (!vocabularyEnabled) {
      setDue({ status: "unavailable" })
      return
    }
    if (!authenticated) {
      setDue({ status: "signed-out" })
      return
    }
    const controller = new AbortController()
    setDue({ status: "loading" })
    loadDueToday(Date.now(), controller.signal)
      .then((summary) => {
        if (controller.signal.aborted) return
        setDue(summary.due === 0 ? { status: "empty" } : { status: "ready", data: summary })
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return
        setDue({ status: "error", message: errorMessage(error, "Could not load your due reviews") })
      })
    return () => controller.abort()
  }, [vocabularyEnabled, authenticated, ownerId, dueRetry])

  useEffect(() => {
    if (!libraryEnabled) {
      setRecent({ status: "unavailable" })
      return
    }
    if (!authenticated) {
      setRecent({ status: "signed-out" })
      return
    }
    const controller = new AbortController()
    setRecent({ status: "loading" })
    fetchSavedVideos(controller.signal)
      .then((page) => {
        if (controller.signal.aborted) return
        const newest = [...page.items].sort((a, b) => savedTime(b) - savedTime(a))[0]
        setRecent(newest ? { status: "ready", data: newest } : { status: "empty" })
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return
        setRecent({
          status: "error",
          message: errorMessage(error, "Could not load saved videos"),
        })
      })
    return () => controller.abort()
  }, [libraryEnabled, authenticated, ownerId, recentRetry])

  function handlePractice(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const videoId = parseYouTubeId(urlInput)
    if (!videoId) {
      setUrlError("Enter a valid YouTube URL to open the Shadowing Studio.")
      return
    }
    setUrlError(null)
    // Existing Studio deep link; no new Voice runtime, session or gate.
    window.location.assign(shadowingHref(videoId))
  }

  return (
    <main
      data-testid="page-dashboard"
      className="mx-auto w-full max-w-[1200px] px-4 pt-6 pb-16 sm:px-6"
    >
      <header className="pb-8">
        <h1 className="font-serif text-[30px] leading-9 tracking-tight text-ink md:text-[40px] md:leading-12">
          Overview &amp; Practice
        </h1>
      </header>

      <section
        aria-label="Summary"
        data-testid="dashboard-summary"
        className="mb-10 grid grid-cols-1 gap-6 md:grid-cols-3"
      >
        <SummaryCard
          testId="dashboard-card-vocabulary"
          title="Vocabulary Due Today"
          icon={<Layers size={19} aria-hidden="true" />}
          action={vocabularyEnabled ? (
            <a href="/vocabulary" className={actionClass}>
              <Play size={16} aria-hidden="true" />
              Open Vocabulary
            </a>
          ) : undefined}
        >
          {due.status === "unavailable" ? (
            <p data-testid="vocab-unavailable" className="text-sm text-ink-secondary">
              Vocabulary is not enabled in this deployment.
            </p>
          ) : null}
          {due.status === "signed-out" ? (
            <p data-testid="vocab-signed-out" className="text-sm text-ink-secondary">
              Sign in to see reviews due for you.
            </p>
          ) : null}
          {due.status === "loading" ? (
            <p data-testid="vocab-loading" role="status" aria-busy="true" className="text-sm text-ink-secondary">
              Loading reviews…
            </p>
          ) : null}
          {due.status === "empty" ? (
            <p data-testid="vocab-empty" className="text-sm text-ink-secondary">
              Nothing due today.
            </p>
          ) : null}
          {due.status === "ready" ? (
            <div className="flex items-baseline gap-2">
              <span data-testid="vocab-due-count" className="font-mono text-3xl text-ink">
                {due.data.due}
              </span>
              <span className="text-sm text-ink-secondary">cards due today</span>
            </div>
          ) : null}
          {due.status === "error" ? (
            <>
              <p data-testid="vocab-error" role="alert" className="text-sm text-danger">
                {due.message}
              </p>
              <button
                type="button"
                data-testid="vocab-retry"
                onClick={() => setDueRetry((value) => value + 1)}
                className="mt-3 inline-flex min-h-11 items-center rounded-lg border border-rule px-3 text-sm text-active hover:bg-active-tint"
              >
                Retry
              </button>
            </>
          ) : null}
        </SummaryCard>

        <SummaryCard
          testId="dashboard-card-courses"
          title="Continue Course"
          icon={<BookOpen size={19} aria-hidden="true" />}
          action={<a data-testid="courses-entry" href="/courses" className={actionClass}>Open Courses</a>}
        >
          <p data-testid="course-empty" className="text-sm text-ink-secondary">
            No course in progress
          </p>
        </SummaryCard>

        <SummaryCard
          testId="dashboard-card-shadowing"
          title="Recent Shadowing"
          icon={<AudioLines size={19} aria-hidden="true" />}
          action={recent.status === "ready" ? (
            <a
              data-testid="shadowing-resume"
              href={shadowingHref(recent.data.video_id, recent.data.last_line_id)}
              className={actionClass}
            >
              {recent.data.last_line_id ? "Resume" : "Start"}
            </a>
          ) : recent.status === "empty" ? (
            <a data-testid="shadowing-library-entry" href="/shadowing/library" className={actionClass}>
              Open Shadowing Library
            </a>
          ) : undefined}
        >
          {recent.status === "unavailable" ? (
            <p data-testid="shadowing-unavailable" className="text-sm text-ink-secondary">
              Saved videos are not enabled in this deployment.
            </p>
          ) : null}
          {recent.status === "signed-out" ? (
            <p data-testid="shadowing-signed-out" className="text-sm text-ink-secondary">
              Sign in to see your recent shadowing.
            </p>
          ) : null}
          {recent.status === "loading" ? (
            <p data-testid="shadowing-loading" role="status" aria-busy="true" className="text-sm text-ink-secondary">
              Loading saved videos…
            </p>
          ) : null}
          {recent.status === "empty" ? (
            <p data-testid="shadowing-empty" className="text-sm text-ink-secondary">
              No saved videos yet
            </p>
          ) : null}
          {recent.status === "ready" ? (
            <>
              <p data-testid="shadowing-video" className="truncate font-mono text-lg text-ink" title={recent.data.video_id}>
                {recent.data.video_id}
              </p>
              <p data-testid="shadowing-progress" className="mt-1 text-sm text-ink-secondary">
                {recent.data.lines_practiced > 0
                  ? `${recent.data.lines_practiced} ${recent.data.lines_practiced === 1 ? "line" : "lines"} practiced`
                  : "Not practiced yet"}
              </p>
            </>
          ) : null}
          {recent.status === "error" ? (
            <>
              <p data-testid="shadowing-error" role="alert" className="text-sm text-danger">
                {recent.message}
              </p>
              <button
                type="button"
                data-testid="shadowing-retry"
                onClick={() => setRecentRetry((value) => value + 1)}
                className="mt-3 inline-flex min-h-11 items-center rounded-lg border border-rule px-3 text-sm text-active hover:bg-active-tint"
              >
                Retry
              </button>
            </>
          ) : null}
        </SummaryCard>
      </section>

      <section aria-label="Quick start" className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="flex flex-col items-start justify-between gap-6 rounded-xl border border-rule bg-card p-6 shadow-[0_1px_2px_rgba(0,0,0,0.04)] sm:p-8 lg:col-span-7">
          <div className="flex items-center gap-3">
            <div className="flex size-10 items-center justify-center rounded-lg bg-active-tint text-active">
              <AudioLines size={22} aria-hidden="true" />
            </div>
            <h2 className="font-serif text-xl text-ink">Voice Practice</h2>
          </div>
          <a
            data-testid="dashboard-start-voice"
            href="/voice"
            className={actionClass}
          >
            <Mic size={17} aria-hidden="true" />
            Start voice session
          </a>
        </div>
        <form onSubmit={handlePractice} className="flex min-w-0 flex-col gap-6 rounded-xl border border-rule bg-card p-6 shadow-[0_1px_2px_rgba(0,0,0,0.04)] sm:p-8 lg:col-span-5">
          <div className="flex items-center gap-3">
            <div className="flex size-10 items-center justify-center rounded-lg bg-muted text-ink">
              <Video size={22} aria-hidden="true" />
            </div>
            <h2 className="font-serif text-xl text-ink">Shadow from YouTube</h2>
          </div>
          <div className="min-w-0">
            <label htmlFor="dashboard-youtube-url" className="block text-sm text-ink-secondary">
              YouTube URL
            </label>
            <div className="relative mt-2">
              <Link2 size={18} aria-hidden="true" className="pointer-events-none absolute top-3.5 left-3.5 text-ink-secondary" />
              <input
                id="dashboard-youtube-url"
                data-testid="dashboard-youtube-input"
                value={urlInput}
                onChange={(event) => setUrlInput(event.target.value)}
                placeholder="https://www.youtube.com/watch?v=…"
                aria-invalid={Boolean(urlError)}
                aria-describedby={urlError ? "dashboard-youtube-error" : undefined}
                className="h-11 w-full min-w-0 rounded-lg border border-rule bg-card pr-3.5 pl-10 text-sm text-ink outline-none placeholder:text-ink-secondary focus-visible:ring-2 focus-visible:ring-active"
              />
            </div>
            {urlError ? (
              <p id="dashboard-youtube-error" role="alert" className="mt-2 text-sm text-danger">
                {urlError}
              </p>
            ) : null}
          </div>
          <button
            type="submit"
            data-testid="dashboard-practice-youtube"
            className={actionClass}
          >
            Practice a YouTube video
          </button>
        </form>
      </section>
    </main>
  )
}
