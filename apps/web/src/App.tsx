import { useEffect, useState } from "react"
import { AppNav } from "@/components/app-nav"
import { ShadowingLibraryPage } from "@/features/shadowing-library/ShadowingLibraryPage"
import { ShadowingPage } from "@/features/shadowing/ShadowingPage"
import { VocabularyPage } from "@/features/vocabulary/VocabularyPage"
import { VoicePage } from "@/features/voice/VoicePage"
import { IdentityControl } from "@/features/identity/IdentityControl"
import { consumeReturnTarget } from "@/features/identity/returnTarget"
import { useIdentity } from "@/features/identity/useIdentity"
import { isShadowingLibraryEnabled, isVocabularyEnabled } from "@/lib/features"

/** Real navigation to an already-merged flow; never a placeholder action. */
function QuickStartLink({ href, children }: { href: string; children: string }) {
  return (
    <a
      href={href}
      className="inline-flex min-h-11 items-center rounded-md border border-rule bg-card px-4 text-sm font-medium text-ink hover:bg-active-tint hover:text-active"
    >
      {children}
    </a>
  )
}

function DashboardPage() {
  return (
    <main
      data-testid="page-dashboard"
      className="mx-auto w-full max-w-[1200px] px-3 py-10 sm:px-6"
    >
      <h1 className="font-reading text-3xl text-ink">Dashboard</h1>
      <p className="mt-3 max-w-[70ch] font-reading text-[17px] leading-relaxed text-ink-secondary">
        Nothing to summarize yet. Voice sessions, shadowing sentences and
        vocabulary reviews will appear here once there is data to read.
      </p>
      <div className="mt-6 flex flex-wrap gap-3">
        <QuickStartLink href="/voice">Start voice session</QuickStartLink>
        <QuickStartLink href="/shadowing">Practice a YouTube video</QuickStartLink>
      </div>
    </main>
  )
}

function CoursesPage() {
  return (
    <main
      data-testid="page-courses"
      className="mx-auto w-full max-w-[1200px] px-3 py-10 sm:px-6"
    >
      <h1 className="font-reading text-3xl text-ink">Courses</h1>
      <p className="mt-3 max-w-[70ch] font-reading text-[17px] leading-relaxed text-ink-secondary">
        No courses are available yet. Course material will appear here when a
        real course source is connected.
      </p>
    </main>
  )
}

function VocabularyUnavailablePage() {
  return (
    <main
      data-testid="vocab-unavailable"
      className="mx-auto w-full max-w-[1200px] px-3 py-10 sm:px-6"
    >
      <h1 className="font-reading text-3xl text-ink">Vocabulary</h1>
      <p className="mt-3 max-w-[70ch] font-reading text-[17px] leading-relaxed text-ink-secondary">
        Vocabulary is not enabled in this deployment. There is no study data to
        show yet.
      </p>
    </main>
  )
}

export default function App() {
  const [path, setPath] = useState(
    typeof window !== "undefined" ? window.location.pathname : "/",
  )

  useEffect(() => {
    const onPop = () => setPath(window.location.pathname)
    window.addEventListener("popstate", onPop)
    return () => window.removeEventListener("popstate", onPop)
  }, [])

  const vocabularyEnabled = isVocabularyEnabled()
  const libraryEnabled = isShadowingLibraryEnabled()
  const identity = useIdentity()

  // One-time return marker: a user who signs in from an allowlisted local page
  // lands back there after the OIDC round trip. The backend's fixed safe
  // post_login_path stays the default whenever no marker was set.
  useEffect(() => {
    if (!identity.session?.authenticated) return
    const target = consumeReturnTarget()
    if (!target) return
    if (window.location.pathname !== (identity.config?.post_login_path ?? "/")) return
    window.location.replace(target)
  }, [identity.session?.authenticated, identity.config?.post_login_path])

  const shadowingPage = (
    <ShadowingPage
      identityEnabled={identity.config?.enabled ?? false}
      session={identity.session}
    />
  )
  let page = shadowingPage
  if (path.startsWith("/dashboard")) {
    page = <DashboardPage />
  } else if (path.startsWith("/courses")) {
    page = <CoursesPage />
  } else if (path.startsWith("/vocabulary")) {
    page = vocabularyEnabled ? (
      <VocabularyPage
        identityEnabled={identity.config?.enabled ?? false}
        session={identity.session}
      />
    ) : (
      <VocabularyUnavailablePage />
    )
  } else if (path.startsWith("/shadowing/library") && libraryEnabled) {
    page = (
      <ShadowingLibraryPage
        identityEnabled={identity.config?.enabled ?? false}
        session={identity.session}
      />
    )
  } else if (path.startsWith("/voice")) {
    page = <VoicePage />
  }

  const identityControl = identity.config?.enabled ? (
    <IdentityControl
      config={identity.config}
      session={identity.session}
      onSignOut={identity.signOut}
    />
  ) : null

  // One shell for every route. The identity control stays in normal document
  // flow, never as a fixed overlay covering the primary nav.
  return (
    <>
      <AppNav currentPath={path}>{identityControl}</AppNav>
      {page}
    </>
  )
}
